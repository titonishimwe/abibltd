from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='quotation',
            name='client_tin',
            field=models.CharField(blank=True, default='', help_text='Client TIN for proforma invoice', max_length=50),
        ),
    ]
