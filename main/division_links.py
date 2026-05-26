"""Internal link targets for homepage division cards."""

SITE_LINK_CHOICES = [
    ('home', 'Home'),
    ('stationery', 'Stationery / ABIB Supplies'),
    ('media', 'Media Services'),
    ('tech', 'IT Services / ABIB Tech'),
    ('gallery', 'Gallery'),
    ('contact', 'Contact'),
    ('about', 'About'),
    ('custom', 'Custom URL'),
]

# Alias for division cards (excludes home)
DIVISION_LINK_CHOICES = [c for c in SITE_LINK_CHOICES if c[0] != 'home']

SITE_LINK_URL_NAMES = {
    'home': 'home',
    'stationery': 'stationery',
    'media': 'media',
    'tech': 'tech',
    'gallery': 'gallery',
    'contact': 'contact',
    'about': 'about',
}

DIVISION_LINK_URL_NAMES = SITE_LINK_URL_NAMES
