from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0005_galleryitem'),
    ]

    operations = [
        migrations.CreateModel(
            name='MediaPricingGroup',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tab', models.CharField(
                    choices=[
                        ('wedding', 'Wedding & Livestreaming'),
                        ('events', 'Events & Studio'),
                        ('video', 'Video Production'),
                    ],
                    default='wedding',
                    max_length=20,
                )),
                ('title', models.CharField(max_length=200)),
                ('header_icon', models.CharField(default='bi-tag-fill', help_text='Bootstrap icon class, e.g. bi-camera-fill', max_length=50)),
                ('display_style', models.CharField(
                    choices=[('table', 'Table (price rows)'), ('cards', 'Cards (bullet options)')],
                    default='table',
                    max_length=10,
                )),
                ('table_details_header', models.CharField(default='Includes', help_text='Middle column header for table layout', max_length=80)),
                ('footer_note', models.TextField(blank=True)),
                ('order', models.IntegerField(default=0)),
                ('is_published', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Pricing section',
                'verbose_name_plural': 'Pricing sections',
                'ordering': ['tab', 'order', 'title'],
            },
        ),
        migrations.CreateModel(
            name='MediaPricingItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tier_label', models.CharField(blank=True, help_text='Badge label (Ultimate, Corporate, etc.)', max_length=50)),
                ('badge_style', models.CharField(
                    choices=[
                        ('danger', 'Red'),
                        ('primary', 'Blue'),
                        ('info', 'Cyan'),
                        ('warning', 'Yellow'),
                        ('secondary', 'Gray'),
                        ('dark', 'Dark'),
                        ('success', 'Green'),
                    ],
                    default='primary',
                    max_length=20,
                )),
                ('title', models.CharField(blank=True, help_text='Card title (cards layout)', max_length=200)),
                ('details', models.TextField(blank=True, help_text='Table row details OR card subtitle under the title')),
                ('price_amount', models.PositiveIntegerField(blank=True, help_text='Price in RWF (table rows)', null=True)),
                ('price_display', models.CharField(blank=True, help_text='Optional override, e.g. "From 600,000" or "30,000 Rwf / Hour"', max_length=80)),
                ('options_heading', models.CharField(default='Options', max_length=50)),
                ('options_text', models.TextField(blank=True, help_text='Card bullets: one per line as Title|Price|Description')),
                ('book_button_text', models.CharField(default='Book', max_length=40)),
                ('whatsapp_message', models.TextField(blank=True)),
                ('order', models.IntegerField(default=0)),
                ('is_published', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('group', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='main.mediapricinggroup')),
            ],
            options={
                'verbose_name': 'Pricing package',
                'verbose_name_plural': 'Pricing packages',
                'ordering': ['order', 'price_amount'],
            },
        ),
        migrations.RunPython(
            lambda apps, schema_editor: __import__('main.seed_mediapricing', fromlist=['seed_pricing']).seed_pricing(apps, schema_editor),
            migrations.RunPython.noop,
        ),
    ]
