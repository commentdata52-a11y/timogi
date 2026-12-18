from django.contrib import admin
from .models import Channel,Pack,Emoji,Post,Reaction,Favorite,Report
@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
 list_display=('title','handle','owner','approved','auto'); list_filter=('approved','auto'); search_fields=('title','handle'); actions=['approve']
 @admin.action(description='تأیید مالکیت بررسی‌شده کانال')
 def approve(self,request,qs): qs.update(approved=True)
@admin.register(Pack)
class PackAdmin(admin.ModelAdmin):
 list_display=('name','owner','category','public','approved'); list_filter=('approved','public'); actions=['approve']
 @admin.action(description='تأیید بسته')
 def approve(self,request,qs): qs.update(approved=True)
admin.site.register([Emoji,Post,Reaction,Favorite,Report]); admin.site.site_header='مدیریت مرکزی تیموجی'

from datetime import timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Appearance,ChannelPublisherConnection,ChannelPublication

@admin.register(Appearance)
class AppearanceAdmin(admin.ModelAdmin):
 def has_add_permission(self,request):
  return not Appearance.objects.exists() and super().has_add_permission(request)
 def save_model(self,request,obj,form,change):
  obj.pk=1
  super().save_model(request,obj,form,change)

@admin.register(ChannelPublication)
class PublicationAdmin(admin.ModelAdmin):
 list_display=('scheduled_at','status','has_image','created')
 list_filter=('status','has_image')
 ordering=('-scheduled_at',)
 def has_add_permission(self,request):return False
 def has_change_permission(self,request,obj=None):return False
 def has_delete_permission(self,request,obj=None):return False

admin.site.unregister(Report)
@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
 list_display=('pack','reason','created','resolved')
 list_filter=('resolved',)
 readonly_fields=('user','pack','reason','created')
 actions=['resolve']
 def has_add_permission(self,request):return False
 @admin.action(description='علامت‌گذاری به عنوان بررسی‌شده')
 def resolve(self,request,qs):qs.update(resolved=True)

def dashboard_metrics():
 users=get_user_model().objects.filter(username__regex=r'^eitaa_[1-9][0-9]*$',is_active=True,last_login__isnull=False)
 return [
  ('حساب‌های دارای ورود ثبت‌شده',users.count()),
  ('ورود در ۲۴ ساعت اخیر',users.filter(last_login__gte=timezone.now()-timedelta(days=1)).count()),
  ('کانال‌های دارای اتصال اختصاصی',ChannelPublisherConnection.objects.values('channel__handle').distinct().count()),
  ('پست‌های دارای شناسه پیام',Post.objects.filter(message_id__isnull=False).count()),
  ('واکنش‌های موجود',Reaction.objects.count()),
  ('گزارش‌های باز',Report.objects.filter(resolved=False).count()),
 ]
