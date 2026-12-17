import hashlib,hmac,json,time,os
from urllib.parse import parse_qsl
from django.core import signing
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

def validate_init(raw,token,now=None):
 if not token or not raw or len(raw)>16384: raise ValueError('invalid init data')
 pairs=parse_qsl(raw,keep_blank_values=True,strict_parsing=True,max_num_fields=40)
 d=dict(pairs)
 if len(d)!=len(pairs): raise ValueError('duplicate keys')
 received=d.pop('hash',''); canonical='\n'.join(f'{k}={d[k]}' for k in sorted(d))
 key=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest()
 expected=hmac.new(key,canonical.encode(),hashlib.sha256).hexdigest()
 if not hmac.compare_digest(expected,received): raise ValueError('invalid signature')
 age=(time.time() if now is None else now)-int(d['auth_date'])
 if age< -30 or age>600: raise ValueError('expired init data')
 user=json.loads(d['user'])
 if not isinstance(user,dict) or type(user.get('id')) is not int or user['id']<=0: raise ValueError('invalid user')
 return user,d.get('start_param','')

def issue(user): return signing.dumps({'uid':user.pk},salt='timoji.auth')
class Bearer(BaseAuthentication):
 def authenticate_header(self,request): return 'Bearer'
 def authenticate(self,request):
  header=request.headers.get('Authorization','')
  if not header: return None
  try:
   scheme,token=header.split(' ',1)
   if scheme!='Bearer': raise ValueError()
   uid=signing.loads(token,salt='timoji.auth',max_age=3600)['uid']
   return get_user_model().objects.get(pk=uid,is_active=True),None
  except Exception: raise AuthenticationFailed('نشست نامعتبر یا منقضی است')
