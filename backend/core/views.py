import os,re,uuid,csv,io,random,logging
from urllib.parse import urlsplit
from PIL import Image,ImageOps
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Count,Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError,PermissionDenied,NotFound
from .models import *
from .auth import validate_init,issue
from .links import reaction_link
from .welcome import send_welcome
from .publisher import can_publish,eitaa_id
BASE=['❤️','👍','😂','🔥','👎','😢','😡','👏','😍','😮','🙏','💯','🎉','🤔','💔','😁']; NEG={'👎','😢','😡','💔'}
def bad(msg): raise ValidationError(msg)
def find(q,**kw):
 try:return q.get(**kw)
 except (q.model.DoesNotExist,ValueError):raise NotFound()
def account_photo(user):
 # Only accept a signed, first-party HTTPS URL. Never proxy or persist it.
 url=user.get('photo_url')
 if not isinstance(url,str) or len(url)>2048:return ''
 if not re.fullmatch(r'https://(?:[a-zA-Z0-9-]+[.])*eitaa[.]com/[^\\\s]*',url):return ''
 return url

def owned_channel(u,pk):return find(Channel.objects.filter(owner=u),pk=pk)
def public_post(pk):return find(Post.objects.all(),pk=pk)
def emoji_info(e):return {'id':'custom:'+str(e.pk),'name':e.name,'url':e.file.url}
def valid_emoji(u,values):
 if not isinstance(values,list) or not 1<=len(values)<=32 or any(not isinstance(v,str) for v in values):bad('یک تا ۳۲ واکنش انتخاب کنید')
 values=list(dict.fromkeys(values))
 for v in values:
  if v in BASE:continue
  if not re.fullmatch(r'custom:[1-9][0-9]*',v):bad('ایموجی نامعتبر')
  if not Emoji.objects.filter(Q(pack__owner=u)|Q(pack__public=True,pack__approved=True),pk=int(v.split(':')[1])).exists():bad('تیموجی در دسترس نیست')
 return values
def link(p):
 return reaction_link(p.pk,os.getenv('EITAA_MINIAPP_URL',''),os.getenv('PUBLIC_URL','http://localhost:8080'))
def pdata(p,u):
 allowed=[v for v in p.allowed if p.channel.negative or v not in NEG]
 ids=[int(v.split(':')[1]) for v in allowed if v.startswith('custom:')]
 custom={x['id']:x for x in map(emoji_info,Emoji.objects.filter(pk__in=ids))}
 counts={r['emoji']:r['n'] for r in p.reactions.values('emoji').annotate(n=Count('id'))}
 mine=set(p.reactions.filter(user=u).values_list('emoji',flat=True)) if u.is_authenticated else set()
 return {'id':str(p.pk),'channel':'@'+p.channel.handle,'handle':p.channel.handle,'message_id':p.message_id,'text':p.text,'active':p.message_id is not None and p.active and (not p.starts or p.starts<=timezone.now()) and (not p.ends or p.ends>timezone.now()),'max':p.channel.max_reactions,'anonymous':p.channel.anonymous,'link':link(p),'original':f'https://eitaa.com/{p.channel.handle}/{p.message_id}' if p.message_id is not None else '','reactions':[{'id':v,'count':counts.get(v,0),'selected':v in mine,**custom.get(v,{})} for v in allowed if not v.startswith('custom:') or v in custom]}
