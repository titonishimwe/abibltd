from django.db.models import Count, Q

from .models import StationeryCategory, StationeryProduct
from .stationery_units import UNIT_TYPE_CHOICES

SORT_OPTIONS = {
    'category': ('category__order', 'category__name', 'name'),
    'price_asc': ('price', 'name'),
    'price_desc': ('-price', 'name'),
    'name_asc': ('name',),
    'newest': ('-created_at',),
}


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def get_filtered_products(request):
    """Apply catalog filters from query string; return queryset + filter state."""
    qs = StationeryProduct.objects.filter(is_available=True).select_related('category')

    state = {
        'q': request.GET.get('q', '').strip(),
        'category': request.GET.get('category', '').strip(),
        'unit': request.GET.get('unit', '').strip(),
        'sort': request.GET.get('sort', 'category').strip(),
        'min_price': _parse_int(request.GET.get('min_price')),
        'max_price': _parse_int(request.GET.get('max_price')),
    }

    if state['q']:
        qs = qs.filter(
            Q(name__icontains=state['q'])
            | Q(short_description__icontains=state['q'])
            | Q(description__icontains=state['q'])
            | Q(category__name__icontains=state['q'])
        )

    if state['category'] and state['category'] != 'all':
        qs = qs.filter(category__slug=state['category'])

    valid_units = {code for code, _ in UNIT_TYPE_CHOICES}
    if state['unit'] in valid_units:
        qs = qs.filter(unit_type=state['unit'])
    else:
        state['unit'] = ''

    if state['min_price'] is not None:
        qs = qs.filter(price__gte=state['min_price'])
    if state['max_price'] is not None:
        qs = qs.filter(price__lte=state['max_price'])

    sort_key = state['sort'] if state['sort'] in SORT_OPTIONS else 'category'
    state['sort'] = sort_key
    qs = qs.order_by(*SORT_OPTIONS[sort_key])

    return qs, state


def get_categories_with_counts(request, filter_state):
    """Category sidebar: counts reflect search/unit/price filters (not category)."""
    base = StationeryProduct.objects.filter(is_available=True)

    if filter_state['q']:
        base = base.filter(
            Q(name__icontains=filter_state['q'])
            | Q(short_description__icontains=filter_state['q'])
            | Q(description__icontains=filter_state['q'])
            | Q(category__name__icontains=filter_state['q'])
        )
    if filter_state['unit']:
        base = base.filter(unit_type=filter_state['unit'])
    if filter_state['min_price'] is not None:
        base = base.filter(price__gte=filter_state['min_price'])
    if filter_state['max_price'] is not None:
        base = base.filter(price__lte=filter_state['max_price'])

    categories = (
        StationeryCategory.objects.annotate(
            product_count=Count('products', filter=Q(products__is_available=True)),
            filtered_count=Count('products', filter=Q(products__in=base)),
        )
        .order_by('-product_count', 'name')
    )
    return categories


def build_category_sections(categories, products_qs, filter_state):
    """Group filtered products under their categories for sectioned layout."""
    products = list(products_qs)
    by_category = {}
    for product in products:
        by_category.setdefault(product.category_id, []).append(product)

    sections = []
    active_slug = filter_state.get('category', '')

    if active_slug and active_slug != 'all':
        cat = next((c for c in categories if c.slug == active_slug), None)
        if cat and cat.id in by_category:
            sections.append({
                'category': cat,
                'products': by_category[cat.id],
            })
        return sections, len(products)

    for cat in categories:
        if cat.id in by_category:
            sections.append({
                'category': cat,
                'products': by_category[cat.id],
            })
    return sections, len(products)


def build_query_string(request, **overrides):
    params = request.GET.copy()
    for key, value in overrides.items():
        if value is None or value == '':
            params.pop(key, None)
        else:
            params[key] = str(value)
    return params.urlencode()


def has_active_filters(filter_state):
    return any([
        filter_state.get('q'),
        filter_state.get('category') and filter_state['category'] != 'all',
        filter_state.get('unit'),
        filter_state.get('min_price') is not None,
        filter_state.get('max_price') is not None,
        filter_state.get('sort') and filter_state['sort'] != 'category',
    ])
