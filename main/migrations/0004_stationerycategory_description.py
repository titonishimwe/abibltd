from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0003_product_unit_type_quotationitem_units'),
    ]

    operations = [
        migrations.AddField(
            model_name='stationerycategory',
            name='description',
            field=models.CharField(
                blank=True,
                help_text='Short line shown in the catalog sidebar under the category name',
                max_length=200,
            ),
        ),
    ]
