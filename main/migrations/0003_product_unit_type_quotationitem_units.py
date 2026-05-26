from django.db import migrations, models


def _infer_unit_type(unit_text):
    if not unit_text or not str(unit_text).strip():
        return 'piece'
    lower = str(unit_text).strip().lower()
    keywords = [
        ('cartridge', 'cartridge'), ('carton', 'carton'), ('bundle', 'bundle'),
        ('dozen', 'dozen'), ('ream', 'ream'), ('pack', 'pack'), ('box', 'box'),
        ('piece', 'piece'), ('rim', 'rim'), ('roll', 'roll'), ('book', 'book'),
        ('bottle', 'bottle'), ('pad', 'pad'), ('set', 'set'), ('bag', 'bag'),
    ]
    for keyword, code in keywords:
        if keyword in lower:
            return code
    return 'other'


_LABELS = {
    'piece': 'piece', 'box': 'Box', 'pack': 'Pack', 'ream': 'Ream', 'carton': 'Carton',
    'dozen': 'Dozen', 'set': 'Set', 'roll': 'Roll', 'rim': 'Rim', 'pad': 'Pad',
    'book': 'Book', 'bottle': 'Bottle', 'bag': 'Bag', 'cartridge': 'Cartridge',
    'bundle': 'Bundle', 'other': 'Other',
}


def forwards_unit_types(apps, schema_editor):
    StationeryProduct = apps.get_model('main', 'StationeryProduct')
    for product in StationeryProduct.objects.all():
        inferred = _infer_unit_type(product.unit)
        product.unit_type = inferred
        if not product.unit:
            product.unit = _LABELS.get(inferred, 'piece')
        product.save(update_fields=['unit_type', 'unit'])


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0002_quotation_client_tin'),
    ]

    operations = [
        migrations.AddField(
            model_name='stationeryproduct',
            name='unit_type',
            field=models.CharField(
                choices=[
                    ('piece', 'piece'), ('box', 'Box'), ('pack', 'Pack'), ('ream', 'Ream'),
                    ('carton', 'Carton'), ('dozen', 'Dozen'), ('set', 'Set'), ('roll', 'Roll'),
                    ('rim', 'Rim'), ('pad', 'Pad'), ('book', 'Book'), ('bottle', 'Bottle'),
                    ('bag', 'Bag'), ('cartridge', 'Cartridge'), ('bundle', 'Bundle'),
                    ('other', 'Other'),
                ],
                default='piece',
                help_text='How this product is sold and priced on the proforma (Unit column)',
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='stationeryproduct',
            name='unit',
            field=models.CharField(
                blank=True,
                help_text='Legacy display label; auto-filled from unit type if left empty',
                max_length=100,
            ),
        ),
        migrations.AddField(
            model_name='quotationitem',
            name='packaging_detail',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='quotationitem',
            name='unit_type',
            field=models.CharField(
                choices=[
                    ('piece', 'piece'), ('box', 'Box'), ('pack', 'Pack'), ('ream', 'Ream'),
                    ('carton', 'Carton'), ('dozen', 'Dozen'), ('set', 'Set'), ('roll', 'Roll'),
                    ('rim', 'Rim'), ('pad', 'Pad'), ('book', 'Book'), ('bottle', 'Bottle'),
                    ('bag', 'Bag'), ('cartridge', 'Cartridge'), ('bundle', 'Bundle'),
                    ('other', 'Other'),
                ],
                default='piece',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='quotationitem',
            name='unit_label',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AlterField(
            model_name='quotationitem',
            name='price',
            field=models.IntegerField(help_text='Unity price in RWF at time of quote'),
        ),
        migrations.RunPython(forwards_unit_types, migrations.RunPython.noop),
    ]
