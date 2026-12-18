from django.db import migrations,models
class Migration(migrations.Migration):
 dependencies=[('core','0004_channelpublication')]
 operations=[migrations.CreateModel(name='GlobalTypeface',fields=[('key',models.CharField(max_length=32,primary_key=True,serialize=False)),('data',models.BinaryField()),('digest',models.CharField(max_length=64)),('updated',models.DateTimeField(auto_now=True))])]
