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
        'icon_class': 'pricing-tab-icon pricing-tab-icon--heart',
    },
    {
        'slug': 'events',
        'label': 'Events & Studio',
        'icon': 'bi-calendar-event-fill',
        'icon_class': 'pricing-tab-icon pricing-tab-icon--events',
    },
    {
        'slug': 'video',
        'label': 'Video Production',
        'icon': 'bi-play-btn-fill',
        'icon_class': 'pricing-tab-icon pricing-tab-icon--video',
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
    'danger': 'badge-brand-muted',
    'primary': 'badge-brand',
    'info': 'badge-brand-muted',
    'warning': 'badge-brand',
    'secondary': 'badge-brand-muted',
    'dark': 'badge-brand',
    'success': 'badge-brand-muted',
}

COMPANY_WHATSAPP = '250783558316'
