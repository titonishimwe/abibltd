from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db.models import Sum
import urllib.parse
import json
from .models import (
    StationeryCategory,
    StationeryProduct,
    Quotation,
    QuotationItem,
    GalleryItem,
    MediaPricingGroup,
    MediaPricingItem,
    ContactMessage,
    CompanyDivision,
    SiteSettings,
)
from .forms import (
    StationeryProductForm,
    GalleryItemForm,
    MediaPricingGroupForm,
    MediaPricingItemForm,
    ContactMessageForm,
    CompanyDivisionForm,
    SiteSettingsForm,
)
from .division_links import DIVISION_LINK_CHOICES, SITE_LINK_CHOICES
from .contact_messages import build_company_whatsapp_url, build_reply_whatsapp_url
from .gallery_categories import GALLERY_FILTER_BUTTONS, GALLERY_CATEGORY_CHOICES
from .pricing_config import PRICING_TAB_CHOICES, PRICING_TABS, DISPLAY_STYLE_CHOICES, BADGE_STYLE_CHOICES
from .pricing import build_pricing_tabs
from .proforma import (
    build_proforma_context,
    build_cart_whatsapp_message,
    build_cart_whatsapp_url,
    cart_to_line_items,
    format_invoice_number,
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


def _product_to_dict(product):
    return {
        'id': product.id,
        'name': product.name,
        'short_description': product.short_description,
        'description': product.description,
        'price': product.price,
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
    category_sections, total_results = build_category_sections(
        categories, products_qs, filter_state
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
    items = GalleryItem.objects.filter(is_published=True)
    context = {
        'gallery_items': items,
        'gallery_filters': GALLERY_FILTER_BUTTONS,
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
    whatsapp = SiteSettings.load().contact_whatsapp
    return f"https://wa.me/{whatsapp}?text={urllib.parse.quote(full_message)}"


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
        format_invoice_number(quotation.id),
    )
    context = build_proforma_context(
        line_items=line_items,
        total_amount=total_amount,
        issue_date=quotation.created_at.date(),
        invoice_number=format_invoice_number(quotation.id),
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
        name = data.get('name')
        client_tin = data.get('client_tin', '')
        whatsapp_number = data.get('whatsapp_number')
        email = data.get('email', '')
        notes = data.get('notes', '')
        
        cart = request.session.get('cart', {})
        if not cart:
            return JsonResponse({'success': False, 'error': 'Your cart is empty.'}, status=400)
            
        if not name or not whatsapp_number:
            return JsonResponse({'success': False, 'error': 'Name and WhatsApp number are required.'}, status=400)
            
        with transaction.atomic():
            # Create Quotation record
            quotation = Quotation.objects.create(
                name=name,
                client_tin=client_tin,
                whatsapp_number=whatsapp_number,
                email=email or None,
                notes=notes,
                total_amount=0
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
                
            quotation.total_amount = total_amount
            quotation.save()
            
        invoice_no = format_invoice_number(quotation.id)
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
    responded_quotes = Quotation.objects.filter(status='responded').count()
    cancelled_quotes = Quotation.objects.filter(status='cancelled').count()
    
    total_amount_agg = Quotation.objects.filter(status='responded').aggregate(Sum('total_amount'))
    total_revenue = total_amount_agg['total_amount__sum'] or 0
    
    active_products = StationeryProduct.objects.filter(is_available=True).count()
    total_products = StationeryProduct.objects.count()
    
    total_managers = User.objects.filter(is_staff=True).count() + User.objects.filter(is_superuser=True).count()

    new_contact_messages = ContactMessage.objects.filter(status='new').count()
    total_contact_messages = ContactMessage.objects.count()
    
    # Data tables
    contact_messages = ContactMessage.objects.all().order_by('-created_at')
    quotations = Quotation.objects.all().order_by('-created_at')
    products = StationeryProduct.objects.all().order_by('-created_at')
    categories = StationeryCategory.objects.all()
    gallery_items = GalleryItem.objects.all()
    published_gallery = gallery_items.filter(is_published=True).count()
    company_divisions = CompanyDivision.objects.all().order_by('order', 'title')
    published_divisions = company_divisions.filter(is_published=True).count()
    
    context = {
        'total_quotes': total_quotes,
        'pending_quotes': pending_quotes,
        'responded_quotes': responded_quotes,
        'cancelled_quotes': cancelled_quotes,
        'total_revenue': total_revenue,
        'active_products': active_products,
        'total_products': total_products,
        'total_managers': total_managers,
        'contact_messages': contact_messages,
        'new_contact_messages': new_contact_messages,
        'total_contact_messages': total_contact_messages,
        'quotations': quotations,
        'products': products,
        'categories': categories,
        'gallery_items': gallery_items,
        'total_gallery': gallery_items.count(),
        'published_gallery': published_gallery,
        'gallery_category_choices': GALLERY_CATEGORY_CHOICES,
        'pricing_groups': MediaPricingGroup.objects.all().order_by('tab', 'order', 'title'),
        'pricing_items': MediaPricingItem.objects.select_related('group').order_by('group__tab', 'group__order', 'order'),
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
    }
    return render(request, 'dashboard.html', context)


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
def update_quotation_status_ajax(request, quote_id):
    try:
        data = json.loads(request.body)
        status = data.get('status')
        if status not in ['pending', 'responded', 'cancelled']:
            return JsonResponse({'success': False, 'error': 'Invalid status choice.'}, status=400)
            
        quotation = get_object_or_404(Quotation, id=quote_id)
        quotation.status = status
        quotation.save()
        
        return JsonResponse({
            'success': True,
            'message': f"Quotation #{quote_id} status updated to {status}.",
            'status': status
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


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