def cdata(c):return {k:getattr(c,k) for k in ['id','handle','title','approved','auto','negative','anonymous','max_reactions','defaults']}
@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
 token=os.getenv('EITAA_TOKEN','').strip()
 if not token:
  return Response({'detail':'ورود رسمی ایتا هنوز در سرور تنظیم نشده است. با پشتیبانی تیموجی تماس بگیرید.','code':'eitaa_not_configured'},status=503)
 raw=request.data.get('initData','')
 if not isinstance(raw,str) or not raw.strip():
  return Response({'detail':'اطلاعات ورود ایتا دریافت نشد. برنامک را از داخل ایتا دوباره باز کنید.','code':'missing_init_data'},status=400)
 try:
  u,start=validate_init(raw,token); username='eitaa_'+str(u['id']); name=str(u.get('first_name',''))[:150]
 except (ValueError,KeyError,TypeError) as exc:
  # Only coarse reason codes are logged; never initData, token or account details.
  expired=isinstance(exc,ValueError) and str(exc)=='expired init data'
  reason='expired' if expired else 'invalid'
  logging.getLogger(__name__).warning('Eitaa signed login rejected: %s',reason)
  return Response({'detail':'نشست ورود منقضی شده است؛ برنامک را کامل ببندید و از لینک رسمی دوباره باز کنید. (AUTH-03)' if expired else 'اعتبارسنجی داده ورود ایتا موفق نبود. برنامک را از حساب خود در ایتا دوباره باز کنید. (AUTH-04)','code':'expired_init_data' if expired else 'invalid_init_data'},status=403)
 user,_=get_user_model().objects.get_or_create(username=username,defaults={'first_name':name});
 if not user.is_active:raise PermissionDenied()
 user.last_login=timezone.now()
 user.first_name=name or user.first_name
 user.save(update_fields=['last_login','first_name'])
 appearance=Appearance.objects.filter(pk=1).first()
 try:send_welcome(user,u,token)
 except Exception:logging.getLogger(__name__).warning('Welcome delivery could not be recorded')
 return Response({'avatar':account_photo(u),'notice':appearance.notice if appearance and appearance.visible else '',
                  'theme':appearance.theme if appearance else 'peach','token':issue(user),'name':user.first_name,'start':start,'eitaa_id':eitaa_id(user),'publisher':can_publish(user)})
@api_view(['GET'])
def me(request):return Response({'name':request.user.first_name,'staff':request.user.is_staff,'eitaa_id':eitaa_id(request.user),'publisher':can_publish(request.user)})
@api_view(['GET','POST'])
def channels(request):
 if request.method=='POST':
  handle=str(request.data.get('handle','')).strip().lstrip('@').lower(); title=str(request.data.get('title','')).strip()
  if not re.fullmatch(r'[a-zA-Z0-9_]{3,64}',handle) or not 1<=len(title)<=120:bad('نام و شناسه معتبر وارد کنید')
  c,created=Channel.objects.get_or_create(owner=request.user,handle=handle,defaults={'title':title,'defaults':BASE[:6]})
  return Response(cdata(c),201 if created else 200)
 return Response([cdata(c) for c in Channel.objects.filter(owner=request.user)])
@api_view(['PATCH'])
def channel(request,pk):
 c=owned_channel(request.user,pk); d=request.data
 for k in ['auto','negative','anonymous']:
  if k in d:
   if type(d[k]) is not bool:bad('تنظیم نامعتبر')
   setattr(c,k,d[k])
 if 'max_reactions' in d:
  if type(d['max_reactions']) is not int or not 1<=d['max_reactions']<=10:bad('حداکثر ۱ تا ۱۰')
  c.max_reactions=d['max_reactions']
 if 'defaults' in d:c.defaults=valid_emoji(request.user,d['defaults'])
 c.save();return Response(cdata(c))
@api_view(['GET','POST'])
def posts(request):
 if request.method=='GET':return Response([pdata(p,request.user) for p in Post.objects.filter(channel__owner=request.user,message_id__isnull=False).select_related('channel').order_by('-created')[:100]])
 d=request.data; url=urlsplit(str(d.get('url',''))); m=re.fullmatch(r'/([a-zA-Z0-9_]{3,64})/([1-9][0-9]{0,17})/?',url.path)
 if url.scheme!='https' or url.netloc!='eitaa.com' or not m:bad('لینک عمومی پست مانند https://eitaa.com/channel/123 وارد کنید')
 # A public source link is not proof of channel ownership. Each user has a separate workspace.
 c,_=Channel.objects.get_or_create(owner=request.user,handle=m[1].lower(),defaults={'title':'@'+m[1].lower(),'defaults':BASE[:6]})
 if d.get('automatic') is True and not c.auto:bad('واکنش خودکار در این کانال خاموش است')
 allowed=valid_emoji(request.user,d.get('allowed',c.defaults or BASE[:6])); allowed=[v for v in allowed if c.negative or v not in NEG]
 if not allowed:bad('حداقل یک واکنش مجاز لازم است')
 existing=Post.objects.filter(channel=c,message_id=int(m[2])).first()
 if existing:return Response(pdata(existing,request.user))
 dates={}
 for field in ['starts','ends']:
  if d.get(field):
   try: val=parse_datetime(d[field]); assert val and timezone.is_aware(val); dates[field]=val
   except Exception:bad('تاریخ باید ISO-8601 با منطقه زمانی باشد')
 if dates.get('starts') and dates.get('ends') and dates['starts']>=dates['ends']:bad('زمان پایان باید بعد از شروع باشد')
 p,created=Post.objects.get_or_create(channel=c,message_id=int(m[2]),defaults={'text':str(d.get('text',''))[:2000],'allowed':allowed,**dates});return Response(pdata(p,request.user),201 if created else 200)
