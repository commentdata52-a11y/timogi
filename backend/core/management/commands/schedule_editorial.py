"""Operator-authorized editorial scheduling. No public endpoint, no forged login."""
import json,os,uuid
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import quote
import requests
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from core.models import ChannelPublication
from core.publisher import CHANNEL,can_publish

SLOTS={(9,0),(10,30),(14,0),(18,0),(21,0)}
IRAN=ZoneInfo('Asia/Tehran')
QUEUE_PATH=Path(__file__).resolve().parents[2]/'editorial_queue.json'

def schedule_provider(text,when):
 token=os.getenv('EITAAYAR_API_TOKEN','').strip()
 if not token:return 'unconfigured'
 timestamp=int(when.timestamp())
 if when<timezone.now()+timedelta(minutes=5):return 'expired'
 try:
  with requests.Session() as session:
   r=session.post('https://eitaayar.ir/api/'+quote(token,safe=':')+'/sendMessage',data={'chat_id':CHANNEL,'text':text,'date':timestamp,'title':'تقویم محتوایی تیموجی'},timeout=(6,20),allow_redirects=False)
   if not 200<=r.status_code<300:return 'unknown'
   data=r.json()
  if not isinstance(data,dict):return 'unknown'
  if data.get('ok') is False:return 'rejected'
  if data.get('ok') is not True:return 'unknown'
  result=data.get('result')
  # A successful API response alone does not establish a scheduled time.
  if not isinstance(result,dict):return 'unknown'
  try:actual=int(result.get('date',-1))
  except (ValueError,TypeError):return 'unknown'
  chat=result.get('chat')
  if isinstance(chat,dict) and chat.get('username') and str(chat['username']).lstrip('@').lower()!=CHANNEL:return 'unknown'
  return 'scheduled' if abs(actual-timestamp)<=60 else 'unknown'
 except (requests.RequestException,ValueError,TypeError):return 'unknown'

class Command(BaseCommand):
 help='Submit the explicit editorial queue to the Eitaayar provider for future delivery.'
 def handle(self,*args,**kwargs):
  if os.getenv('TIMOJI_EDITORIAL_ENABLED')!='1':
   self.stdout.write('EDITORIAL disabled');return
  ids=[x.strip() for x in os.getenv('EITAAYAR_PUBLISHER_ID','').split(',') if x.strip()]
  if len(ids)!=1 or not ids[0].isdigit() or not os.getenv('EITAAYAR_API_TOKEN','').strip():
   self.stdout.write('EDITORIAL stopped: missing unique authorized owner or provider configuration');return
  owner=get_user_model().objects.filter(username='eitaa_'+ids[0],is_active=True).first()
  if not owner or not can_publish(owner):
   self.stdout.write('EDITORIAL stopped: owner authorization not configured');return
  try:
   raw=json.loads(QUEUE_PATH.read_text(encoding='utf-8'))
   if not isinstance(raw,list) or not 1<=len(raw)<=35:raise ValueError()
   rows=[]
   for item in raw:
    when=parse_datetime(item['scheduled_at']); text=item['text']
    if not when or timezone.is_naive(when) or not isinstance(text,str) or not 1<=len(text)<=4000:raise ValueError()
    local=when.astimezone(IRAN)
    if (local.hour,local.minute) not in SLOTS or local.second!=0 or local.microsecond!=0:raise ValueError()
    rows.append((when,text))
   if len({x[0] for x in rows})!=len(rows) or len({x[0].astimezone(IRAN).date() for x in rows})>7:raise ValueError()
   normalized=[' '.join(text.split()) for _,text in rows]
   if not all(normalized) or len(set(normalized))!=len(rows):raise ValueError()
   rows.sort()
  except (OSError,ValueError,KeyError,TypeError):
   self.stdout.write('EDITORIAL stopped: invalid queue');return
  accepted=0;skipped=0
  for when,text in rows:
   now=timezone.now()
   if when<now+timedelta(minutes=5) or when>now+timedelta(days=30):skipped+=1;continue
   pid=uuid.uuid5(uuid.NAMESPACE_URL,'timoji-editorial/'+CHANNEL+'/'+str(int(when.timestamp())))
   if ChannelPublication.objects.filter(owner=owner,text=text).exclude(pk=pid).exclude(status='rejected').exists():
    self.stdout.write('EDITORIAL skipped: duplicate content')
    skipped+=1;continue
   prior=ChannelPublication.objects.filter(owner=owner,scheduled_at=when).exclude(pk=pid).first()
   if prior:
    if prior.status in ('scheduled','accepted'):skipped+=1;continue
    self.stdout.write('EDITORIAL stopped: existing non-confirmed request at '+when.isoformat());return
   record,created=ChannelPublication.objects.get_or_create(pk=pid,defaults={'owner':owner,'text':text,'scheduled_at':when,'status':'pending'})
   if not created:
    if record.owner_id!=owner.pk or record.status not in ('scheduled','accepted'):
     self.stdout.write('EDITORIAL stopped: prior attempt is not confirmed at '+when.isoformat());return
    skipped+=1;continue
   outcome=schedule_provider(text,when)
   record.status=outcome;record.save(update_fields=['status'])
   self.stdout.write('EDITORIAL '+when.isoformat()+' '+outcome)
   if outcome!='scheduled':
    self.stdout.write('EDITORIAL stopped: provider did not confirm future time; verify in Eitaayar before retrying');return
   accepted+=1
  self.stdout.write(f'EDITORIAL complete scheduled={accepted} skipped={skipped}')
