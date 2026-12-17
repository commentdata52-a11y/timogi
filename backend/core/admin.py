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
