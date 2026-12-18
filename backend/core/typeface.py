"""Site-wide typeface, uploaded once by the authorized Timoji administrator."""
import hashlib
from django.http import HttpResponse
from django.views.decorators.http import require_safe
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response
from .models import GlobalTypeface
from .publisher import can_publish

KEY='tunisia'
EXPECTED_SHA='2f09e4f81bf9dab0f4fb7699d3a6c3fb7a6d5e70e1cf1066e7feac18567e9e30'
EXPECTED_SIZE=36908

@require_safe
def public_font(request):
 font=GlobalTypeface.objects.filter(pk=KEY).first()
 if font is None:
  response=HttpResponse(status=404)
  response['Cache-Control']='no-store'
  return response
 etag='"'+font.digest+'"'
 if request.headers.get('If-None-Match')==etag:
  response=HttpResponse(status=304)
 else:
  response=HttpResponse(bytes(font.data),content_type='font/ttf')
 response['ETag']=etag
 response['Cache-Control']='public, max-age=300, must-revalidate'
 response['X-Content-Type-Options']='nosniff'
 return response

@api_view(['GET','POST'])
def manage_font(request):
 if not can_publish(request.user):raise PermissionDenied('فقط مدیر مجاز می‌تواند فونت سراسری را تغییر دهد.')
 if request.method=='GET':
  return Response({'active':GlobalTypeface.objects.filter(pk=KEY).exists(),'name':'Mj Tunisia Bold'})
 file=request.FILES.get('font')
 if not file or file.size!=EXPECTED_SIZE:
  raise ValidationError('همان فایل اصلی Mj_Tunisia Bd_0.ttf را انتخاب کنید.')
 raw=file.read(EXPECTED_SIZE+1)
 digest=hashlib.sha256(raw).hexdigest()
 if digest!=EXPECTED_SHA or not raw.startswith(b'\x00\x01\x00\x00'):
  raise ValidationError('فایل با نسخه اصلی تأییدشده مطابقت ندارد.')
 GlobalTypeface.objects.update_or_create(pk=KEY,defaults={'data':raw,'digest':digest})
 return Response({'active':True,'name':'Mj Tunisia Bold'})
