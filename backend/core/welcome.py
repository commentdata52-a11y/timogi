"""First-visit welcome, only for a verified Eitaa user with write permission."""
import json,logging
from urllib.request import Request,urlopen
from django.utils import timezone
from .models import WelcomeDelivery

logger=logging.getLogger(__name__)
WELCOME_TEXT='به تیموجی خوش آمدید!\nلینک عمومی پست ایتا را وارد کنید، ایموجی‌های دلخواه را انتخاب کنید و لینک واکنش خود را بسازید.\nورود به تیموجی: https://eitaa.com/timoji_app/timojireact\nکانال راهنما و پشتیبانی: https://eitaa.com/timoji_miniapp'

def send_welcome(user,verified,token):
 if verified.get('allows_write_to_pm') is not True:
  return 'not_allowed'
 # The unique row claims the send across concurrent requests. Never resend
 # automatically after an ambiguous network result; avoid duplicate messages.
 delivery,created=WelcomeDelivery.objects.get_or_create(user=user)
 if not created:return delivery.status
 try:
  payload=json.dumps({'token':token,'chat_id':verified['id'],'text':WELCOME_TEXT},ensure_ascii=False).encode('utf-8')
  req=Request('https://eitaayar.ir/api/app/sendMessage',data=payload,headers={'Content-Type':'application/json','Accept':'application/json'},method='POST')
  with urlopen(req,timeout=5) as response:
   result=json.loads(response.read(65536))
  if isinstance(result,dict) and result.get('ok') is True:
   delivery.status='sent';delivery.sent_at=timezone.now()
  else:delivery.status='failed'
 except Exception:
  delivery.status='unknown'
  logger.warning('Eitaa welcome request did not confirm delivery')
 delivery.save(update_fields=['status','sent_at'])
 return delivery.status
