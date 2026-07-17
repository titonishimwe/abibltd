from .models import SiteSettings
from .whatsapp import resolve_all_whatsapp_numbers


def site_settings(request):
    return {
        'site': SiteSettings.load(),
        'whatsapp_numbers': resolve_all_whatsapp_numbers(),
    }