@api_view(['GET','PATCH'])
@permission_classes([AllowAny])
def post(request,pk):
 p=public_post(pk)
 if request.method=='PATCH':
  if p.channel.owner_id!=request.user.pk or p.message_id is None:raise PermissionDenied()
  if 'active' in request.data:
   if type(request.data['active']) is not bool:bad('مقدار نامعتبر')
   p.active=request.data['active'];p.save(update_fields=['active'])
 return Response(pdata(p,request.user))
@api_view(['POST'])
def react(request,pk):
 v=request.data.get('emoji'); selected=request.data.get('selected')
 if type(selected) is not bool or not isinstance(v,str):bad('ورودی نامعتبر')
 with transaction.atomic():
  p=find(Post.objects.select_for_update(),pk=pk); now=timezone.now()
  if p.message_id is None or not p.active or (p.starts and p.starts>now) or (p.ends and p.ends<=now):bad('ثبت واکنش بسته است')
  q=Reaction.objects.filter(post=p,user=request.user); current=q.filter(emoji=v)
  if not selected:current.delete()
  else:
   if v not in p.allowed or (not p.channel.negative and v in NEG):bad('واکنش مجاز نیست')
   if not current.exists():
    if q.count()>=p.channel.max_reactions:bad('حداکثر واکنش مجاز ثبت شده است')
    Reaction.objects.create(post=p,user=request.user,emoji=v)
  transaction.on_commit(lambda:async_to_sync(get_channel_layer().group_send)('post_'+str(p.pk),{'type':'reaction.update'}),robust=True)
 return Response(pdata(p,request.user))
def visible_packs(u):return Pack.objects.filter(Q(owner=u)|Q(public=True,approved=True))
def packdata(p,u):return {'id':p.pk,'name':p.name,'category':p.category,'public':p.public,'approved':p.approved,'mine':p.owner_id==u.pk,'popularity':Favorite.objects.filter(pack=p).count(),'favorite':Favorite.objects.filter(user=u,pack=p).exists(),'emojis':[emoji_info(e) for e in p.emojis.all()]}
@api_view(['GET','POST'])
def packs(request):
 if request.method=='POST':
  name=str(request.data.get('name','')).strip(); category=str(request.data.get('category','عمومی'))[:30]; public=request.data.get('public') is True
  if not 1<=len(name)<=100:bad('نام بسته لازم است')
  p=Pack.objects.create(owner=request.user,name=name,category=category,public=public);return Response(packdata(p,request.user),201)
 q=visible_packs(request.user); search=request.query_params.get('q','');q=q.filter(Q(name__icontains=search)|Q(category__icontains=search)|Q(emojis__name__icontains=search)).distinct() if search else q
 return Response([packdata(p,request.user) for p in q.prefetch_related('emojis').order_by('-created')[:100]])
