"""Publish via an authorized Eitaayar connection, attaching a unique miniapp link.
No read/modify capability over independently posted Eitaa messages is implied."""
import os,re,uuid,base64,hashlib,hmac
from urllib.parse import quote,urlsplit,parse_qs
import requests
from cryptography.fernet import Fernet,InvalidToken
from django.conf import settings
from django.db import transaction,IntegrityError
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError,PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.decorators import throttle_classes
from .models import Channel,ChannelPublisherConnection,Post,AutoPublication
from .publisher import CHANNEL,can_publish
from .views import owned_channel,valid_emoji,BASE,NEG,link,pdata

class PublishRate(UserRateThrottle):
 rate='10/min'
 scope='channel_publish'

def vault():
 key=hmac.new(settings.SECRET_KEY.encode(),b'timoji.channel.publisher.v1',hashlib.sha256).digest()
 return Fernet(base64.urlsafe_b64encode(key))

def official(c,u):
 return c.handle==CHANNEL and can_publish(u) and bool(os.getenv('EITAAYAR_API_TOKEN','').strip())

def provider(token,method,data=None):
 if method not in ('getMe','sendMessage'):raise ValueError()
 try:
  with requests.Session() as s:
   r=s.post('https://eitaayar.ir/api/'+quote(token,safe=':')+'/'+method,data=data or {},timeout=(6,20),allow_redirects=False)
   if r.status_code>=500 or 300<=r.status_code<400:return 'unknown',None
   result=r.json()
  if not isinstance(result,dict):return 'unknown',None
  if result.get('ok') is False:return 'rejected',None
  if result.get('ok') is True and 200<=r.status_code<300:return 'accepted',result.get('result')
  return 'unknown',None
 except (requests.RequestException,ValueError,TypeError):
  return 'unknown',None

def connection_info(c,u):
 return {'connected':official(c,u) or ChannelPublisherConnection.objects.filter(channel=c).exists(),'official':official(c,u),'auto':c.auto}

@api_view(['GET','POST','DELETE'])
@throttle_classes([PublishRate])
def connect(request,pk):
 c=owned_channel(request.user,pk)
 if request.method=='GET':return Response(connection_info(c,request.user))
 if request.method=='DELETE':
  ChannelPublisherConnection.objects.filter(channel=c).delete()
  c.auto=False;c.save(update_fields=['auto'])
  return Response(connection_info(c,request.user))
 if request.data.get('confirm') is not True:raise ValidationError('تأیید مجوز انتشار در کانال الزامی است.')
 if official(c,request.user):
  c.auto=True;c.save(update_fields=['auto']);return Response(connection_info(c,request.user))
 raw=request.data.get('token','')
 if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9:_-]{10,256}',raw.strip()):raise ValidationError('توکن معتبر ایتایار را وارد کنید.')
 token=raw.strip()
 # Do not log credential, URL, or provider response; getMe validates token only.
 state,_=provider(token,'getMe')
 if state!='accepted':raise ValidationError('اعتبارسنجی توکن ایتایار موفق نبود؛ توکن و دسترسی را بررسی کنید.')
 with transaction.atomic():
  ChannelPublisherConnection.objects.update_or_create(channel=c,defaults={'encrypted_token':vault().encrypt(token.encode())})
  c.auto=True;c.save(update_fields=['auto'])
 return Response(connection_info(c,request.user))

def serialize(item,u):
 p=item.post
 return {'id':str(p.pk),'status':item.status,'post':pdata(p,u) if item.status=='accepted' else None,'link':link(p),'text':p.text,'created':item.created}

@api_view(['GET','POST'])
@throttle_classes([PublishRate])
def publish(request,pk):
 c=owned_channel(request.user,pk)
 if request.method=='GET':
  return Response([serialize(x,request.user) for x in AutoPublication.objects.filter(post__channel=c).select_related('post','post__channel').order_by('-created')[:12]])
 if request.data.get('confirm') is not True:raise ValidationError('انتشار در کانال را تأیید کنید.')
 try:pid=uuid.UUID(str(request.data.get('id','')))
 except (ValueError,TypeError,AttributeError):raise ValidationError('شناسه درخواست نامعتبر است.')
 old=AutoPublication.objects.filter(post_id=pid).select_related('post','post__channel').first()
 if old:
  if old.post.channel_id!=c.pk:raise PermissionDenied()
  return Response(serialize(old,request.user))
 if not c.auto:raise ValidationError('اتصال خودکار واکنش را فعال کنید.')
 body=request.data.get('text','')
 if not isinstance(body,str) or not body.strip() or len(body)>2000:raise ValidationError('متن پست باید بین ۱ تا ۲۰۰۰ نویسه باشد.')
 body=body.strip()
 if official(c,request.user):token=os.getenv('EITAAYAR_API_TOKEN','').strip()
 else:
  conn=ChannelPublisherConnection.objects.filter(channel=c).first()
  if not conn:raise ValidationError('ابتدا اتصال ایتایار را ثبت کنید.')
  try:token=vault().decrypt(bytes(conn.encrypted_token)).decode()
  except (InvalidToken,ValueError,UnicodeError):raise ValidationError('اتصال نیاز به ثبت مجدد دارد.')
 allowed=valid_emoji(request.user,c.defaults or BASE[:6])
 allowed=[x for x in allowed if c.negative or x not in NEG]
 if not allowed:raise ValidationError('حداقل یک ایموجی مجاز انتخاب کنید.')
 # Build the official deep link before publication; never guess an Eitaa message ID.
 p=Post(id=pid,channel=c,text=body,allowed=allowed,active=False,message_id=None)
 button=link(p)
 parsed=urlsplit(button)
 if parsed.scheme!='https' or parsed.netloc!='eitaa.com' or not parse_qs(parsed.query).get('btn'):raise ValidationError('لینک رسمی برنامک روی سرور تنظیم نشده است.')
 try:
  with transaction.atomic():
   p.save(force_insert=True)
   item=AutoPublication.objects.create(post=p)
 except IntegrityError:
  item=AutoPublication.objects.filter(post_id=pid,post__channel=c).select_related('post','post__channel').first()
  if not item:raise PermissionDenied()
  return Response(serialize(item,request.user))
 outcome,result=provider(token,'sendMessage',{'chat_id':c.handle,'text':body+'\n\n'+button})
 if outcome=='accepted':
  try:
   mid=result['message_id']; handle=result['chat']['username']
   if type(mid) is not int or not 1<=mid<2**63 or not isinstance(handle,str) or handle.lstrip('@').lower()!=c.handle:raise ValueError()
   # Verify source and activate only when the provider confirms the actual message ID.
   with transaction.atomic():
    p.message_id=mid;p.active=True;p.save(update_fields=['message_id','active'])
    item.status='accepted';item.save(update_fields=['status'])
  except (TypeError,ValueError,KeyError,IntegrityError):
   outcome='unknown';p.refresh_from_db()
 if outcome!='accepted':
  item.status=outcome;item.save(update_fields=['status'])
 return Response(serialize(item,request.user),status=201)
