import uuid
from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
CASCADE=django.db.models.deletion.CASCADE
def fk(to,**kw):return models.ForeignKey(on_delete=CASCADE,to=to,**kw)
def idfield():return ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID'))
def created():return ('created',models.DateTimeField(auto_now_add=True))
class Migration(migrations.Migration):
 initial=True
 dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
 operations=[
 migrations.CreateModel(name='Channel',fields=[idfield(),('handle',models.SlugField(max_length=64,unique=True)),('title',models.CharField(max_length=120)),('approved',models.BooleanField(default=False)),('auto',models.BooleanField(default=False)),('max_reactions',models.PositiveSmallIntegerField(default=3)),('negative',models.BooleanField(default=True)),('anonymous',models.BooleanField(default=True)),('defaults',models.JSONField(default=list)),created(),('owner',fk(settings.AUTH_USER_MODEL))]),
 migrations.CreateModel(name='Pack',fields=[idfield(),('name',models.CharField(max_length=100)),('category',models.CharField(max_length=30)),('public',models.BooleanField(default=False)),('approved',models.BooleanField(default=False)),created(),('owner',fk(settings.AUTH_USER_MODEL))]),
 migrations.CreateModel(name='Emoji',fields=[idfield(),('name',models.CharField(max_length=80)),('file',models.FileField(upload_to='emoji/%Y/%m/')),created(),('pack',fk('core.pack',related_name='emojis'))]),
 migrations.CreateModel(name='Post',fields=[('id',models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),('message_id',models.PositiveBigIntegerField()),('text',models.CharField(blank=True,max_length=2000)),('allowed',models.JSONField(default=list)),('active',models.BooleanField(default=True)),created(),('starts',models.DateTimeField(blank=True,null=True)),('ends',models.DateTimeField(blank=True,null=True)),('channel',fk('core.channel'))],options={'constraints':[models.UniqueConstraint(fields=('channel','message_id'),name='unique_channel_message')]}),
 migrations.CreateModel(name='Reaction',fields=[idfield(),('emoji',models.CharField(max_length=64)),created(),('post',fk('core.post',related_name='reactions')),('user',fk(settings.AUTH_USER_MODEL))],options={'constraints':[models.UniqueConstraint(fields=('post','user','emoji'),name='unique_reaction')]}),
 migrations.CreateModel(name='Favorite',fields=[idfield(),('user',fk(settings.AUTH_USER_MODEL)),('pack',fk('core.pack'))],options={'constraints':[models.UniqueConstraint(fields=('user','pack'),name='unique_favorite')]}),
 migrations.CreateModel(name='Report',fields=[idfield(),('reason',models.CharField(max_length=500)),('resolved',models.BooleanField(default=False)),created(),('user',fk(settings.AUTH_USER_MODEL)),('pack',fk('core.pack'))])]
