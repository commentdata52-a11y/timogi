"""Channel publishing, restricted to an explicitly configured Eitaa numeric user ID."""
import os,re,uuid,io,logging
from datetime import timedelta
from urllib.parse import quote
import requests
from PIL import Image,ImageOps,UnidentifiedImageError
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied,ValidationError
from rest_framework.response import Response
from .models import ChannelPublication

CHANNEL='timoji_miniapp'
logger=logging.getLogger(__name__)

def eitaa_id(user):
 match=re.fullmatch(r'eitaa_([1-9][0-9]*)',user.get_username())
 return match.group(1) if match else ''

def can_publish(user):
 configured={s.strip() for s in os.getenv('EITAAYAR_PUBLISHER_ID','').split(',') if re.fullmatch(r'[1-9][0-9]*',s.strip())}
 return bool(user.is_authenticated and eitaa_id(user) and eitaa_id(user) in configured)

def authorize(request):
 if not can_publish(request.user):raise PermissionDenied('انتشار فقط برای مدیر مجاز کانال تیموجی فعال است.')

def call_provider(method,data=None,files=None):
 token=os.getenv('EITAAYAR_API_TOKEN','').strip()
 if not token:return 'unconfigured'
 # Fixed HTTPS provider and allowlisted methods; never expose or log URL/token.
 if method not in {'getMe','sendMessage','sendFile'}:raise ValueError('unsupported method')
 url='https://eitaayar.ir/api/'+quote(token,safe=':')+'/'+method
 try:
  with requests.Session() as session:
   response=session.post(url,data=data or {},files=files,timeout=(6,20),allow_redirects=False)
   if 300<=response.status_code<400:return 'unknown'
   try:result=response.json()
   except ValueError:return 'unknown'
   if isinstance(result,dict) and result.get('ok') is True and 200<=response.status_code<300:
    if data and 'date' in data:
     receipt=result.get('result')
     if not isinstance(receipt,dict):return 'unknown'
     chat=receipt.get('chat')
     if isinstance(chat,dict) and chat.get('username') and str(chat['username']).lstrip('@').lower()!=CHANNEL:return 'unknown'
     try:return 'scheduled' if abs(int(receipt['date'])-data['date'])<=60 else 'unknown'
     except (KeyError,TypeError,ValueError):return 'unknown'
    return 'accepted'
   if response.status_code>=500:return 'unknown'
   if isinstance(result,dict) and result.get('ok') is False:return 'rejected'
   return 'unknown'
 except requests.RequestException:
  return 'unknown'

def serialize(p):
 return {'id':str(p.pk),'text':p.text,'has_image':p.has_image,'scheduled_at':p.scheduled_at,'created':p.created,'status':p.status}

def image_data(upload):
 if upload.size>5*1024*1024:raise ValidationError('حداکثر حجم تصویر ۵ مگابایت است.')
 try:
  with Image.open(upload) as source:
   if source.format not in ('PNG','JPEG','WEBP') or source.width*source.height>16000000:raise ValueError()
   im=ImageOps.exif_transpose(source).convert('RGB');im.thumbnail((2400,2400))
   out=io.BytesIO();im.save(out,format='JPEG',quality=90);return out.getvalue()
 except (OSError,ValueError,Image.DecompressionBombError):raise ValidationError('تصویر معتبر JPEG، PNG یا WebP انتخاب کنید.')

@api_view(['GET','POST'])
def publications(request):
 authorize(request)
 if request.method=='GET':
  return Response({'channel':'@'+CHANNEL,'configured':bool(os.getenv('EITAAYAR_API_TOKEN','').strip()),'items':[serialize(p) for p in ChannelPublication.objects.filter(owner=request.user).order_by('-created')[:100]]})
 if request.data.get('confirm') not in ('yes',):raise ValidationError('تأیید نهایی انتشار الزامی است.')
 try:pid=uuid.UUID(str(request.data.get('id','')))
 except (TypeError,ValueError,AttributeError):raise ValidationError('شناسه درخواست نامعتبر است.')
 existing=ChannelPublication.objects.filter(pk=pid,owner=request.user).first()
 if existing:return Response(serialize(existing))
 text=request.data.get('text','')
 if not isinstance(text,str) or len(text)>4000:raise ValidationError('حداکثر ۴۰۰۰ نویسه مجاز است.')
 text=text.strip();upload=request.FILES.get('image')
 if not text and not upload:raise ValidationError('متن یا تصویر وارد کنید.')
 scheduled=None
 if request.data.get('scheduled_at'):
  try:scheduled=parse_datetime(str(request.data['scheduled_at']))
  except ValueError:scheduled=None
  now=timezone.now()
  if not scheduled or timezone.is_naive(scheduled) or not now+timedelta(minutes=5)<=scheduled<=now+timedelta(days=30):raise ValidationError('زمان ارسال باید بین ۵ دقیقه تا ۳۰ روز آینده باشد.')
 if not os.getenv('EITAAYAR_API_TOKEN','').strip():return Response({'detail':'توکن ایتایار روی سرور تنظیم نشده است.'},status=503)
 img=image_data(upload) if upload else None
 if img and len(text)>1000:raise ValidationError('کپشن تصویر حداکثر ۱۰۰۰ نویسه باشد.')
 # Claim the UUID before any provider request. Never resend ambiguous attempts.
 p,created=ChannelPublication.objects.get_or_create(pk=pid,defaults={'owner':request.user,'text':text,'has_image':bool(img),'scheduled_at':scheduled})
 if p.owner_id!=request.user.pk:raise PermissionDenied()
 if not created:return Response(serialize(p))
 data={'chat_id':CHANNEL}
 if scheduled:data['date']=int(scheduled.timestamp())
 if img:
  data['caption']=text
  outcome=call_provider('sendFile',data,{'file':('timoji.jpg',img,'image/jpeg')})
 else:
  data['text']=text;outcome=call_provider('sendMessage',data)
 p.status=outcome;p.save(update_fields=['status'])
 return Response(serialize(p),status=201)

@api_view(['POST'])
def check_provider(request):
 authorize(request)
 return Response({'status':call_provider('getMe')})
