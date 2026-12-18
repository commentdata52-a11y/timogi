"""One explicit operator-requested test message. Expires and never repeats."""
import os,uuid
from datetime import datetime
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import ChannelPublication
from core.publisher import CHANNEL,can_publish,call_provider

DEADLINE=datetime.fromisoformat('2026-12-18T11:25:00+03:30')
REQUEST_ID=uuid.uuid5(uuid.NAMESPACE_URL,'timoji:operator:2026-12-18:10:56:hello-once')

class Command(BaseCommand):
 def handle(self,*args,**kwargs):
  if os.getenv('TIMOJI_EDITORIAL_ENABLED')!='1' or timezone.now()>=DEADLINE:return
  ids=[x.strip() for x in os.getenv('EITAAYAR_PUBLISHER_ID','').split(',') if x.strip()]
  if len(ids)!=1 or not ids[0].isdigit() or not os.getenv('EITAAYAR_API_TOKEN','').strip():
   self.stdout.write('HELLO_TEST not configured');return
  owner=get_user_model().objects.filter(username='eitaa_'+ids[0],is_active=True).first()
  if not owner or not can_publish(owner):
   self.stdout.write('HELLO_TEST no authorized owner');return
  record,created=ChannelPublication.objects.get_or_create(pk=REQUEST_ID,defaults={'owner':owner,'text':'سلام','status':'pending'})
  if not created:
   self.stdout.write('HELLO_TEST already recorded');return
  outcome=call_provider('sendMessage',{'chat_id':CHANNEL,'text':'سلام'})
  record.status=outcome;record.save(update_fields=['status'])
  self.stdout.write('HELLO_TEST '+outcome)
