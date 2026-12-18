from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
 dependencies=[('core','0005_globaltypeface')]
 operations=[migrations.AlterField(model_name='post',name='message_id',field=models.PositiveBigIntegerField(blank=True,null=True)),migrations.CreateModel(name='ChannelPublisherConnection',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('encrypted_token',models.BinaryField()),('updated',models.DateTimeField(auto_now=True)),('channel',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='publisher_connection',to='core.channel'))]),migrations.CreateModel(name='AutoPublication',fields=[('post',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,primary_key=True,related_name='auto_publication',serialize=False,to='core.post')),('status',models.CharField(default='pending',max_length=16)),('created',models.DateTimeField(auto_now_add=True))])]
