from django import template

from ..catalog import build_query_string

register = template.Library()


@register.simple_tag(takes_context=True)
def catalog_query(context, **kwargs):
    """Build stationery catalog query string, preserving other active filters."""
    request = context['request']
    return build_query_string(request, **kwargs)
