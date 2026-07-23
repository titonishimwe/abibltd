"""Staff CSV exports for dashboard lists."""
import csv

from django.db.models import Prefetch, Q
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from django.utils import timezone

from .models import (
    ContactMessage,
    GalleryItem,
    Quotation,
    QuotationItem,
    StationeryCategory,
    StationeryProduct,
)


def _timestamp():
    return timezone.localtime().strftime('%Y%m%d-%H%M')


def csv_response(filename_prefix, headers, rows):
    """Build a UTF-8 CSV download (Excel-friendly BOM)."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = (
        f'attachment; filename="{filename_prefix}_{_timestamp()}.csv"'
    )
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response


def _format_dt(value):
    if not value:
        return ''
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.strftime('%Y-%m-%d %H:%M')


def filtered_products(request):
    qs = StationeryProduct.objects.select_related('category').order_by('-created_at')
    query = request.GET.get('product_q', '').strip()
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(category__name__icontains=query)
        )
    return qs


def filtered_quotations(request):
    qs = (
        Quotation.objects.select_related('customer')
        .prefetch_related(
            Prefetch('items', queryset=QuotationItem.objects.order_by('id'))
        )
        .order_by('-created_at')
    )
    query = request.GET.get('quote_q', '').strip()
    status = request.GET.get('quote_status', '').strip()
    date_from = request.GET.get('quote_date_from', '').strip()
    date_to = request.GET.get('quote_date_to', '').strip()

    if query:
        qs = qs.filter(
            Q(quote_number__icontains=query)
            | Q(name__icontains=query)
            | Q(whatsapp_number__icontains=query)
            | Q(email__icontains=query)
        )
    if status in dict(Quotation.STATUS_CHOICES):
        qs = qs.filter(status=status)
    if date_from and parse_date(date_from):
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to and parse_date(date_to):
        qs = qs.filter(created_at__date__lte=date_to)
    return qs


def filtered_contacts(request):
    qs = ContactMessage.objects.order_by('-created_at')
    query = request.GET.get('contact_q', '').strip()
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
        )
    return qs


def filtered_gallery(request):
    qs = GalleryItem.objects.order_by('order', '-created_at')
    query = request.GET.get('admin_gallery_q', '').strip()
    if query:
        qs = qs.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__icontains=query)
        )
    return qs


def export_products_csv(request):
    headers = [
        'ID',
        'Name',
        'Category',
        'Packaging / Specs',
        'Description',
        'Unit Price (RWF)',
        'Cost Price (RWF)',
        'Stock Quantity',
        'Inventory Cost (RWF)',
        'Inventory Selling (RWF)',
        'Sale Unit',
        'WhatsApp Number',
        'Available',
        'Created At',
        'Updated At',
    ]
    rows = []
    for product in filtered_products(request):
        rows.append([
            product.id,
            product.name,
            product.category.name if product.category_id else '',
            product.short_description,
            product.description,
            product.price,
            product.cost_price,
            product.stock_quantity,
            product.cost_price * product.stock_quantity,
            product.price * product.stock_quantity,
            product.get_unit_label(),
            product.whatsapp_number,
            'Yes' if product.is_available else 'No',
            _format_dt(product.created_at),
            _format_dt(product.updated_at),
        ])
    return csv_response('abib_products', headers, rows)


def export_quotations_csv(request):
    headers = [
        'Quote Number',
        'Status',
        'Client Name',
        'Client TIN',
        'WhatsApp',
        'Email',
        'Item Count',
        'Total Amount (RWF)',
        'Items Summary',
        'Notes',
        'Created At',
    ]
    rows = []
    for quote in filtered_quotations(request):
        items = list(quote.items.all())
        summary = '; '.join(
            f'{item.quantity}x {item.product_name} @ {item.price} RWF'
            for item in items
        )
        rows.append([
            quote.quote_number or f'#{quote.id}',
            quote.get_status_display(),
            quote.name,
            quote.client_tin,
            quote.whatsapp_number,
            quote.email or '',
            len(items),
            quote.total_amount,
            summary,
            quote.notes or '',
            _format_dt(quote.created_at),
        ])
    return csv_response('abib_quotations', headers, rows)


def export_quotation_items_csv(request):
    """One row per quotation line item (useful for inventory / sales analysis)."""
    headers = [
        'Quote Number',
        'Quote Status',
        'Client Name',
        'WhatsApp',
        'Product',
        'Packaging',
        'Unit',
        'Unit Price (RWF)',
        'Quantity',
        'Line Total (RWF)',
        'Quote Created At',
    ]
    rows = []
    for quote in filtered_quotations(request):
        for item in quote.items.all():
            rows.append([
                quote.quote_number or f'#{quote.id}',
                quote.get_status_display(),
                quote.name,
                quote.whatsapp_number,
                item.product_name,
                item.packaging_detail,
                item.unit_label or item.unit_type,
                item.price,
                item.quantity,
                item.line_total,
                _format_dt(quote.created_at),
            ])
    return csv_response('abib_quotation_items', headers, rows)


def export_contacts_csv(request):
    headers = [
        'ID',
        'Name',
        'Email',
        'Phone',
        'Subject',
        'Status',
        'Message',
        'Received At',
    ]
    rows = [
        [
            msg.id,
            msg.name,
            msg.email,
            msg.phone,
            msg.get_subject_display(),
            msg.get_status_display(),
            msg.message,
            _format_dt(msg.created_at),
        ]
        for msg in filtered_contacts(request)
    ]
    return csv_response('abib_contact_messages', headers, rows)


def export_gallery_csv(request):
    headers = [
        'ID',
        'Title',
        'Category',
        'Badge',
        'Description',
        'Published',
        'Order',
        'Image URL',
        'Created At',
        'Updated At',
    ]
    rows = [
        [
            item.id,
            item.title,
            item.get_category_display(),
            item.badge_label,
            item.description,
            'Yes' if item.is_published else 'No',
            item.order,
            item.get_image_url(),
            _format_dt(item.created_at),
            _format_dt(item.updated_at),
        ]
        for item in filtered_gallery(request)
    ]
    return csv_response('abib_gallery', headers, rows)


def export_categories_csv(request):
    headers = ['ID', 'Name', 'Slug', 'Icon', 'Description', 'Order', 'Product Count']
    rows = [
        [
            category.id,
            category.name,
            category.slug,
            category.icon,
            category.description,
            category.order,
            category.products.count(),
        ]
        for category in StationeryCategory.objects.order_by('order', 'name')
    ]
    return csv_response('abib_categories', headers, rows)
