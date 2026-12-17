from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth import get_user_model
from core.models import Channel,Post,Pack
from core.views import BASE
import os
class Command(BaseCommand):
 def handle(self,*args,**kw):
  if os.getenv('DEMO_MODE')!='1':raise CommandError('DEMO_MODE required')
  u,_=get_user_model().objects.get_or_create(username='seed_demo',defaults={'first_name':'نمونه'})
  c,_=Channel.objects.get_or_create(handle='timoji_sample',defaults={'owner':u,'title':'کانال نمونه تیموجی','approved':True,'auto':True,'defaults':BASE[:6]})
  p,_=Post.objects.get_or_create(channel=c,message_id=1,defaults={'text':'به تیموجی خوش آمدید! واکنش خود را ثبت کنید.','allowed':BASE[:6]})
  self.stdout.write('/?post='+str(p.pk))
