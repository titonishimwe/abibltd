from django.db import migrations, models


TECH_DEFAULTS = {
    'tech_page_title': 'IT Support & Digital Skills',
    'tech_page_subtitle': (
        'Computer repair, software installation, security, and hands-on training for your team.'
    ),
    'tech_section_title': 'Empowering Your Digital Workflow',
    'tech_section_text': (
        'We provide reliable IT support, computer maintenance, and training to ensure your '
        'business operations run smoothly and your team stays up-to-date with essential digital skills.'
    ),
    'tech_features_text': (
        'Computer repair & Maintenance\n'
        'OS & Software Installation\n'
        'Security, Antivirus & System optimization\n'
        'IT Support & Training'
    ),
    'tech_cta_label': 'Request IT Support',
    'tech_cta_message': 'Hello ABIB Tech, I would like to request IT support.',
    'tech_card1_title': 'Computer Repair & Maintenance',
    'tech_card1_icon': 'bi-pc-display',
    'tech_card2_title': 'OS & Software Installation',
    'tech_card2_icon': 'bi-windows',
    'tech_card3_title': 'Security & Optimization',
    'tech_card3_icon': 'bi-shield-check',
    'tech_card4_title': 'IT Support & Training',
    'tech_card4_icon': 'bi-headset',
}


def backfill_tech_defaults(apps, schema_editor):
    SiteSettings = apps.get_model('main', 'SiteSettings')
    for site in SiteSettings.objects.all():
        updates = {}
        for field, value in TECH_DEFAULTS.items():
            current = getattr(site, field, None)
            if current in (None, ''):
                updates[field] = value
        if updates:
            for field, value in updates.items():
                setattr(site, field, value)
            site.save(update_fields=list(updates.keys()))


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0017_add_values_text'),
    ]

    operations = [
        migrations.AddField(
            model_name='sitesettings',
            name='tech_page_title',
            field=models.CharField(default='IT Support & Digital Skills', max_length=200),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_page_subtitle',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_section_title',
            field=models.CharField(default='Empowering Your Digital Workflow', max_length=200),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_section_text',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_features_text',
            field=models.TextField(
                blank=True,
                default='',
                help_text='One checklist item per line on the Tech page.',
            ),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_cta_label',
            field=models.CharField(default='Request IT Support', max_length=80),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_cta_message',
            field=models.TextField(
                blank=True,
                default='Hello ABIB Tech, I would like to request IT support.',
                help_text='Pre-filled WhatsApp message when visitors click the Tech CTA.',
            ),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card1_title',
            field=models.CharField(default='Computer Repair & Maintenance', max_length=120),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card1_icon',
            field=models.CharField(default='bi-pc-display', max_length=50),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card2_title',
            field=models.CharField(default='OS & Software Installation', max_length=120),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card2_icon',
            field=models.CharField(default='bi-windows', max_length=50),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card3_title',
            field=models.CharField(default='Security & Optimization', max_length=120),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card3_icon',
            field=models.CharField(default='bi-shield-check', max_length=50),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card4_title',
            field=models.CharField(default='IT Support & Training', max_length=120),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='tech_card4_icon',
            field=models.CharField(default='bi-headset', max_length=50),
        ),
        migrations.RunPython(backfill_tech_defaults, migrations.RunPython.noop),
    ]
