from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
import uuid
class Migration(migrations.Migration):
 dependencies=[('core','0003_welcomedelivery')]
 operations=[migrations.CreateModel(name='ChannelPublication',fields=[('id',models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),('text',models.TextField(blank=True)),('has_image',models.BooleanField(default=False)),('scheduled_at',models.DateTimeField(blank=True,null=True)),('status',models.CharField(default='pending',max_length=16)),('created',models.DateTimeField(auto_now_add=True)),('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))])]
