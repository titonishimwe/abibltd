"""Gallery filter categories — slug must match GalleryItem.category values."""

GALLERY_CATEGORY_CHOICES = [
    ('photography', 'Photography'),
    ('videography', 'Videography'),
    ('livestreaming', 'Livestreaming'),
    ('studio-tech', 'Studio & Tech'),
]

GALLERY_BADGE_CLASSES = {
    'photography': 'bg-warning text-dark',
    'videography': 'bg-danger text-white',
    'livestreaming': 'bg-info text-white',
    'studio-tech': 'bg-success text-white',
}

GALLERY_FILTER_BUTTONS = [
    {'slug': 'all', 'label': 'All Work', 'icon': 'bi-grid-fill'},
    {'slug': 'photography', 'label': 'Photography', 'icon': 'bi-camera-fill'},
    {'slug': 'videography', 'label': 'Videography', 'icon': 'bi-camera-reels-fill'},
    {'slug': 'livestreaming', 'label': 'Livestreaming', 'icon': 'bi-broadcast'},
    {'slug': 'studio-tech', 'label': 'Studio & Tech', 'icon': 'bi-mic-fill'},
]

COMPANY_WHATSAPP = '250783558316'
