from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.db.models import Sum, F, ExpressionWrapper, IntegerField, Q
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.core.validators import validate_email
import json
from .models import (
    StationeryCategory,
    StationeryProduct,
    Customer,
    Quotation,
    QuotationItem,
    GalleryItem,
    MediaPricingGroup,
    MediaPricingItem,
    ContactMessage,
    CompanyDivision,
    WhatsAppEndpoint,
    SiteSettings,
)
from .forms import (
    StationeryCategoryForm,
    StationeryProductForm,
    GalleryItemForm,
    MediaPricingGroupForm,
    MediaPricingItemForm,
    ContactMessageForm,
    CompanyDivisionForm,
    SiteSettingsForm,
)
from .division_links import DIVISION_LINK_CHOICES, SITE_LINK_CHOICES
from .contact_messages import build_company_whatsapp_url, build_reply_whatsapp_url, normalize_phone
from .whatsapp import ROUTE_LABELS, build_whatsapp_url, resolve_whatsapp_number
from .gallery_categories import GALLERY_FILTER_BUTTONS, GALLERY_CATEGORY_CHOICES
from .pricing_config import PRICING_TAB_CHOICES, PRICING_TABS, DISPLAY_STYLE_CHOICES, BADGE_STYLE_CHOICES
from .pricing import build_pricing_tabs
from .proforma import (
    build_proforma_context,
    build_cart_whatsapp_message,
    build_cart_whatsapp_url,
    cart_to_line_items,
    quotation_to_line_items,
)
from .catalog import (
    build_category_sections,
    build_query_string,
    get_categories_with_counts,
    get_filtered_products,
    has_active_filters,
)
from .stationery_units import UNIT_TYPE_CHOICES


def _staff_required(user):
    return user.is_staff or user.is_superuser


def _paginate(request, queryset, page_parameter, per_page):
    """Return a forgiving page object using an independent query parameter."""
    return Paginator(queryset, per_page).get_page(request.GET.get(page_parameter))


def _form_errors_json(form):
    return {field: [str(err) for err in errors] for field, errors in form.errors.items()}


def _gallery_item_to_dict(item):
    return {
        'id': item.id,
        'title': item.title,
        'category': item.category,
        'category_label': item.get_category_display(),
        'badge_label': item.get_badge_label(),
        'badge_class': item.get_badge_class(),
        'description': item.description,
        'image_url': item.image_url or '',
        'display_image_url': item.get_image_url(),
        'whatsapp_message': item.whatsapp_message,
        'whatsapp_url': item.get_whatsapp_url(),
        'is_published': item.is_published,
        'order': item.order,
        'created_at': item.created_at.strftime('%b %d, %Y'),
    }


def _product_to_dict(product, request=None):
    return {
        'id': product.id,
        'name': product.name,
        'short_description': product.short_description,
        'description': product.description,
        'price': product.price,
        'cost_price': product.cost_price,
        'stock_quantity': product.stock_quantity,
        'whatsapp_number': product.whatsapp_number or '',
        'order_whatsapp_number': product.get_order_whatsapp_number(),
        'order_whatsapp_url': product.get_order_whatsapp_url(request=request),
        'unit': product.get_unit_label(),
        'unit_type': product.unit_type,
        'category_id': product.category_id,
        'category_name': product.category.name,
        'image_url': product.image_url or '',
        'display_image_url': product.get_image_url(),
        'is_available': product.is_available,
        'created_at': product.created_at.strftime('%b %d, %Y'),
    }

def home(request):
    divisions = CompanyDivision.objects.filter(is_published=True)
    return render(request, 'index.html', {
        'divisions': divisions,
    })

def about(request):
    return render(request, 'about.html')

def stationery(request):
    products_qs, filter_state = get_filtered_products(request)
    categories = get_categories_with_counts(request, filter_state)
    total_results = products_qs.count()
    products_page = _paginate(request, products_qs, 'catalog_page', 24)
    category_sections, _ = build_category_sections(
        categories, products_page.object_list, filter_state
    )

    cart = request.session.get('cart', {})
    cart_count = sum(item.get('quantity', 0) for item in cart.values())
    cart_total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart.values())

    total_catalog = StationeryProduct.objects.filter(is_available=True).count()
    active_category = filter_state.get('category') or 'all'
    single_category_view = (
        active_category not in ('', 'all')
        and len(category_sections) == 1
    )

    quotation_pdf_url, quotation_whatsapp_url = _quotation_api_urls()
    context = {
        'categories': categories,
        'category_sections': category_sections,
        'products_page': products_page,
        'total_results': total_results,
        'total_catalog': total_catalog,
        'filter_state': filter_state,
        'filters_active': has_active_filters(filter_state),
        'active_category': active_category,
        'single_category_view': single_category_view,
        'unit_type_choices': UNIT_TYPE_CHOICES,
        'preserve_qs': build_query_string(request),
        'cart': cart,
        'cart_count': cart_count,
        'cart_total': cart_total,
        'quotation_pdf_url': quotation_pdf_url,
        'quotation_whatsapp_url': quotation_whatsapp_url,
    }
    return render(request, 'stationery.html', context)

def media(request):
    return render(request, 'media.html', {
        'pricing_tabs': build_pricing_tabs(),
    })

def gallery(request):
    active_filter = request.GET.get('gallery_category', 'all')
    valid_filters = {item['slug'] for item in GALLERY_FILTER_BUTTONS}
    if active_filter not in valid_filters:
        active_filter = 'all'

    items = GalleryItem.objects.filter(is_published=True).order_by('order', '-created_at')
    if active_filter != 'all':
        items = items.filter(category=active_filter)

    gallery_page = _paginate(request, items, 'gallery_page', 24)
    context = {
        'gallery_items': gallery_page,
        'gallery_page': gallery_page,
        'gallery_filters': GALLERY_FILTER_BUTTONS,
        'gallery_active_filter': active_filter,
    }
    return render(request, 'gallery.html', context)

