"""Central WhatsApp destination routing for ABIB divisions."""
import re
import urllib.parse


ROUTE_SUPPLIES = 'supplies'
ROUTE_MEDIA = 'media'
ROUTE_TECH = 'tech'

ROUTE_LABELS = {
    ROUTE_SUPPLIES: 'Shop / Supplies',
    ROUTE_MEDIA: 'Media',
    ROUTE_TECH: 'Tech / IT',
}

CONTACT_SUBJECT_ROUTES = {
    'stationery': ROUTE_SUPPLIES,
    'bulk_quote': ROUTE_SUPPLIES,
    'media': ROUTE_MEDIA,
    'it_training': ROUTE_TECH,
}


def normalize_whatsapp_number(phone):
    """Return digits suitable for wa.me; convert Rwanda local 07… to 2507…."""
    digits = re.sub(r'\D', '', phone or '')
    if digits.startswith('0') and len(digits) >= 9:
        digits = f'250{digits[1:]}'
    return digits


def resolve_whatsapp_number(route=None, override=None):
    """Resolve explicit override → active division endpoint → global fallback."""
    override_digits = normalize_whatsapp_number(override)
    if override_digits:
        return override_digits

    from .models import SiteSettings, WhatsAppEndpoint

    if route in ROUTE_LABELS:
        endpoint = WhatsAppEndpoint.objects.filter(route=route, is_active=True).first()
        if endpoint:
            endpoint_digits = normalize_whatsapp_number(endpoint.whatsapp_number)
            if endpoint_digits:
                return endpoint_digits

    return normalize_whatsapp_number(SiteSettings.load().contact_whatsapp)


def build_whatsapp_url(message, route=None, override=None):
    number = resolve_whatsapp_number(route=route, override=override)
    return f'https://wa.me/{number}?text={urllib.parse.quote(message)}'


def resolve_all_whatsapp_numbers():
    """Resolve all public destinations with a single endpoint query."""
    from .models import SiteSettings, WhatsAppEndpoint

    fallback = normalize_whatsapp_number(SiteSettings.load().contact_whatsapp)
    endpoints = {
        endpoint.route: endpoint
        for endpoint in WhatsAppEndpoint.objects.filter(route__in=ROUTE_LABELS)
    }
    resolved = {'default': fallback, 'general': fallback}
    for route in ROUTE_LABELS:
        endpoint = endpoints.get(route)
        number = ''
        if endpoint and endpoint.is_active:
            number = normalize_whatsapp_number(endpoint.whatsapp_number)
        resolved[route] = number or fallback
    return resolved
