from django.db import migrations, models


def seed_gallery_items(apps, schema_editor):
    GalleryItem = apps.get_model('main', 'GalleryItem')
    items = [
        {
            'title': 'Rwandan Wedding Day',
            'category': 'photography',
            'badge_label': 'Photography',
            'description': 'Wedding photography portfolio',
            'image_url': '/static/images/gallery/wedding_shoot.png',
            'order': 1,
        },
        {
            'title': 'Kigali Tech Summit',
            'category': 'livestreaming',
            'badge_label': 'Livestreaming',
            'description': 'Corporate livestream production',
            'image_url': '/static/images/gallery/corporate_event.png',
            'order': 2,
        },
        {
            'title': 'Video Podcast Recording',
            'category': 'studio-tech',
            'badge_label': 'Studio',
            'description': 'Podcast studio setup',
            'image_url': '/static/images/gallery/podcast_studio.png',
            'order': 3,
        },
        {
            'title': 'Enterprise Server Rack',
            'category': 'studio-tech',
            'badge_label': 'IT Services',
            'description': 'IT infrastructure installation',
            'image_url': '/static/images/gallery/it_server_setup.png',
            'whatsapp_message': (
                'Hello ABIB Tech, I saw your server rack installation in the gallery '
                'and would like to discuss IT infrastructure setup.'
            ),
            'order': 4,
        },
        {
            'title': 'Traditional Gukwa Shoot',
            'category': 'photography',
            'badge_label': 'Photography',
            'description': 'Traditional ceremony coverage',
            'image_url': '/static/images/gallery/wedding_shoot.png',
            'order': 5,
        },
        {
            'title': 'Commercial Branding Shoot',
            'category': 'videography',
            'badge_label': 'Videography',
            'description': 'Commercial video production',
            'image_url': '/static/images/gallery/podcast_studio.png',
            'order': 6,
        },
    ]
    for data in items:
        GalleryItem.objects.get_or_create(
            title=data['title'],
            defaults={**data, 'is_published': True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0004_stationerycategory_description'),
    ]

    operations = [
        migrations.CreateModel(
            name='GalleryItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200)),
                ('category', models.CharField(
                    choices=[
                        ('photography', 'Photography'),
                        ('videography', 'Videography'),
                        ('livestreaming', 'Livestreaming'),
                        ('studio-tech', 'Studio & Tech'),
                    ],
                    default='photography',
                    max_length=30,
                )),
                ('badge_label', models.CharField(blank=True, help_text='Optional badge override (e.g. IT Services, Studio)', max_length=50)),
                ('description', models.CharField(blank=True, max_length=255)),
                ('image', models.ImageField(blank=True, null=True, upload_to='gallery/')),
                ('image_url', models.URLField(blank=True, max_length=500, null=True)),
                ('whatsapp_message', models.TextField(blank=True, help_text='Custom WhatsApp inquiry text. Leave blank for auto-generated message.')),
                ('is_published', models.BooleanField(default=True)),
                ('order', models.IntegerField(default=0, help_text='Lower numbers appear first')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Gallery item',
                'verbose_name_plural': 'Gallery items',
                'ordering': ['order', '-created_at'],
            },
        ),
        migrations.RunPython(seed_gallery_items, migrations.RunPython.noop),
    ]
