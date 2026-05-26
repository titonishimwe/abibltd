"""Stationery packaging / unit types for proforma and catalog pricing."""

UNIT_TYPE_CHOICES = [
    ('piece', 'piece'),
    ('box', 'Box'),
    ('pack', 'Pack'),
    ('ream', 'Ream'),
    ('carton', 'Carton'),
    ('dozen', 'Dozen'),
    ('set', 'Set'),
    ('roll', 'Roll'),
    ('rim', 'Rim'),
    ('pad', 'Pad'),
    ('book', 'Book'),
    ('bottle', 'Bottle'),
    ('bag', 'Bag'),
    ('cartridge', 'Cartridge'),
    ('bundle', 'Bundle'),
    ('other', 'Other'),
]

UNIT_TYPE_LABELS = dict(UNIT_TYPE_CHOICES)

# Keywords matched in legacy free-text unit fields (longest first).
_UNIT_KEYWORDS = [
    ('cartridge', 'cartridge'),
    ('carton', 'carton'),
    ('bundle', 'bundle'),
    ('dozen', 'dozen'),
    ('ream', 'ream'),
    ('pack', 'pack'),
    ('box', 'box'),
    ('piece', 'piece'),
    ('rim', 'rim'),
    ('roll', 'roll'),
    ('book', 'book'),
    ('bottle', 'bottle'),
    ('pad', 'pad'),
    ('set', 'set'),
    ('bag', 'bag'),
]


def infer_unit_type(unit_text):
    """Map legacy or mixed unit strings to a standard unit type code."""
    if not unit_text or not str(unit_text).strip():
        return 'piece'
    lower = str(unit_text).strip().lower()
    if lower in UNIT_TYPE_LABELS:
        return lower
    for keyword, code in _UNIT_KEYWORDS:
        if keyword in lower:
            return code
    return 'other'


def unit_label_for_type(unit_type, fallback_text=''):
    """Human-readable label for the proforma Unit column."""
    if unit_type and unit_type in UNIT_TYPE_LABELS:
        return UNIT_TYPE_LABELS[unit_type]
    if fallback_text:
        return str(fallback_text).strip()
    return 'piece'


def line_item_from_product(product, quantity, price=None):
    """Build a normalized proforma line item from a product."""
    unit_type = getattr(product, 'unit_type', None) or infer_unit_type(product.unit)
    unit_price = price if price is not None else product.price
    qty = int(quantity)
    return {
        'designation': product.name,
        'packaging_detail': (product.short_description or '').strip(),
        'unit': unit_label_for_type(unit_type, product.unit),
        'unit_type': unit_type,
        'quantity': qty,
        'unit_price': unit_price,
        'total': unit_price * qty,
    }


def line_item_from_cart_entry(item_data):
    """Build a proforma line item from session cart data."""
    unit_type = item_data.get('unit_type') or infer_unit_type(item_data.get('unit', ''))
    qty = int(item_data['quantity'])
    unit_price = int(item_data['price'])
    return {
        'designation': item_data['name'],
        'packaging_detail': (item_data.get('packaging_detail') or '').strip(),
        'unit': item_data.get('unit_label') or unit_label_for_type(unit_type, item_data.get('unit', '')),
        'unit_type': unit_type,
        'quantity': qty,
        'unit_price': unit_price,
        'total': unit_price * qty,
    }


def line_item_from_quotation_item(q_item):
    """Build a proforma line item from a saved quotation line."""
    unit_type = q_item.unit_type or 'piece'
    if q_item.product and not q_item.unit_type:
        unit_type = getattr(q_item.product, 'unit_type', None) or infer_unit_type(q_item.product.unit)
    packaging = (q_item.packaging_detail or '').strip()
    if not packaging and q_item.product:
        packaging = (q_item.product.short_description or '').strip()
    unit_label = q_item.unit_label or unit_label_for_type(
        unit_type,
        q_item.product.unit if q_item.product else '',
    )
    return {
        'designation': q_item.product_name,
        'packaging_detail': packaging,
        'unit': unit_label,
        'unit_type': unit_type,
        'quantity': q_item.quantity,
        'unit_price': q_item.price,
        'total': q_item.price * q_item.quantity,
    }


def assign_line_numbers(line_items):
    """Add 1-based line numbers for the proforma NO column."""
    for index, item in enumerate(line_items, start=1):
        item['line_no'] = index
    return line_items
