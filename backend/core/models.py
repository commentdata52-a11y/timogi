import uuid
from django.db import models
from django.conf import settings
U=settings.AUTH_USER_MODEL
class Channel(models.Model):
 owner=models.ForeignKey(U,on_delete=models.CASCADE); handle=models.SlugField(max_length=64); title=models.CharField(max_length=120); approved=models.BooleanField(default=False); auto=models.BooleanField(default=False); max_reactions=models.PositiveSmallIntegerField(default=3); negative=models.BooleanField(default=True); anonymous=models.BooleanField(default=True); defaults=models.JSONField(default=list); created=models.DateTimeField(auto_now_add=True)
 class Meta: constraints=[models.UniqueConstraint(fields=['owner','handle'],name='unique_owner_channel_handle')]
 def __str__(self): return self.title
class Pack(models.Model):
 owner=models.ForeignKey(U,on_delete=models.CASCADE); name=models.CharField(max_length=100); category=models.CharField(max_length=30); public=models.BooleanField(default=False); approved=models.BooleanField(default=False); created=models.DateTimeField(auto_now_add=True)
 def __str__(self): return self.name
class Emoji(models.Model):
 pack=models.ForeignKey(Pack,on_delete=models.CASCADE,related_name='emojis'); name=models.CharField(max_length=80); file=models.FileField(upload_to='emoji/%Y/%m/'); created=models.DateTimeField(auto_now_add=True)
class Post(models.Model):
 id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False); channel=models.ForeignKey(Channel,on_delete=models.CASCADE); message_id=models.PositiveBigIntegerField(null=True,blank=True); text=models.CharField(max_length=2000,blank=True); allowed=models.JSONField(default=list); active=models.BooleanField(default=True); created=models.DateTimeField(auto_now_add=True); starts=models.DateTimeField(null=True,blank=True); ends=models.DateTimeField(null=True,blank=True)
 class Meta: constraints=[models.UniqueConstraint(fields=['channel','message_id'],name='unique_channel_message')]
class Reaction(models.Model):
 post=models.ForeignKey(Post,on_delete=models.CASCADE,related_name='reactions'); user=models.ForeignKey(U,on_delete=models.CASCADE); emoji=models.CharField(max_length=64); created=models.DateTimeField(auto_now_add=True)
 class Meta: constraints=[models.UniqueConstraint(fields=['post','user','emoji'],name='unique_reaction')]
class Favorite(models.Model):
 user=models.ForeignKey(U,on_delete=models.CASCADE); pack=models.ForeignKey(Pack,on_delete=models.CASCADE)
 class Meta: constraints=[models.UniqueConstraint(fields=['user','pack'],name='unique_favorite')]
class Report(models.Model):
 user=models.ForeignKey(U,on_delete=models.CASCADE); pack=models.ForeignKey(Pack,on_delete=models.CASCADE); reason=models.CharField(max_length=500); resolved=models.BooleanField(default=False); created=models.DateTimeField(auto_now_add=True)

class WelcomeDelivery(models.Model):
 user=models.OneToOneField(U,on_delete=models.CASCADE)
 status=models.CharField(max_length=16,default='pending')
 attempted=models.DateTimeField(auto_now_add=True)
 sent_at=models.DateTimeField(null=True,blank=True)

class ChannelPublication(models.Model):
 id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
 owner=models.ForeignKey(U,on_delete=models.CASCADE)
 text=models.TextField(blank=True)
 has_image=models.BooleanField(default=False)
 scheduled_at=models.DateTimeField(null=True,blank=True)
 status=models.CharField(max_length=16,default='pending')
 created=models.DateTimeField(auto_now_add=True)

class GlobalTypeface(models.Model):
 key=models.CharField(max_length=32,primary_key=True)
 data=models.BinaryField()
 digest=models.CharField(max_length=64)
 updated=models.DateTimeField(auto_now=True)

class ChannelPublisherConnection(models.Model):
 channel=models.OneToOneField(Channel,on_delete=models.CASCADE,related_name='publisher_connection')
 encrypted_token=models.BinaryField()
 updated=models.DateTimeField(auto_now=True)

class AutoPublication(models.Model):
 post=models.OneToOneField(Post,on_delete=models.CASCADE,primary_key=True,related_name='auto_publication')
 status=models.CharField(max_length=16,default='pending')
 created=models.DateTimeField(auto_now_add=True)

class Appearance(models.Model):
 theme=models.CharField('رنگ پیش‌فرض',max_length=16,choices=[
  ('peach','هلویی'),('mint','فیروزه‌ای'),('ocean','آبی'),('lavender','بنفش')
 ],default='peach')
 notice=models.CharField('اطلاعیه و امکانات تازه',max_length=360,blank=True)
 visible=models.BooleanField('نمایش اطلاعیه در خانه',default=False)
 class Meta:
  verbose_name='ظاهر و اطلاعیه'
  verbose_name_plural='ظاهر و اطلاعیه‌ها'
 def __str__(self):return 'تنظیمات تیموجی'
