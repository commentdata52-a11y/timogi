import os,time,json,hmac,hashlib
from urllib.parse import urlencode
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .models import Channel,Post,Reaction
from .auth import validate_init
@override_settings(SECURE_SSL_REDIRECT=False)
class SignatureTests(TestCase):
 def test_signature_and_tamper(self):
  d={'auth_date':str(int(time.time())),'user':json.dumps({'id':123})}; key=hmac.new(b'WebAppData',b'test-token',hashlib.sha256).digest(); d['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(d.items())).encode(),hashlib.sha256).hexdigest(); raw=urlencode(d)
  self.assertEqual(validate_init(raw,'test-token')[0]['id'],123)
  with self.assertRaises(ValueError):validate_init(raw,'wrong')
  with self.assertRaises(ValueError):validate_init(raw,'test-token',now=time.time()+700)
@override_settings(SECURE_SSL_REDIRECT=False)
class ReactionTests(TestCase):
 def setUp(self):
  U=get_user_model(); self.owner=U.objects.create_user('owner');self.user=U.objects.create_user('viewer'); self.c=Channel.objects.create(owner=self.owner,handle='sample',title='sample',approved=True,max_reactions=1);self.p=Post.objects.create(channel=self.c,message_id=1,allowed=['👍','❤️']);self.api=APIClient(secure=True);self.api.force_authenticate(self.user);self.url=f'/api/posts/{self.p.pk}/react/'
 def test_idempotence_limit_remove(self):
  for _ in range(2):self.assertEqual(self.api.post(self.url,{'emoji':'👍','selected':True},format='json').status_code,200)
  self.assertEqual(Reaction.objects.count(),1);self.assertEqual(self.api.post(self.url,{'emoji':'❤️','selected':True},format='json').status_code,400);self.assertEqual(self.api.post(self.url,{'emoji':'👍','selected':False},format='json').status_code,200);self.assertEqual(Reaction.objects.count(),0)
 def test_non_owner(self):self.assertEqual(self.api.patch(f'/api/channels/{self.c.pk}/',{'auto':True},format='json').status_code,404)
 def test_closed(self):
  self.p.active=False;self.p.save();self.assertEqual(self.api.post(self.url,{'emoji':'👍','selected':True},format='json').status_code,400)

 def test_two_users_same_heart(self):
  other=get_user_model().objects.create_user('second_viewer')
  def count(response):
   self.assertEqual(response.status_code,200)
   hearts=[e for e in response.data['reactions'] if e['id']=='❤️']
   self.assertEqual(len(hearts),1)
   return hearts[0]['count']
  self.assertEqual(count(self.api.post(self.url,{'emoji':'❤️','selected':True},format='json')),1)
  self.api.force_authenticate(other)
  self.assertEqual(count(self.api.post(self.url,{'emoji':'❤️','selected':True},format='json')),2)
  self.assertEqual(count(self.api.post(self.url,{'emoji':'❤️','selected':True},format='json')),2)
  self.api.force_authenticate(self.user)
  self.assertEqual(count(self.api.post(self.url,{'emoji':'❤️','selected':False},format='json')),1)
  self.api.force_authenticate(other)
  self.assertEqual(count(self.api.post(self.url,{'emoji':'❤️','selected':False},format='json')),0)

@override_settings(SECURE_SSL_REDIRECT=False)
class LoginConfigurationTests(TestCase):
 def test_missing_token_is_explicit(self):
  with patch.dict(os.environ,{'EITAA_TOKEN':''}):
   r=APIClient(secure=True).post('/api/login/',{'initData':'x'},format='json')
   self.assertEqual(r.status_code,503)
   self.assertEqual(r.data['code'],'eitaa_not_configured')
 def test_missing_data_is_explicit(self):
  with patch.dict(os.environ,{'EITAA_TOKEN':'test-token'}):
   r=APIClient(secure=True).post('/api/login/',{},format='json')
   self.assertEqual(r.status_code,400)
   self.assertEqual(r.data['code'],'missing_init_data')

@override_settings(SECURE_SSL_REDIRECT=False)
class IndependentLinkTests(TestCase):
 def test_no_approval_and_independent_workspaces(self):
  U=get_user_model(); a=U.objects.create_user('alpha'); b=U.objects.create_user('beta'); api=APIClient(secure=True)
  payload={'url':'https://eitaa.com/example_channel/5','allowed':['👍','❤️']}
  api.force_authenticate(a); first=api.post('/api/posts/',payload,format='json'); self.assertEqual(first.status_code,201)
  self.assertFalse(Channel.objects.get(owner=a,handle='example_channel').approved)
  api.force_authenticate(b); second=api.post('/api/posts/',payload,format='json'); self.assertEqual(second.status_code,201); self.assertNotEqual(first.data['id'],second.data['id'])
  self.assertEqual(api.patch('/api/posts/'+first.data['id']+'/',{'active':False},format='json').status_code,403)
  self.assertEqual(api.post('/api/posts/'+first.data['id']+'/react/',{'emoji':'👍','selected':True},format='json').status_code,200)
  self.assertEqual(len(api.get('/api/posts/').data),1)
  api.force_authenticate(user=None); self.assertEqual(api.get('/api/posts/'+first.data['id']+'/').status_code,200)

@override_settings(SECURE_SSL_REDIRECT=False)
class WelcomeTests(TestCase):
 def setUp(self):
  self.user=get_user_model().objects.create_user('eitaa_123')
 def test_no_permission_no_send(self):
  from .welcome import send_welcome
  with patch('core.welcome.urlopen') as send:
   self.assertEqual(send_welcome(self.user,{'id':123},'test-token'),'not_allowed')
   send.assert_not_called()
 def test_once_with_signed_permission(self):
  from .welcome import send_welcome
  from .models import WelcomeDelivery
  with patch('core.welcome.urlopen') as send:
   send.return_value.__enter__.return_value.read.return_value=b'{"ok":true,"result":"success"}'
   for _ in range(2):self.assertEqual(send_welcome(self.user,{'id':123,'allows_write_to_pm':True},'test-token'),'sent')
   self.assertEqual(send.call_count,1)
   self.assertIsNotNone(WelcomeDelivery.objects.get(user=self.user).sent_at)
   self.assertEqual(send.call_args.args[0].full_url,'https://eitaayar.ir/api/app/sendMessage')
 def test_unconfirmed_delivery_does_not_duplicate(self):
  from .welcome import send_welcome
  with patch('core.welcome.urlopen',side_effect=TimeoutError) as send:
   for _ in range(2):self.assertEqual(send_welcome(self.user,{'id':123,'allows_write_to_pm':True},'test-token'),'unknown')
   self.assertEqual(send.call_count,1)
 def test_demo_removed(self):
  with patch.dict(os.environ,{'DEMO_MODE':'1'}):
   self.assertEqual(APIClient(secure=True).post('/api/demo/',{},format='json').status_code,404)

@override_settings(SECURE_SSL_REDIRECT=False)
class PublicationTests(TestCase):
 def setUp(self):
  from uuid import uuid4
  self.pid=str(uuid4());self.user=get_user_model().objects.create_user('eitaa_123');self.other=get_user_model().objects.create_user('eitaa_456');self.api=APIClient(secure=True);self.api.force_authenticate(self.user)
 def test_no_access_by_default_and_other_user(self):
  with patch.dict(os.environ,{'EITAAYAR_PUBLISHER_ID':''}):self.assertEqual(self.api.get('/api/publisher/').status_code,403)
  with patch.dict(os.environ,{'EITAAYAR_PUBLISHER_ID':'123','EITAAYAR_API_TOKEN':'fake'}),patch('core.publisher.call_provider') as call:
   self.api.force_authenticate(self.other);self.assertEqual(self.api.post('/api/publisher/',{'id':self.pid,'text':'test','confirm':'yes'},format='json').status_code,403);call.assert_not_called()
 def test_confirmation_fixed_destination_and_no_duplicate(self):
  with patch.dict(os.environ,{'EITAAYAR_PUBLISHER_ID':'123','EITAAYAR_API_TOKEN':'fake'}),patch('core.publisher.call_provider',return_value='accepted') as call:
   payload={'id':self.pid,'text':'sample','chat_id':'unrelated'}
   self.assertEqual(self.api.post('/api/publisher/',payload,format='json').status_code,400)
   payload['confirm']='yes'
   for _ in range(2):self.assertIn(self.api.post('/api/publisher/',payload,format='json').status_code,[200,201])
   call.assert_called_once_with('sendMessage',{'chat_id':'timoji_miniapp','text':'sample'})
 def test_unknown_not_retried(self):
  with patch.dict(os.environ,{'EITAAYAR_PUBLISHER_ID':'123','EITAAYAR_API_TOKEN':'fake'}),patch('core.publisher.call_provider',return_value='unknown') as call:
   for _ in range(2):self.assertEqual(self.api.post('/api/publisher/',{'id':self.pid,'text':'sample','confirm':'yes'},format='json').data['status'],'unknown')
   self.assertEqual(call.call_count,1)

@override_settings(SECURE_SSL_REDIRECT=False)
class EditorialTests(TestCase):
 def test_no_operator_flag_no_send(self):
  from django.core.management import call_command
  with patch.dict(os.environ,{'TIMOJI_EDITORIAL_ENABLED':'0'}),patch('core.management.commands.schedule_editorial.schedule_provider') as send:
   call_command('schedule_editorial');send.assert_not_called()
 def test_provider_confirmation_requires_date(self):
  from core.management.commands.schedule_editorial import schedule_provider
  from django.utils import timezone
  from datetime import timedelta
  when=timezone.now()+timedelta(hours=1)
  with patch.dict(os.environ,{'EITAAYAR_API_TOKEN':'fake'}),patch('core.management.commands.schedule_editorial.requests.Session') as sess:
   response=sess.return_value.__enter__.return_value.post.return_value;response.status_code=200;response.json.return_value={'ok':True,'result':{'date':0}}
   self.assertEqual(schedule_provider('text',when),'unknown')
   response.json.return_value={'ok':True,'result':{'date':int(when.timestamp()),'chat':{'username':'timoji_miniapp'}}}
   self.assertEqual(schedule_provider('text',when),'scheduled')
   self.assertEqual(sess.return_value.__enter__.return_value.post.call_args.kwargs['data']['chat_id'],'timoji_miniapp')
 def test_idempotent_queue(self):
  from django.core.management import call_command
  from django.utils import timezone
  from datetime import timedelta
  from zoneinfo import ZoneInfo
  from core.models import ChannelPublication
  from pathlib import Path
  from tempfile import TemporaryDirectory
  owner=get_user_model().objects.create_user('eitaa_123')
  when=(timezone.now().astimezone(ZoneInfo('Asia/Tehran'))+timedelta(days=1)).replace(hour=9,minute=0,second=0,microsecond=0)
  with TemporaryDirectory() as d:
   q=Path(d)/'q.json';q.write_text(json.dumps([{'scheduled_at':when.isoformat(),'text':'test'}]))
   with patch.dict(os.environ,{'TIMOJI_EDITORIAL_ENABLED':'1','EITAAYAR_PUBLISHER_ID':'123','EITAAYAR_API_TOKEN':'fake'}),patch('core.management.commands.schedule_editorial.QUEUE_PATH',q),patch('core.management.commands.schedule_editorial.schedule_provider',return_value='scheduled') as send:
    call_command('schedule_editorial');call_command('schedule_editorial');self.assertEqual(send.call_count,1);self.assertEqual(ChannelPublication.objects.filter(owner=owner,status='scheduled').count(),1)

@override_settings(SECURE_SSL_REDIRECT=False)
class HelloOnceTests(TestCase):
 def test_single_send(self):
  from django.core.management import call_command
  from django.contrib.auth import get_user_model
  from datetime import datetime
  from unittest.mock import patch
  import os
  get_user_model().objects.create_user('eitaa_123')
  with patch.dict(os.environ,{'TIMOJI_EDITORIAL_ENABLED':'1','EITAAYAR_PUBLISHER_ID':'123','EITAAYAR_API_TOKEN':'fake'}),patch('core.management.commands.send_hello_once.timezone.now',return_value=datetime.fromisoformat('2026-12-18T11:00:00+03:30')),patch('core.management.commands.send_hello_once.call_provider',return_value='accepted') as send:
   call_command('send_hello_once');call_command('send_hello_once')
   send.assert_called_once_with('sendMessage',{'chat_id':'timoji_miniapp','text':'سلام'})

@override_settings(SECURE_SSL_REDIRECT=False)
class GlobalTypefaceTests(TestCase):
 def test_global_font_access_and_exact_upload(self):
  from django.core.files.uploadedfile import SimpleUploadedFile
  from core.models import GlobalTypeface
  owner=get_user_model().objects.create_user('eitaa_123');other=get_user_model().objects.create_user('eitaa_456')
  api=APIClient(secure=True)
  raw=b'\x00\x01\x00\x00'+b'x'*32
  def upload(content):return api.post('/api/typeface/manage/',{'font':SimpleUploadedFile('sample.ttf',content)},format='multipart')
  self.assertEqual(api.get('/api/typeface.ttf').status_code,404)
  with patch.dict(os.environ,{'EITAAYAR_PUBLISHER_ID':'123'}),patch('core.typeface.EXPECTED_SIZE',len(raw)),patch('core.typeface.EXPECTED_SHA',hashlib.sha256(raw).hexdigest()):
   api.force_authenticate(other);self.assertEqual(upload(raw).status_code,403)
   api.force_authenticate(owner);self.assertEqual(upload(raw[:-1]+b'y').status_code,400);self.assertFalse(GlobalTypeface.objects.exists())
   self.assertEqual(upload(raw).status_code,200);self.assertTrue(api.get('/api/typeface/manage/').data['active'])
   api.force_authenticate(user=None);r=api.get('/api/typeface.ttf');self.assertEqual(r.status_code,200);self.assertEqual(r.content,raw);self.assertEqual(r['Content-Type'],'font/ttf');self.assertEqual(api.get('/api/typeface.ttf',HTTP_IF_NONE_MATCH=r['ETag']).status_code,304)

@override_settings(SECURE_SSL_REDIRECT=False)
class AutoPublisherTests(TestCase):
 def test_connection_and_idempotent_publish(self):
  import uuid
  from core.models import ChannelPublisherConnection,AutoPublication
  u=get_user_model().objects.create_user('eitaa_111');other=get_user_model().objects.create_user('eitaa_222');c=Channel.objects.create(owner=u,handle='example_channel',title='Example',defaults=['👍','❤️']);api=APIClient(secure=True);path=f'/api/channels/{c.pk}/';secret='sample-token-123456';pid=str(uuid.uuid4())
  api.force_authenticate(other);self.assertEqual(api.get(path+'connection/').status_code,404)
  api.force_authenticate(u)
  with patch.dict(os.environ,{'EITAA_MINIAPP_URL':'https://eitaa.com/timoji_app/timojireact'}),patch('core.auto_publisher.provider') as provider:
   provider.return_value=('accepted',{'id':123});r=api.post(path+'connection/',{'token':secret,'confirm':True},format='json');self.assertEqual(r.status_code,200);self.assertNotIn(secret,str(r.data));self.assertNotIn(secret.encode(),bytes(ChannelPublisherConnection.objects.get(channel=c).encrypted_token))
   provider.return_value=('accepted',{'message_id':44,'chat':{'username':'example_channel'}});payload={'id':pid,'text':'hello','confirm':True}
   r=api.post(path+'publish/',payload,format='json');self.assertEqual(r.status_code,201);self.assertEqual(r.data['status'],'accepted');self.assertIn('startapp='+pid,provider.call_args.args[2]['text']);self.assertEqual(provider.call_args.args[2]['chat_id'],'example_channel');self.assertEqual(Post.objects.get(pk=pid).message_id,44);self.assertTrue(Post.objects.get(pk=pid).active)
   self.assertEqual(api.post(path+'publish/',payload,format='json').status_code,200);self.assertEqual(provider.call_count,2)
   pid2=str(uuid.uuid4());provider.return_value=('unknown',None);r=api.post(path+'publish/',{'id':pid2,'text':'other','confirm':True},format='json');self.assertEqual(r.data['status'],'unknown');self.assertIsNone(Post.objects.get(pk=pid2).message_id);self.assertFalse(Post.objects.get(pk=pid2).active)
   self.assertEqual(api.delete(path+'connection/').status_code,200);self.assertFalse(ChannelPublisherConnection.objects.filter(channel=c).exists());c.refresh_from_db();self.assertFalse(c.auto)

@override_settings(SECURE_SSL_REDIRECT=False)
class MultiAccountLaunchTests(TestCase):
 def test_two_distinct_signed_accounts_and_reopen(self):
  U=get_user_model();client=APIClient(secure=True)
  def launch(uid,age=0):
   d={'auth_date':str(int(time.time())-age),'user':json.dumps({'id':uid,'first_name':'کاربر تازه'})};key=hmac.new(b'WebAppData',b'multi-account-test',hashlib.sha256).digest();d['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(d.items())).encode(),hashlib.sha256).hexdigest();return client.post('/api/login/',{'initData':urlencode(d)},format='json')
  with patch.dict(os.environ,{'EITAA_TOKEN':'multi-account-test','EITAAYAR_PUBLISHER_ID':'77516432'}):
   for uid in (901234,901235,901234):
    client.credentials();r=launch(uid);self.assertEqual(r.status_code,200);self.assertFalse(r.data['publisher']);client.credentials(HTTP_AUTHORIZATION='Bearer '+r.data['token']);self.assertEqual(client.get('/api/me/').status_code,200);self.assertEqual(client.get('/api/channels/').status_code,200);self.assertEqual(client.get('/api/posts/').status_code,200);self.assertEqual(client.get('/api/packs/').status_code,200)
   client.credentials();self.assertEqual(launch(901235,700).data['code'],'expired_init_data');self.assertEqual(U.objects.filter(username__in=['eitaa_901234','eitaa_901235']).count(),2)

@override_settings(SECURE_SSL_REDIRECT=False)
class ReleaseTests(TestCase):
 def test_dashboard_and_signed_preferences(self):
  from .models import Appearance
  from .admin import dashboard_metrics
  Appearance.objects.create(pk=1,theme='mint',notice='خبر تازه',visible=True)
  d={'auth_date':str(int(time.time())),'user':json.dumps({'id':912,'photo_url':'https://cdn.eitaa.com/a.png'})}
  key=hmac.new(b'WebAppData',b'local-test',hashlib.sha256).digest()
  d['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(d.items())).encode(),hashlib.sha256).hexdigest()
  with patch.dict(os.environ,{'EITAA_TOKEN':'local-test'}):
   for _ in range(2):
    r=self.client.post('/api/login/',{'initData':urlencode(d)})
    self.assertEqual((r.data['avatar'],r.data['notice'],r.data['theme']),('https://cdn.eitaa.com/a.png','خبر تازه','mint'))
   self.assertEqual([x[1] for x in dashboard_metrics()][:2],[1,1])
   d['user']='{"id":999}'
   self.assertEqual(self.client.post('/api/login/',{'initData':urlencode(d)}).status_code,403)
  self.client.force_login(get_user_model().objects.create_superuser('owner'))
  self.assertContains(self.client.get('/admin/'),'وضعیت تیموجی')
  self.client.force_login(get_user_model().objects.create_user('staff',is_staff=True))
  self.assertNotContains(self.client.get('/admin/'),'وضعیت تیموجی')

 def test_avatar_restrictions(self):
  from .views import account_photo
  for url in ['https://eitaa.com.evil.example/a','https://eitaa.com@evil.example/a','http://eitaa.com/a','data:image/png;base64,aa',123]:
   self.assertEqual(account_photo({'photo_url':url}),'')

 def test_provider_receipt(self):
  from .publisher import call_provider
  with patch.dict(os.environ,{'EITAAYAR_API_TOKEN':'fake'}),patch('core.publisher.requests.Session') as sess:
   r=sess.return_value.__enter__.return_value.post.return_value
   for status,receipt,want in [(200,{},'unknown'),(200,{'date':101,'chat':{'username':'other'}},'unknown'),(500,{'date':101},'unknown'),(200,{'date':101},'scheduled')]:
    r.status_code=status
    r.json.return_value={'ok':True,'result':receipt}
    self.assertEqual(call_provider('sendMessage',{'date':101}),want)

class ReadinessTests(TestCase):
 def test_probe_reaches_database_over_tls_proxy(self):
  response=self.client.get('/healthz',HTTP_X_FORWARDED_PROTO='https')
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.content,b'ok')
  self.assertIn('no-store',response['Cache-Control'])
  self.assertEqual(self.client.post('/healthz',secure=True).status_code,405)

 def test_probe_fails_closed_without_database(self):
  from django.db import OperationalError
  with patch('core.health.connection.cursor',side_effect=OperationalError('private details')):
   response=self.client.get('/healthz',secure=True)
  self.assertEqual(response.status_code,503)
  self.assertEqual(response.content,b'unavailable')