@api_view(['POST'])
def upload(request,pk):
 p=find(Pack.objects.filter(owner=request.user),pk=pk); f=request.FILES.get('file'); name=str(request.data.get('name','')).strip()
 if not f or f.size>5*1024*1024 or not 1<=len(name)<=80:bad('تصویر حداکثر ۵ مگابایت و نام لازم است')
 try:
  Image.MAX_IMAGE_PIXELS=16000000; im=Image.open(f); fmt=im.format
  if fmt not in {'PNG','WEBP','GIF','JPEG'} or im.width*im.height>16000000 or getattr(im,'n_frames',1)>100:raise ValueError()
  out=io.BytesIO()
  if getattr(im,'is_animated',False):
   frames=[]; durations=[]
   for i in range(im.n_frames):
    im.seek(i); frame=im.convert('RGBA');frame.thumbnail((256,256));frames.append(frame);durations.append(max(40,min(2000,im.info.get('duration',100))))
   frames[0].save(out,format='WEBP',save_all=True,append_images=frames[1:],duration=durations,loop=0);ext='webp'
  else:
   im=ImageOps.exif_transpose(im).convert('RGBA');im.thumbnail((256,256));im.save(out,format='PNG');ext='png'
 except Exception:bad('تصویر معتبر PNG، JPEG، GIF یا WebP بارگذاری کنید')
 if out.tell()>5*1024*1024:bad('خروجی بزرگ است')
 e=Emoji(pack=p,name=name);e.file.save(uuid.uuid4().hex+'.'+ext,ContentFile(out.getvalue()),save=True)
 if p.public: p.approved=False;p.save(update_fields=['approved'])
 return Response(emoji_info(e),201)
@api_view(['POST'])
def favorite(request,pk):
 p=find(visible_packs(request.user),pk=pk)
 if request.data.get('selected') is True:Favorite.objects.get_or_create(user=request.user,pack=p)
 else:Favorite.objects.filter(user=request.user,pack=p).delete()
 return Response({'ok':True})
@api_view(['POST'])
def report(request,pk):
 p=find(visible_packs(request.user),pk=pk);reason=str(request.data.get('reason','')).strip()
 if not 1<=len(reason)<=500:bad('دلیل گزارش لازم است')
 Report.objects.create(user=request.user,pack=p,reason=reason);return Response({'ok':True})
@api_view(['GET'])
def stats(request):
 q=Reaction.objects.filter(post__channel__owner=request.user)
 if request.query_params.get('channel'):q=q.filter(post__channel_id=request.query_params['channel'])
 if request.query_params.get('from'):q=q.filter(created__date__gte=request.query_params['from'])
 if request.query_params.get('to'):q=q.filter(created__date__lte=request.query_params['to'])
 rows=list(q.values('emoji').annotate(n=Count('id')).order_by('-n')); days=list(q.annotate(day=TruncDate('created')).values('day').annotate(n=Count('id')).order_by('day')); top=list(q.values('post_id','post__text','post__channel__title').annotate(n=Count('id')).order_by('-n')[:20]);total=q.count();neg=q.filter(emoji__in=NEG).count();pos=q.filter(emoji__in={'❤️','👍','🔥','👏','😍','🙏','💯','🎉'}).count()
 fmt=request.query_params.get('export')
 if fmt in ('csv','xlsx'):
  data=[['Emoji','Count']]+[[x['emoji'],x['n']] for x in rows]
  if fmt=='csv':
   b=io.StringIO();csv.writer(b).writerows(data);response=HttpResponse('\ufeff'+b.getvalue(),content_type='text/csv; charset=utf-8')
  else:
   from openpyxl import Workbook
   w=Workbook();s=w.active;s.title='Reactions';[s.append(r) for r in data];b=io.BytesIO();w.save(b);response=HttpResponse(b.getvalue(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
  response['Content-Disposition']='attachment; filename=reactions.'+fmt;return response
 return Response({'total':total,'users':q.values('user').distinct().count(),'emojis':rows,'days':days,'top':top,'positive':pos,'negative':neg,'neutral':total-pos-neg,'rate':None})
@api_view(['GET'])
def history(request):return Response(list(Reaction.objects.filter(user=request.user).values('emoji','created','post_id','post__channel__title').order_by('-created')[:100]))
@api_view(['POST'])
def suggest(request):
 text=str(request.data.get('text',''))[:2000]; groups=[(['تبریک','تولد','موفق','پیروز'],['🎉','👏','❤️']),(['غم','تسلیت','حادثه'],['😢','💔','🙏']),(['خنده','طنز','شوخی'],['😂','😁','❤️'])];result=next((e for words,e in groups if any(w in text for w in words)),['👍','❤️','🤔']);return Response({'emojis':result,'method':'rule-based'})
