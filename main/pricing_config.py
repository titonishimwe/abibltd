"""Media page — Packages & Pricing tabs and display options."""

PRICING_TAB_CHOICES = [
    ('wedding', 'Wedding & Livestreaming'),
    ('events', 'Events & Studio'),
    ('video', 'Video Production'),
]

PRICING_TABS = [
    {
        'slug': 'wedding',
        'label': 'Wedding & Livestreaming',
        'icon': 'bi-heart-fill',
        'icon_class': 'text-danger',
    },
    {
        'slug': 'events',
        'label': 'Events & Studio',
        'icon': 'bi-calendar-event-fill',
        'icon_class': 'text-warning',
    },
    {
        'slug': 'video',
        'label': 'Video Production',
        'icon': 'bi-play-btn-fill',
        'icon_class': 'text-primary',
    },
]

DISPLAY_STYLE_CHOICES = [
    ('table', 'Table (price rows)'),
    ('cards', 'Cards (bullet options)'),
]

BADGE_STYLE_CHOICES = [
    ('danger', 'Red'),
    ('primary', 'Blue'),
    ('info', 'Cyan'),
    ('warning', 'Yellow'),
    ('secondary', 'Gray'),
    ('dark', 'Dark'),
    ('success', 'Green'),
]

BADGE_STYLE_CLASSES = {
    'danger': 'bg-danger bg-opacity-10 text-danger',
    'primary': 'bg-primary bg-opacity-10 text-primary',
    'info': 'bg-info bg-opacity-10 text-info',
    'warning': 'bg-warning bg-opacity-10 text-warning',
    'secondary': 'bg-secondary bg-opacity-10 text-dark',
    'dark': 'bg-dark bg-opacity-10 text-dark',
    'success': 'bg-success bg-opacity-10 text-success',
}

COMPANY_WHATSAPP = '250783558316'
