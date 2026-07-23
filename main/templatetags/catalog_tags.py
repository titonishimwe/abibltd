from django import template

from ..catalog import build_query_string

register = template.Library()


@register.simple_tag(takes_context=True)
def catalog_query(context, **kwargs):
    """Build stationery catalog query string, preserving other active filters."""
    request = context['request']
    return build_query_string(request, **kwargs)


@register.simple_tag(takes_context=True)
def product_order_whatsapp_url(context, product):
    """WhatsApp order link with absolute product URL from the current request."""
    return product.get_order_whatsapp_url(request=context.get('request'))


@register.inclusion_tag('partials/pagination.html', takes_context=True)
def pagination(context, page_obj, page_parameter='page', anchor=''):
    """Render compact pagination while preserving unrelated query parameters."""
    if not page_obj or page_obj.paginator.num_pages <= 1:
        return {'page_obj': None}

    request = context['request']
    pages = []
    for number in page_obj.paginator.get_elided_page_range(
        page_obj.number,
        on_each_side=1,
        on_ends=1,
    ):
        if number == page_obj.paginator.ELLIPSIS:
            pages.append({'ellipsis': True})
            continue
        pages.append({
            'number': number,
            'url': f"?{build_query_string(request, **{page_parameter: number})}",
            'current': number == page_obj.number,
        })

    def page_url(number):
        return f"?{build_query_string(request, **{page_parameter: number})}"

    return {
        'page_obj': page_obj,
        'pages': pages,
        'previous_url': page_url(page_obj.previous_page_number()) if page_obj.has_previous() else '',
        'next_url': page_url(page_obj.next_page_number()) if page_obj.has_next() else '',
        'anchor': f'#{anchor}' if anchor else '',
    }
