from django.db import migrations, models

class Migration(migrations.Migration):
 dependencies=[('core','0001_initial')]
 operations=[
  migrations.AlterField(model_name='channel',name='handle',field=models.SlugField(max_length=64)),
  migrations.AddConstraint(model_name='channel',constraint=models.UniqueConstraint(fields=('owner','handle'),name='unique_owner_channel_handle')),
 ]
