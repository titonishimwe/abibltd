from datetime import date

from .stationery_units import (
    assign_line_numbers,
    line_item_from_cart_entry,
    line_item_from_quotation_item,
)

COMPANY = {
    'legal_name': 'ABIB Ltd',
    'phone': '(+250) 783558316',
    'tin': '119668447',
    'email': 'Abibltd10@gmail.com',
    'address': 'Near 172 KK 31 Ave Kigali',
    'whatsapp': '250783558316',
    'payments': [
        'Bank of Kigali Account No: 100099262782',
        'Equity Bank Account No: 4002101314271',
        'MOMO PAY Account No: 082138',
    ],
    'prepared_by': 'NISHIMWE Tito',
    'prepared_title': 'Operations Manager',
}


def format_invoice_number(quotation_id):
    return f'{quotation_id:04d}'


def cart_to_line_items(cart):
    items = [line_item_from_cart_entry(item_data) for item_data in cart.values()]
    total = sum(item['total'] for item in items)
    return assign_line_numbers(items), total


def quotation_to_line_items(quotation):
    items = [
        line_item_from_quotation_item(q_item)
        for q_item in quotation.items.select_related('product').all()
    ]
    return assign_line_numbers(items), quotation.total_amount


def build_proforma_context(
    *,
    line_items,
    total_amount,
    issue_date=None,
    invoice_number='DRAFT',
    is_draft=True,
    client_name='—',
    client_tin='—',
    quotation_id=None,
    whatsapp_url=None,
):
    return {
        'company': COMPANY,
        'line_items': line_items,
        'total_amount': total_amount,
        'issue_date': issue_date or date.today(),
        'invoice_number': invoice_number,
        'is_draft': is_draft,
        'client_name': client_name or '—',
        'client_tin': client_tin or '—',
        'quotation_id': quotation_id,
        'whatsapp_url': whatsapp_url,
    }
