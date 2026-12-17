from django.db import migrations,models
from django.conf import settings
import django.db.models.deletion
class Migration(migrations.Migration):
 dependencies=[('core','0002_channel_workspace')]
 operations=[migrations.CreateModel(name='WelcomeDelivery',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('status',models.CharField(default='pending',max_length=16)),('attempted',models.DateTimeField(auto_now_add=True)),('sent_at',models.DateTimeField(blank=True,null=True)),('user',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))])]