def tech(request):
    return render(request, 'tech.html')

def contact(request):
    site = SiteSettings.load()
    return render(request, 'contact.html', {
        'contact_form': ContactMessageForm(),
        'company_whatsapp': site.contact_whatsapp,
        'company_whatsapp_display': site.contact_phone_display,
    })


@require_POST
def contact_submit(request):
    form = ContactMessageForm(request.POST)
    if form.is_valid():
        inquiry = form.save()
        return JsonResponse({
            'success': True,
            'message': (
                'Thank you! Your message was received. '
                'Opening WhatsApp so our team gets your inquiry instantly.'
            ),
            'inquiry_id': inquiry.id,
            'whatsapp_url': build_company_whatsapp_url(inquiry),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


def _division_to_dict(division):
    return {
        'id': division.id,
        'title': division.title,
        'subtitle': division.subtitle,
        'badge_label': division.badge_label or 'Division',
        'link_type': division.link_type,
        'link_type_label': division.get_link_type_display(),
        'custom_url': division.custom_url or '',
        'link_href': division.get_link_href(),
        'image_url': division.image_url or '',
        'display_image_url': division.get_image_url(),
        'order': division.order,
        'is_published': division.is_published,
    }


def _contact_message_to_dict(msg):
    return {
        'id': msg.id,
        'name': msg.name,
        'email': msg.email,
        'phone': msg.phone,
        'subject': msg.subject,
        'subject_label': msg.get_subject_display(),
        'message': msg.message,
        'status': msg.status,
        'created_at': msg.created_at.strftime('%b %d, %Y %H:%M'),
        'company_whatsapp_url': build_company_whatsapp_url(msg),
        'reply_whatsapp_url': build_reply_whatsapp_url(msg),
    }

def stationery_detail_api(request, product_id):
    product = get_object_or_404(StationeryProduct, id=product_id, is_available=True)
    data = {
        'id': product.id,
        'name': product.name,
        'short_description': product.short_description,
        'description': product.description,
        'price': product.price,
        'unit': product.get_unit_label(),
        'unit_type': product.unit_type,
        'image_url': product.get_image_url(),
        'whatsapp_number': product.get_order_whatsapp_number(),
        'order_whatsapp_url': product.get_order_whatsapp_url(request=request),
    }
    return JsonResponse(data)

@require_POST
def cart_add_ajax(request):
    try:
        data = json.loads(request.body)
        product_id = str(data.get('product_id'))
        quantity = int(data.get('quantity', 1))
        
        product = get_object_or_404(StationeryProduct, id=product_id, is_available=True)
        cart = request.session.get('cart', {})
        
        item_meta = {
            'unit_type': product.unit_type,
            'unit_label': product.get_unit_label(),
            'packaging_detail': product.short_description,
            'unit': product.get_unit_label(),
        }
        if product_id in cart:
            cart[product_id]['quantity'] += quantity
            cart[product_id].update(item_meta)
        else:
            cart[product_id] = {
                'name': product.name,
                'price': product.price,
                'quantity': quantity,
                'image_url': product.get_image_url(),
                **item_meta,
            }
            
        request.session['cart'] = cart
        request.session.modified = True
        
        cart_count = sum(item.get('quantity', 0) for item in cart.values())
        cart_total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart.values())
        
        return JsonResponse({
            'success': True,
            'message': f"Added {product.name} to cart.",
            'cart_count': cart_count,
            'cart_total': cart_total,
            'cart': cart
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
def cart_update_ajax(request):
    try:
        data = json.loads(request.body)
        product_id = str(data.get('product_id'))
        action = data.get('action') # 'increase', 'decrease', 'remove'
        
        cart = request.session.get('cart', {})
        
        if product_id in cart:
            if action == 'increase':
                cart[product_id]['quantity'] += 1
            elif action == 'decrease':
                cart[product_id]['quantity'] -= 1
                if cart[product_id]['quantity'] <= 0:
                    del cart[product_id]
            elif action == 'remove':
                del cart[product_id]
                
            request.session['cart'] = cart
            request.session.modified = True
            
        cart_count = sum(item.get('quantity', 0) for item in cart.values())
        cart_total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart.values())
        
        return JsonResponse({
            'success': True,
            'cart_count': cart_count,
            'cart_total': cart_total,
            'cart': cart
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
def cart_clear_ajax(request):
    request.session['cart'] = {}
    request.session.modified = True
    return JsonResponse({
        'success': True,
        'cart_count': 0,
        'cart_total': 0,
        'cart': {}
    })

def _build_whatsapp_url(name, whatsapp_number, email, notes, items_list, total_amount, invoice_no):
    message_lines = [
        'Hello ABIB Ltd,',
        '',
        f'Please find attached our quotation (Quote No. {invoice_no}, total {total_amount:,} RWF).',
        '',
        f'Client: {name}',
        f'WhatsApp: {whatsapp_number}',
    ]
    if email:
        message_lines.append(f'Email: {email}')
    if notes:
        message_lines.append(f'Notes: {notes}')
    message_lines.extend(['', 'Thank you.'])
    full_message = '\n'.join(message_lines)
    return build_whatsapp_url(full_message, route='supplies')


def _quotation_api_urls():
    """PDF + WhatsApp API paths for cart sharing."""
    return reverse('quotation_pdf'), reverse('quotation_cart_whatsapp')


def _cart_quotation_data(request):
    cart = request.session.get('cart', {})
    if not cart:
        return None, None, None
    line_items, total_amount = cart_to_line_items(cart)
    context = build_proforma_context(
        line_items=line_items,
        total_amount=total_amount,
        is_draft=True,
        invoice_number='DRAFT',
        client_name=request.GET.get('name', ''),
        client_tin=request.GET.get('tin', ''),
    )
    return cart, line_items, context


def quotation_preview(request):
    cart, line_items, context = _cart_quotation_data(request)
    if not cart:
        messages.info(request, 'Add products to your cart to view a quotation.')
        return redirect('stationery')
    context['cart_whatsapp_url'] = build_cart_whatsapp_url(line_items, context['total_amount'])
    pdf_url, wa_url = _quotation_api_urls()
    context['quotation_pdf_url'] = pdf_url
    context['quotation_whatsapp_url'] = wa_url
    return render(request, 'proforma_invoice.html', context)


def _render_cart_proforma_pdf(context):
    """Build PDF bytes; prefers xhtml2pdf, falls back to ReportLab."""
    response = HttpResponse(content_type='application/pdf')
    filename = context.get('pdf_filename', 'ABIB-Quotation-DRAFT.pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    try:
        from xhtml2pdf import pisa
        html = render_to_string('proforma_pdf.html', context)
        pdf = pisa.CreatePDF(html, dest=response)
        if not pdf.err:
            return response
    except ImportError:
        pass
    except Exception:
        pass

    try:
        from .proforma_pdf_gen import render_proforma_pdf_bytes
        response.content = render_proforma_pdf_bytes(context)
        return response
    except ImportError:
        return HttpResponse(
            'PDF requires: pip install reportlab xhtml2pdf',
            status=503,
            content_type='text/plain',
        )
    except Exception as exc:
        return HttpResponse(
            f'Could not generate PDF: {exc}',
            status=500,
            content_type='text/plain',
        )


def quotation_pdf(request):
    cart, line_items, context = _cart_quotation_data(request)
    if not cart:
        return HttpResponse('Your cart is empty.', status=400)
    return _render_cart_proforma_pdf(context)


def quotation_cart_whatsapp(request):
    cart, line_items, context = _cart_quotation_data(request)
    if not cart:
        return JsonResponse({'success': False, 'error': 'Your cart is empty.'}, status=400)
    total = context['total_amount']
    return JsonResponse({
        'success': True,
        'message': build_cart_whatsapp_message(line_items, total),
        'whatsapp_url': build_cart_whatsapp_url(line_items, total),
        'pdf_url': request.build_absolute_uri(reverse('quotation_pdf')),
        'total_amount': total,
        'item_count': len(line_items),
    })


def quotation_invoice(request, quote_id):
    quotation = get_object_or_404(Quotation, pk=quote_id)
    line_items, total_amount = quotation_to_line_items(quotation)
    whatsapp_url = _build_whatsapp_url(
        quotation.name,
        quotation.whatsapp_number,
        quotation.email or '',
        quotation.notes or '',
        [
            f"- {item['designation']} | {item['quantity']} {item['unit']} "
            f"@ {item['unit_price']:,} = {item['total']:,} RWF"
            for item in line_items
        ],
        total_amount,
        quotation.quote_number,
    )
    context = build_proforma_context(
        line_items=line_items,
        total_amount=total_amount,
        issue_date=quotation.created_at.date(),
        invoice_number=quotation.quote_number,
        is_draft=False,
        client_name=quotation.name,
        client_tin=quotation.client_tin or '—',
        quotation_id=quotation.id,
        whatsapp_url=whatsapp_url,
    )
    return render(request, 'proforma_invoice.html', context)


@require_POST
def request_quotation_ajax(request):
    try:
        data = json.loads(request.body)
        name = (data.get('name') or '').strip()
        client_tin = data.get('client_tin', '')
        whatsapp_number = normalize_phone(data.get('whatsapp_number'))
        email = (data.get('email') or '').strip()
        notes = data.get('notes', '')
        
        cart = request.session.get('cart', {})
        if not cart:
            return JsonResponse({'success': False, 'error': 'Your cart is empty.'}, status=400)
            
        if not name or not whatsapp_number:
            return JsonResponse({'success': False, 'error': 'Name and WhatsApp number are required.'}, status=400)
            
        with transaction.atomic():
            customer, _ = Customer.objects.update_or_create(
                whatsapp_number=whatsapp_number,
                defaults={
                    'name': name,
                    'tin': client_tin,
                    'email': email,
                },
            )
            # Create Quotation record
            quotation = Quotation.objects.create(
                customer=customer,
                name=name,
                client_tin=client_tin,
                whatsapp_number=whatsapp_number,
                email=email or None,
                notes=notes,
            )
            
            total_amount = 0
            items_list = []
            
            for product_id, item_data in cart.items():
                try:
                    product = StationeryProduct.objects.get(id=product_id)
                except StationeryProduct.DoesNotExist:
                    product = None
                    
                unit_type = item_data.get('unit_type') or (product.unit_type if product else 'piece')
                unit_label = item_data.get('unit_label') or item_data.get('unit', 'piece')
                packaging = item_data.get('packaging_detail', '')

                QuotationItem.objects.create(
                    quotation=quotation,
                    product=product,
                    product_name=item_data['name'],
                    packaging_detail=packaging,
                    unit_type=unit_type,
                    unit_label=unit_label,
                    price=item_data['price'],
                    quantity=item_data['quantity'],
                )

                item_total = item_data['price'] * item_data['quantity']
                total_amount += item_total

                spec = f" ({packaging})" if packaging else ''
                items_list.append(
                    f"- {item_data['name']}{spec} | {item_data['quantity']} {unit_label} "
                    f"@ {item_data['price']:,} = {item_total:,} RWF"
                )
                
        invoice_no = quotation.quote_number
        whatsapp_url = _build_whatsapp_url(
            name, whatsapp_number, email, notes, items_list, total_amount, invoice_no
        )

        request.session['cart'] = {}
        request.session.modified = True

        quotation_url = request.build_absolute_uri(
            reverse('quotation_invoice', kwargs={'quote_id': quotation.id})
        )

        return JsonResponse({
            'success': True,
            'message': 'Quotation generated successfully!',
            'quotation_id': quotation.id,
            'invoice_number': invoice_no,
            'quotation_url': quotation_url,
            'whatsapp_url': whatsapp_url,
            'cart_count': 0,
            'cart_total': 0,
            'cart': {},
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@user_passes_test(_staff_required)
def admin_dashboard(request):
    # KPIs calculations
    total_quotes = Quotation.objects.count()
    pending_quotes = Quotation.objects.filter(status='pending').count()
    
    active_products = StationeryProduct.objects.filter(is_available=True).count()
    total_products = StationeryProduct.objects.count()

    inventory_stats = StationeryProduct.objects.aggregate(
        total_cost=Sum(
            ExpressionWrapper(F('cost_price') * F('stock_quantity'), output_field=IntegerField())
        ),
        total_selling=Sum(
            ExpressionWrapper(F('price') * F('stock_quantity'), output_field=IntegerField())
        ),
    )
    total_cost = inventory_stats['total_cost'] or 0
    total_selling = inventory_stats['total_selling'] or 0
    total_profit = total_selling - total_cost
    
    total_managers = User.objects.filter(is_staff=True).count() + User.objects.filter(is_superuser=True).count()

    staff_accounts = User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).order_by('username')

    new_contact_messages = ContactMessage.objects.filter(status='new').count()
    total_contact_messages = ContactMessage.objects.count()
    
    # Data tables
    contact_query = request.GET.get('contact_q', '').strip()
    contact_messages_qs = ContactMessage.objects.all().order_by('-created_at')
    if contact_query:
        contact_messages_qs = contact_messages_qs.filter(
            Q(name__icontains=contact_query)
            | Q(email__icontains=contact_query)
            | Q(phone__icontains=contact_query)
        )
    contact_messages = _paginate(request, contact_messages_qs, 'contact_page', 15)

    quote_query = request.GET.get('quote_q', '').strip()
    quote_status = request.GET.get('quote_status', '').strip()
    quote_date_from = request.GET.get('quote_date_from', '').strip()
    quote_date_to = request.GET.get('quote_date_to', '').strip()
    quotations_qs = Quotation.objects.select_related('customer').prefetch_related('items').order_by('-created_at')
    if quote_query:
        quotations_qs = quotations_qs.filter(
            Q(quote_number__icontains=quote_query)
            | Q(name__icontains=quote_query)
            | Q(whatsapp_number__icontains=quote_query)
            | Q(email__icontains=quote_query)
        )
    if quote_status in dict(Quotation.STATUS_CHOICES):
        quotations_qs = quotations_qs.filter(status=quote_status)
    else:
        quote_status = ''
    if quote_date_from and parse_date(quote_date_from):
        quotations_qs = quotations_qs.filter(created_at__date__gte=quote_date_from)
    else:
        quote_date_from = ''
    if quote_date_to and parse_date(quote_date_to):
        quotations_qs = quotations_qs.filter(created_at__date__lte=quote_date_to)
    else:
        quote_date_to = ''
    quotations = _paginate(request, quotations_qs, 'quote_page', 15)

    product_query = request.GET.get('product_q', '').strip()
    products_qs = StationeryProduct.objects.select_related('category').all().order_by('-created_at')
    if product_query:
        products_qs = products_qs.filter(
            Q(name__icontains=product_query)
            | Q(short_description__icontains=product_query)
            | Q(category__name__icontains=product_query)
        )
    products = _paginate(request, products_qs, 'product_page', 20)
    categories = StationeryCategory.objects.all().order_by('order', 'name')
    gallery_query = request.GET.get('admin_gallery_q', '').strip()
    gallery_items_qs = GalleryItem.objects.all().order_by('order', '-created_at')
    if gallery_query:
        gallery_items_qs = gallery_items_qs.filter(
            Q(title__icontains=gallery_query)
            | Q(description__icontains=gallery_query)
            | Q(category__icontains=gallery_query)
        )
    published_gallery = gallery_items_qs.filter(is_published=True).count()
    gallery_items = _paginate(request, gallery_items_qs, 'admin_gallery_page', 20)
    pricing_group_query = request.GET.get('pricing_group_q', '').strip()
    pricing_groups_qs = MediaPricingGroup.objects.all().order_by('tab', 'order', 'title')
    if pricing_group_query:
        pricing_groups_qs = pricing_groups_qs.filter(
            Q(title__icontains=pricing_group_query)
            | Q(tab__icontains=pricing_group_query)
        )
    pricing_groups = _paginate(request, pricing_groups_qs, 'pricing_group_page', 15)

    pricing_item_query = request.GET.get('pricing_item_q', '').strip()
    pricing_items_qs = MediaPricingItem.objects.select_related('group').order_by(
        'group__tab', 'group__order', 'order'
    )
    if pricing_item_query:
        pricing_items_qs = pricing_items_qs.filter(
            Q(title__icontains=pricing_item_query)
            | Q(tier_label__icontains=pricing_item_query)
            | Q(details__icontains=pricing_item_query)
            | Q(group__title__icontains=pricing_item_query)
        )
    pricing_items = _paginate(request, pricing_items_qs, 'pricing_item_page', 20)
    company_divisions = CompanyDivision.objects.all().order_by('order', 'title')
    published_divisions = company_divisions.filter(is_published=True).count()
    whatsapp_endpoints = WhatsAppEndpoint.objects.all().order_by('route')
    
    context = {
        'total_quotes': total_quotes,
        'pending_quotes': pending_quotes,
        'quotation_status_choices': Quotation.STATUS_CHOICES,
        'total_cost': total_cost,
        'total_selling': total_selling,
        'total_profit': total_profit,
        'active_products': active_products,
        'total_products': total_products,
        'total_managers': total_managers,
        'current_is_superuser': request.user.is_superuser,
        'staff_accounts': [
            {
                'id': account.id,
                'username': account.username,
                'is_superuser': account.is_superuser,
                'is_self': account.id == request.user.id,
            }
            for account in staff_accounts
        ],
        'contact_messages': contact_messages,
        'contact_messages_page': contact_messages,
        'contact_query': contact_query,
        'new_contact_messages': new_contact_messages,
        'total_contact_messages': total_contact_messages,
        'quotations': quotations,
        'quotations_page': quotations,
        'quote_query': quote_query,
        'quote_status_filter': quote_status,
        'quote_date_from': quote_date_from,
        'quote_date_to': quote_date_to,
        'products': products,
        'products_page': products,
        'product_query': product_query,
        'categories': categories,
        'gallery_items': gallery_items,
        'gallery_items_page': gallery_items,
        'gallery_query': gallery_query,
        'total_gallery': gallery_items_qs.count(),
        'published_gallery': published_gallery,
        'gallery_category_choices': GALLERY_CATEGORY_CHOICES,
        'pricing_groups': pricing_groups,
        'pricing_groups_page': pricing_groups,
        'pricing_group_query': pricing_group_query,
        'pricing_items': pricing_items,
        'pricing_items_page': pricing_items,
        'pricing_item_query': pricing_item_query,
        'total_pricing_groups': MediaPricingGroup.objects.count(),
        'total_pricing_items': MediaPricingItem.objects.count(),
        'pricing_tab_choices': PRICING_TAB_CHOICES,
        'pricing_display_choices': DISPLAY_STYLE_CHOICES,
        'pricing_badge_choices': BADGE_STYLE_CHOICES,
        'pricing_tabs_nav': PRICING_TABS,
        'company_divisions': company_divisions,
        'total_divisions': company_divisions.count(),
        'published_divisions': published_divisions,
        'division_link_choices': DIVISION_LINK_CHOICES,
        'site_link_choices': SITE_LINK_CHOICES,
        'whatsapp_endpoints': [
            {
                'id': endpoint.id,
                'route': endpoint.route,
                'label': endpoint.get_route_display(),
                'whatsapp_number': endpoint.whatsapp_number,
                'effective_number': endpoint.get_effective_number(),
                'is_active': endpoint.is_active,
            }
            for endpoint in whatsapp_endpoints
        ],
    }
    return render(request, 'dashboard.html', context)


@login_required
@user_passes_test(_staff_required)
def export_products_csv(request):
    from .exports import export_products_csv as build_csv
    return build_csv(request)


@login_required
@user_passes_test(_staff_required)
def export_categories_csv(request):
    from .exports import export_categories_csv as build_csv
    return build_csv(request)


@login_required
@user_passes_test(_staff_required)
def export_quotations_csv(request):
    from .exports import export_quotations_csv as build_csv
    return build_csv(request)


@login_required
@user_passes_test(_staff_required)
def export_quotation_items_csv(request):
    from .exports import export_quotation_items_csv as build_csv
    return build_csv(request)


@login_required
@user_passes_test(_staff_required)
def export_contacts_csv(request):
    from .exports import export_contacts_csv as build_csv
    return build_csv(request)


@login_required
@user_passes_test(_staff_required)
def export_gallery_csv(request):
    from .exports import export_gallery_csv as build_csv
    return build_csv(request)


def _pricing_group_to_dict(group):
    return {
        'id': group.id,
        'tab': group.tab,
        'tab_label': group.get_tab_display(),
        'title': group.title,
        'header_icon': group.header_icon,
        'display_style': group.display_style,
        'display_style_label': group.get_display_style_display(),
        'table_details_header': group.table_details_header,
        'footer_note': group.footer_note,
        'order': group.order,
        'is_published': group.is_published,
        'item_count': group.items.count(),
    }


def _pricing_item_to_dict(item):
    return {
        'id': item.id,
        'group_id': item.group_id,
        'group_title': item.group.title,
        'group_display_style': item.group.display_style,
        'tab': item.group.tab,
        'tab_label': item.group.get_tab_display(),
        'tier_label': item.tier_label,
        'badge_style': item.badge_style,
        'badge_class': item.get_badge_class(),
        'title': item.title,
        'details': item.details,
        'price_amount': item.price_amount,
        'price_display': item.get_price_display(),
        'options_heading': item.options_heading,
        'options_text': item.options_text,
        'book_button_text': item.book_button_text,
        'whatsapp_message': item.whatsapp_message,
        'whatsapp_url': item.get_whatsapp_url(),
        'order': item.order,
        'is_published': item.is_published,
    }


@login_required
@user_passes_test(_staff_required)
def gallery_item_detail_dashboard_ajax(request, item_id):
    item = get_object_or_404(GalleryItem, id=item_id)
    return JsonResponse({'success': True, 'item': _gallery_item_to_dict(item)})


@login_required
@user_passes_test(_staff_required)
@require_POST
def gallery_item_create_ajax(request):
    form = GalleryItemForm(request.POST, request.FILES)
    if form.is_valid():
        item = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Gallery item '{item.title}' created successfully.",
            'item': _gallery_item_to_dict(item),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def gallery_item_update_ajax(request, item_id):
    item = get_object_or_404(GalleryItem, id=item_id)
    form = GalleryItemForm(request.POST, request.FILES, instance=item)
    if form.is_valid():
        item = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Gallery item '{item.title}' updated successfully.",
            'item': _gallery_item_to_dict(item),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def gallery_item_delete_ajax(request, item_id):
    item = get_object_or_404(GalleryItem, id=item_id)
    title = item.title
    item.delete()
    return JsonResponse({
        'success': True,
        'message': f"Gallery item '{title}' deleted successfully.",
        'item_id': item_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def toggle_gallery_item_publish_ajax(request, item_id):
    item = get_object_or_404(GalleryItem, id=item_id)
    item.is_published = not item.is_published
    item.save()
    status = 'published' if item.is_published else 'hidden'
    return JsonResponse({
        'success': True,
        'message': f"'{item.title}' is now {status} on the gallery page.",
        'is_published': item.is_published,
    })


@login_required
@user_passes_test(_staff_required)
def product_detail_dashboard_ajax(request, product_id):
    product = get_object_or_404(StationeryProduct, id=product_id)
    return JsonResponse({'success': True, 'product': _product_to_dict(product)})


def _category_to_dict(category):
    return {
        'id': category.id,
        'name': category.name,
        'slug': category.slug,
        'icon': category.icon,
        'description': category.description,
        'order': category.order,
        'product_count': category.products.count(),
    }


@login_required
@user_passes_test(_staff_required)
def category_detail_dashboard_ajax(request, category_id):
    category = get_object_or_404(StationeryCategory, id=category_id)
    return JsonResponse({'success': True, 'category': _category_to_dict(category)})


@login_required
@user_passes_test(_staff_required)
@require_POST
def category_create_ajax(request):
    form = StationeryCategoryForm(request.POST)
    if form.is_valid():
        category = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Category '{category.name}' created successfully.",
            'category': _category_to_dict(category),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def category_update_ajax(request, category_id):
    category = get_object_or_404(StationeryCategory, id=category_id)
    form = StationeryCategoryForm(request.POST, instance=category)
    if form.is_valid():
        category = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Category '{category.name}' updated successfully.",
            'category': _category_to_dict(category),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def category_delete_ajax(request, category_id):
    category = get_object_or_404(StationeryCategory, id=category_id)
    product_count = category.products.count()
    if product_count:
        return JsonResponse({
            'success': False,
            'error': (
                f"Cannot delete '{category.name}' because it has {product_count} product"
                f"{'s' if product_count != 1 else ''}. Move or delete those products first."
            ),
        }, status=400)
    name = category.name
    category.delete()
    return JsonResponse({
        'success': True,
        'message': f"Category '{name}' deleted successfully.",
        'category_id': category_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def product_create_ajax(request):
    form = StationeryProductForm(request.POST, request.FILES)
    if form.is_valid():
        product = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Product '{product.name}' created successfully.",
            'product': _product_to_dict(product),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def product_update_ajax(request, product_id):
    product = get_object_or_404(StationeryProduct, id=product_id)
    form = StationeryProductForm(request.POST, request.FILES, instance=product)
    if form.is_valid():
        product = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Product '{product.name}' updated successfully.",
            'product': _product_to_dict(product),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def product_delete_ajax(request, product_id):
    product = get_object_or_404(StationeryProduct, id=product_id)
    name = product.name
    product.delete()
    return JsonResponse({
        'success': True,
        'message': f"Product '{name}' deleted successfully.",
        'product_id': product_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def products_bulk_ajax(request):
    """Bulk delete / availability for selected stationery products."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload.'}, status=400)

    action = (data.get('action') or '').strip()
    raw_ids = data.get('product_ids') or []
    if not isinstance(raw_ids, list) or not raw_ids:
        return JsonResponse({'success': False, 'error': 'Select at least one product.'}, status=400)

    product_ids = []
    for value in raw_ids:
        try:
            product_ids.append(int(value))
        except (TypeError, ValueError):
            return JsonResponse({'success': False, 'error': 'Invalid product id.'}, status=400)

    qs = StationeryProduct.objects.filter(id__in=product_ids)
    found_ids = list(qs.values_list('id', flat=True))
    if not found_ids:
        return JsonResponse({'success': False, 'error': 'No matching products found.'}, status=404)

    if action == 'delete':
        deleted_count, _ = qs.delete()
        return JsonResponse({
            'success': True,
            'action': action,
            'product_ids': found_ids,
            'count': deleted_count,
            'message': f'Deleted {deleted_count} product{"s" if deleted_count != 1 else ""}.',
        })

    if action == 'make_available':
        updated = qs.update(is_available=True)
        return JsonResponse({
            'success': True,
            'action': action,
            'product_ids': found_ids,
            'count': updated,
            'is_available': True,
            'message': f'Marked {updated} product{"s" if updated != 1 else ""} as available.',
        })

    if action == 'make_hidden':
        updated = qs.update(is_available=False)
        return JsonResponse({
            'success': True,
            'action': action,
            'product_ids': found_ids,
            'count': updated,
            'is_available': False,
            'message': f'Hid {updated} product{"s" if updated != 1 else ""} from the shop.',
        })

    return JsonResponse({
        'success': False,
        'error': 'Unsupported bulk action. Use delete, make_available, or make_hidden.',
    }, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def update_quotation_status_ajax(request, quote_id):
    try:
        data = json.loads(request.body)
        status = data.get('status')
        valid_statuses = dict(Quotation.STATUS_CHOICES)
        if status not in valid_statuses:
            return JsonResponse({'success': False, 'error': 'Invalid status choice.'}, status=400)
            
        quotation = get_object_or_404(Quotation, id=quote_id)
        quotation.status = status
        quotation.save()
        
        return JsonResponse({
            'success': True,
            'message': f"{quotation.quote_number} status updated to {valid_statuses[status]}.",
            'status': status,
            'status_label': valid_statuses[status],
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@user_passes_test(_staff_required)
def quotation_detail_dashboard_ajax(request, quote_id):
    quotation = get_object_or_404(Quotation, id=quote_id)
    return JsonResponse({
        'success': True,
        'quotation': {
            'id': quotation.id,
            'quote_number': quotation.quote_number,
            'name': quotation.name,
            'client_tin': quotation.client_tin,
            'whatsapp_number': quotation.whatsapp_number,
            'email': quotation.email or '',
            'notes': quotation.notes or '',
            'status': quotation.status,
            'status_label': quotation.get_status_display(),
            'total_amount': quotation.total_amount,
            'created_at': quotation.created_at.strftime('%Y-%m-%d'),
        },
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def quotation_update_ajax(request, quote_id):
    quotation = get_object_or_404(Quotation, id=quote_id)
    name = (request.POST.get('name') or '').strip()
    client_tin = (request.POST.get('client_tin') or '').strip()
    whatsapp_number = normalize_phone(request.POST.get('whatsapp_number'))
    email = (request.POST.get('email') or '').strip()
    notes = (request.POST.get('notes') or '').strip()

    errors = {}
    if not name:
        errors['name'] = ['Client name is required.']
    if len(whatsapp_number) < 9:
        errors['whatsapp_number'] = ['Enter a valid WhatsApp number.']
    if email:
        try:
            validate_email(email)
        except ValidationError:
            errors['email'] = ['Enter a valid email address.']
    if errors:
        return JsonResponse({'success': False, 'errors': errors}, status=400)

    with transaction.atomic():
        customer, _ = Customer.objects.update_or_create(
            whatsapp_number=whatsapp_number,
            defaults={
                'name': name,
                'tin': client_tin,
                'email': email,
            },
        )
        quotation.customer = customer
        quotation.name = name
        quotation.client_tin = client_tin
        quotation.whatsapp_number = whatsapp_number
        quotation.email = email or None
        quotation.notes = notes
        quotation.save()

    return JsonResponse({
        'success': True,
        'message': f'{quotation.quote_number} updated successfully.',
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def quotation_delete_ajax(request, quote_id):
    quotation = get_object_or_404(Quotation, id=quote_id)
    quote_number = quotation.quote_number
    quotation.delete()
    return JsonResponse({
        'success': True,
        'message': f'{quote_number} deleted successfully.',
        'quotation_id': quote_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def toggle_product_availability_ajax(request, product_id):
    try:
        product = get_object_or_404(StationeryProduct, id=product_id)
        product.is_available = not product.is_available
        product.save()
        
        return JsonResponse({
            'success': True,
            'message': f"Product '{product.name}' availability set to {product.is_available}.",
            'is_available': product.is_available
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@user_passes_test(_staff_required)
def division_detail_dashboard_ajax(request, division_id):
    division = get_object_or_404(CompanyDivision, id=division_id)
    return JsonResponse({'success': True, 'division': _division_to_dict(division)})


@login_required
@user_passes_test(_staff_required)
@require_POST
def division_create_ajax(request):
    form = CompanyDivisionForm(request.POST, request.FILES)
    if form.is_valid():
        division = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Division '{division.title}' created successfully.",
            'division': _division_to_dict(division),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def division_update_ajax(request, division_id):
    division = get_object_or_404(CompanyDivision, id=division_id)
    form = CompanyDivisionForm(request.POST, request.FILES, instance=division)
    if form.is_valid():
        division = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Division '{division.title}' updated successfully.",
            'division': _division_to_dict(division),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def division_delete_ajax(request, division_id):
    division = get_object_or_404(CompanyDivision, id=division_id)
    title = division.title
    division.delete()
    return JsonResponse({
        'success': True,
        'message': f"Division '{title}' deleted successfully.",
        'division_id': division_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def toggle_division_publish_ajax(request, division_id):
    division = get_object_or_404(CompanyDivision, id=division_id)
    division.is_published = not division.is_published
    division.save()
    status = 'published' if division.is_published else 'hidden'
    return JsonResponse({
        'success': True,
        'message': f"'{division.title}' is now {status} on the homepage.",
        'is_published': division.is_published,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def update_contact_message_status_ajax(request, message_id):
    try:
        data = json.loads(request.body)
        status = data.get('status')
        if status not in ('new', 'read', 'responded'):
            return JsonResponse({'success': False, 'error': 'Invalid status.'}, status=400)
        msg = get_object_or_404(ContactMessage, id=message_id)
        msg.status = status
        msg.save()
        return JsonResponse({
            'success': True,
            'message': f"Message #{message_id} marked as {status}.",
            'status': status,
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@user_passes_test(_staff_required)
def contact_message_detail_ajax(request, message_id):
    msg = get_object_or_404(ContactMessage, id=message_id)
    if msg.status == 'new':
        msg.status = 'read'
        msg.save()
    return JsonResponse({'success': True, 'message': _contact_message_to_dict(msg)})


@login_required
@user_passes_test(_staff_required)
def pricing_group_detail_ajax(request, group_id):
    group = get_object_or_404(MediaPricingGroup, id=group_id)
    return JsonResponse({'success': True, 'group': _pricing_group_to_dict(group)})


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_group_create_ajax(request):
    form = MediaPricingGroupForm(request.POST)
    if form.is_valid():
        group = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Pricing section '{group.title}' created.",
            'group': _pricing_group_to_dict(group),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_group_update_ajax(request, group_id):
    group = get_object_or_404(MediaPricingGroup, id=group_id)
    form = MediaPricingGroupForm(request.POST, instance=group)
    if form.is_valid():
        group = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Pricing section '{group.title}' updated.",
            'group': _pricing_group_to_dict(group),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_group_delete_ajax(request, group_id):
    group = get_object_or_404(MediaPricingGroup, id=group_id)
    title = group.title
    group.delete()
    return JsonResponse({
        'success': True,
        'message': f"Pricing section '{title}' and its packages were deleted.",
        'group_id': group_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def toggle_pricing_group_publish_ajax(request, group_id):
    group = get_object_or_404(MediaPricingGroup, id=group_id)
    group.is_published = not group.is_published
    group.save()
    status = 'published' if group.is_published else 'hidden'
    return JsonResponse({
        'success': True,
        'message': f"Section '{group.title}' is now {status}.",
        'is_published': group.is_published,
    })


@login_required
@user_passes_test(_staff_required)
def pricing_item_detail_ajax(request, item_id):
    item = get_object_or_404(MediaPricingItem, id=item_id)
    return JsonResponse({'success': True, 'item': _pricing_item_to_dict(item)})


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_item_create_ajax(request):
    form = MediaPricingItemForm(request.POST)
    if form.is_valid():
        item = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Package '{item}' created.",
            'item': _pricing_item_to_dict(item),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_item_update_ajax(request, item_id):
    item = get_object_or_404(MediaPricingItem, id=item_id)
    form = MediaPricingItemForm(request.POST, instance=item)
    if form.is_valid():
        item = form.save()
        return JsonResponse({
            'success': True,
            'message': f"Package '{item}' updated.",
            'item': _pricing_item_to_dict(item),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def pricing_item_delete_ajax(request, item_id):
    item = get_object_or_404(MediaPricingItem, id=item_id)
    label = str(item)
    item.delete()
    return JsonResponse({
        'success': True,
        'message': f"Package '{label}' deleted.",
        'item_id': item_id,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def toggle_pricing_item_publish_ajax(request, item_id):
    item = get_object_or_404(MediaPricingItem, id=item_id)
    item.is_published = not item.is_published
    item.save()
    status = 'published' if item.is_published else 'hidden'
    return JsonResponse({
        'success': True,
        'message': f"Package is now {status} on the media page.",
        'is_published': item.is_published,
    })


def _site_settings_to_dict(settings_obj):
    data = {}
    skip = {'hero_bg_image', 'about_image', 'advantage_image'}
    for field in SiteSettings._meta.fields:
        if field.name in skip:
            continue
        value = getattr(settings_obj, field.name)
        if hasattr(value, 'isoformat'):
            value = value.isoformat()
        data[field.name] = value
    data['hero_bg_display_url'] = settings_obj.get_hero_bg_url()
    data['about_image_display_url'] = settings_obj.get_about_image_url()
    data['advantage_image_display_url'] = settings_obj.get_advantage_image_url()
    return data


@login_required
@user_passes_test(_staff_required)
def site_settings_detail_ajax(request):
    settings_obj = SiteSettings.load()
    return JsonResponse({
        'success': True,
        'settings': _site_settings_to_dict(settings_obj),
        'updated_at': settings_obj.updated_at.strftime('%b %d, %Y %H:%M'),
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def site_settings_update_ajax(request):
    settings_obj = SiteSettings.load()
    form = SiteSettingsForm(request.POST, request.FILES, instance=settings_obj)
    if form.is_valid():
        settings_obj = form.save()
        return JsonResponse({
            'success': True,
            'message': 'Site settings saved successfully.',
            'settings': _site_settings_to_dict(settings_obj),
            'updated_at': settings_obj.updated_at.strftime('%b %d, %Y %H:%M'),
        })
    return JsonResponse({'success': False, 'errors': _form_errors_json(form)}, status=400)


@login_required
@user_passes_test(_staff_required)
@require_POST
def account_update_ajax(request):
    """Let the signed-in manager change their own username and/or password."""
    user = request.user
    current_password = request.POST.get('current_password') or ''
    new_username = (request.POST.get('new_username') or '').strip()
    new_password1 = request.POST.get('new_password1') or ''
    new_password2 = request.POST.get('new_password2') or ''

    change_username = bool(new_username) and new_username != user.username
    change_password = bool(new_password1 or new_password2)

    errors = {}

    if not user.check_password(current_password):
        errors['current_password'] = ['Your current password is incorrect.']

    if not change_username and not change_password:
        errors['new_username'] = ['Enter a new username or a new password to update.']

    if change_username and User.objects.exclude(pk=user.pk).filter(username__iexact=new_username).exists():
        errors['new_username'] = ['That username is already taken.']

    if change_password:
        if new_password1 != new_password2:
            errors['new_password2'] = ['The two password fields do not match.']
        else:
            try:
                validate_password(new_password1, user)
            except ValidationError as exc:
                errors['new_password1'] = list(exc.messages)

    if errors:
        return JsonResponse({'success': False, 'errors': errors}, status=400)

    if change_username:
        user.username = new_username
    if change_password:
        user.set_password(new_password1)
    user.save()

    if change_password:
        update_session_auth_hash(request, user)

    return JsonResponse({
        'success': True,
        'message': 'Your login credentials were updated successfully.',
        'username': user.username,
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def staff_password_reset_ajax(request):
    """Allow a manager to reset another staff member's password."""
    target = get_object_or_404(User, pk=request.POST.get('user_id'))
    new_password1 = request.POST.get('new_password1') or ''
    new_password2 = request.POST.get('new_password2') or ''

    if not (target.is_staff or target.is_superuser):
        return JsonResponse(
            {'success': False, 'error': 'You can only reset staff accounts.'},
            status=400,
        )

    if target.is_superuser and not request.user.is_superuser:
        return JsonResponse(
            {'success': False, 'error': 'Only a superuser can reset a superuser password.'},
            status=403,
        )

    errors = {}
    if not new_password1:
        errors['new_password1'] = ['Enter a new password.']
    elif new_password1 != new_password2:
        errors['new_password2'] = ['The two password fields do not match.']
    else:
        try:
            validate_password(new_password1, target)
        except ValidationError as exc:
            errors['new_password1'] = list(exc.messages)

    if errors:
        return JsonResponse({'success': False, 'errors': errors}, status=400)

    target.set_password(new_password1)
    target.save()

    if target.pk == request.user.pk:
        update_session_auth_hash(request, target)

    return JsonResponse({
        'success': True,
        'message': f"Password for '{target.username}' has been reset.",
    })


@login_required
@user_passes_test(_staff_required)
@require_POST
def whatsapp_endpoint_update_ajax(request, route):
    if route not in ROUTE_LABELS:
        return JsonResponse({'success': False, 'error': 'Unknown division route.'}, status=404)

    number = normalize_phone(request.POST.get('whatsapp_number'))
    if number and len(number) < 9:
        return JsonResponse({
            'success': False,
            'errors': {'whatsapp_number': ['Enter a valid WhatsApp number or leave it blank.']},
        }, status=400)

    endpoint, _ = WhatsAppEndpoint.objects.get_or_create(route=route)
    endpoint.whatsapp_number = number
    endpoint.is_active = request.POST.get('is_active') in ('1', 'true', 'on', 'yes')
    endpoint.save()

    effective_number = resolve_whatsapp_number(route)
    return JsonResponse({
        'success': True,
        'message': f"{ROUTE_LABELS[route]} WhatsApp routing updated.",
        'endpoint': {
            'route': route,
            'label': ROUTE_LABELS[route],
            'whatsapp_number': endpoint.whatsapp_number,
            'effective_number': effective_number,
            'is_active': endpoint.is_active,
            'uses_global_default': not (endpoint.is_active and endpoint.whatsapp_number),
        },
    })