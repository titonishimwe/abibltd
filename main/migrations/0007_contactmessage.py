from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0006_mediapricing'),
    ]

    operations = [
        migrations.CreateModel(
            name='ContactMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('email', models.EmailField(blank=True, default='', max_length=254)),
                ('phone', models.CharField(blank=True, default='', max_length=30)),
                ('subject', models.CharField(
                    choices=[
                        ('stationery', 'Stationery Inquiry'),
                        ('media', 'Media Booking'),
                        ('it_training', 'IT Training'),
                        ('bulk_quote', 'Bulk Order Quote'),
                        ('other', 'Other'),
                    ],
                    default='other',
                    max_length=30,
                )),
                ('message', models.TextField()),
                ('status', models.CharField(
                    choices=[
                        ('new', 'New'),
                        ('read', 'Read'),
                        ('responded', 'Responded'),
                    ],
                    default='new',
                    max_length=20,
                )),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Contact message',
                'verbose_name_plural': 'Contact messages',
                'ordering': ['-created_at'],
            },
        ),
    ]
