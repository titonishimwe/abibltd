from django.db import migrations, models


def seed_divisions(apps, schema_editor):
    CompanyDivision = apps.get_model('main', 'CompanyDivision')
    items = [
        {
            'title': 'ABIB Supplies',
            'subtitle': 'Stationery, Office & School Materials',
            'badge_label': 'Division',
            'link_type': 'stationery',
            'image_url': 'https://images.unsplash.com/photo-1544816155-12df9643f363?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'order': 1,
        },
        {
            'title': 'ABIB Media',
            'subtitle': 'Photography, Videography & Branding',
            'badge_label': 'Division',
            'link_type': 'media',
            'image_url': 'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'order': 2,
        },
        {
            'title': 'ABIB Tech',
            'subtitle': 'IT Support, Maintenance & Networking',
            'badge_label': 'Division',
            'link_type': 'tech',
            'image_url': 'https://images.unsplash.com/photo-1531482615713-2afd69097998?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'order': 3,
        },
    ]
    for data in items:
        CompanyDivision.objects.get_or_create(
            title=data['title'],
            defaults={**data, 'is_published': True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0007_contactmessage'),
    ]

    operations = [
        migrations.CreateModel(
            name='CompanyDivision',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120)),
                ('subtitle', models.CharField(help_text='Short line under the division name', max_length=255)),
                ('badge_label', models.CharField(blank=True, default='Division', max_length=50)),
                ('link_type', models.CharField(
                    choices=[
                        ('stationery', 'Stationery / ABIB Supplies'),
                        ('media', 'Media Services'),
                        ('tech', 'IT Services / ABIB Tech'),
                        ('gallery', 'Gallery'),
                        ('contact', 'Contact'),
                        ('about', 'About'),
                        ('custom', 'Custom URL'),
                    ],
                    default='stationery',
                    max_length=30,
                )),
                ('custom_url', models.CharField(blank=True, help_text='Used when link type is Custom URL (e.g. /stationery/ or https://...)', max_length=500)),
                ('image', models.ImageField(blank=True, null=True, upload_to='divisions/')),
                ('image_url', models.URLField(blank=True, max_length=500, null=True)),
                ('order', models.IntegerField(default=0)),
                ('is_published', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Company division',
                'verbose_name_plural': 'Company divisions',
                'ordering': ['order', 'title'],
            },
        ),
        migrations.RunPython(seed_divisions, migrations.RunPython.noop),
    ]
