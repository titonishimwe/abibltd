from django.db import models
from django.utils.text import slugify
from .stationery_units import UNIT_TYPE_CHOICES, infer_unit_type, unit_label_for_type
from .gallery_categories import GALLERY_CATEGORY_CHOICES, GALLERY_BADGE_CLASSES
from .pricing_config import (
    PRICING_TAB_CHOICES,
    DISPLAY_STYLE_CHOICES,
    BADGE_STYLE_CHOICES,
    BADGE_STYLE_CLASSES,
)
from .division_links import (
    DIVISION_LINK_CHOICES,
    DIVISION_LINK_URL_NAMES,
    SITE_LINK_CHOICES,
    SITE_LINK_URL_NAMES,
)
from django.urls import reverse

class StationeryCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    icon = models.CharField(max_length=50, default="bi-journal-text", help_text="Bootstrap icon class, e.g., bi-journal-text")
    description = models.CharField(
        max_length=200,
        blank=True,
        help_text="Short line shown in the catalog sidebar under the category name",
    )
    order = models.IntegerField(default=0, help_text="Ordering rank for display")

    class Meta:
        verbose_name_plural = "Stationery Categories"
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class StationeryProduct(models.Model):
    category = models.ForeignKey(StationeryCategory, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=200)
    short_description = models.CharField(max_length=255, help_text="Shown in list view and quick view")
    description = models.TextField(blank=True, help_text="Full description of the product")
    price = models.IntegerField(help_text="Price in RWF per unit below (per piece, per box, per ream, etc.)")
    cost_price = models.IntegerField(default=0, help_text="Purchase/cost price in RWF per unit (internal, not shown to customers)")
    stock_quantity = models.IntegerField(default=0, help_text="Quantity currently in stock")
    unit_type = models.CharField(
        max_length=20,
        choices=UNIT_TYPE_CHOICES,
        default='piece',
        help_text="How this product is sold and priced on the quotation (Unit column)",
    )
    unit = models.CharField(
        max_length=100,
        blank=True,
        help_text="Legacy display label; auto-filled from unit type if left empty",
    )
    image = models.ImageField(upload_to='stationery/', null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, null=True, help_text="External image URL (fallback if file is not uploaded)")
    whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        default='',
        help_text='Digits only, no +. Leave blank to use the admin WhatsApp from Site Settings.',
    )
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.unit_type:
            self.unit_type = infer_unit_type(self.unit)
        if not self.unit:
            self.unit = self.get_unit_label()
        super().save(*args, **kwargs)

    def get_unit_label(self):
        return unit_label_for_type(self.unit_type, self.unit)

    def get_image_url(self):
        if self.image:
            return self.image.url
        elif self.image_url:
            return self.image_url
        return "/static/images/placeholder.png"

    def get_order_whatsapp_number(self):
        """Product override, then Supplies endpoint, then global default."""
        from .whatsapp import resolve_whatsapp_number
        return resolve_whatsapp_number('supplies', override=self.whatsapp_number)

    def get_shop_product_url(self, request=None):
        """Absolute shop URL for this product (used in WhatsApp order messages)."""
        from urllib.parse import urlencode

        from django.conf import settings

        path = reverse('stationery')
        query = urlencode({'product': self.pk, 'q': self.name})
        relative = f'{path}?{query}'
        if request is not None:
            return request.build_absolute_uri(relative)
        base = getattr(settings, 'PUBLIC_SITE_URL', '') or ''
        if base:
            return f'{base}{relative}'
        return relative

    def get_order_whatsapp_url(self, request=None):
        product_url = self.get_shop_product_url(request=request)
        message = (
            f"Hello ABIB Ltd,\n\n"
            f"I would like to place an order for:\n"
            f"- {self.name} ({self.get_unit_label()}) — estimated {self.price:,} RWF\n\n"
            f"Product link: {product_url}"
        )
        from .whatsapp import build_whatsapp_url
        return build_whatsapp_url(
            message,
            route='supplies',
            override=self.whatsapp_number,
        )

class GalleryItem(models.Model):
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=GALLERY_CATEGORY_CHOICES, default='photography')
    badge_label = models.CharField(
        max_length=50,
        blank=True,
        help_text="Optional badge override (e.g. IT Services, Studio)",
    )
    description = models.CharField(max_length=255, blank=True)
    image = models.ImageField(upload_to='gallery/', null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, null=True)
    whatsapp_message = models.TextField(
        blank=True,
        help_text="Custom WhatsApp inquiry text. Leave blank for auto-generated message.",
    )
    is_published = models.BooleanField(default=True)
    order = models.IntegerField(default=0, help_text="Lower numbers appear first")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'Gallery item'
        verbose_name_plural = 'Gallery items'

    def __str__(self):
        return self.title

    def get_badge_label(self):
        return self.badge_label.strip() or self.get_category_display()

    def get_badge_class(self):
        return GALLERY_BADGE_CLASSES.get(self.category, 'bg-secondary text-white')

    def get_image_url(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return '/static/images/placeholder.png'

    def get_whatsapp_url(self):
        is_tech = self.category == 'studio-tech' and 'server' in self.title.lower()
        division = 'ABIB Tech' if is_tech else 'ABIB Media'
        if self.whatsapp_message.strip():
            message = self.whatsapp_message.strip()
        else:
            message = (
                f"Hello {division}, I saw your {self.title} work in the gallery "
                f"and would like to inquire about your services."
            )
        from .whatsapp import build_whatsapp_url
        route = 'tech' if is_tech else 'media'
        return build_whatsapp_url(message, route=route)


class MediaPricingGroup(models.Model):
    tab = models.CharField(max_length=20, choices=PRICING_TAB_CHOICES, default='wedding')
    title = models.CharField(max_length=200)
    header_icon = models.CharField(
        max_length=50,
        default='bi-tag-fill',
        help_text='Bootstrap icon class, e.g. bi-camera-fill',
    )
    display_style = models.CharField(max_length=10, choices=DISPLAY_STYLE_CHOICES, default='table')
    table_details_header = models.CharField(
        max_length=80,
        default='Includes',
        help_text='Middle column header for table layout',
    )
    footer_note = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['tab', 'order', 'title']
        verbose_name = 'Pricing section'
        verbose_name_plural = 'Pricing sections'

    def __str__(self):
        return f"{self.get_tab_display()} — {self.title}"

    def get_tab_config(self):
        from .pricing_config import PRICING_TABS
        for t in PRICING_TABS:
            if t['slug'] == self.tab:
                return t
        return PRICING_TABS[0]


class MediaPricingItem(models.Model):
    group = models.ForeignKey(
        MediaPricingGroup,
        on_delete=models.CASCADE,
        related_name='items',
    )
    tier_label = models.CharField(
        max_length=50,
        blank=True,
        help_text='Badge label (Ultimate, Corporate, etc.)',
    )
    badge_style = models.CharField(max_length=20, choices=BADGE_STYLE_CHOICES, default='primary')
    title = models.CharField(max_length=200, blank=True, help_text='Card title (cards layout)')
    details = models.TextField(
        blank=True,
        help_text='Table row details OR card subtitle under the title',
    )
    price_amount = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Price in RWF (table rows)',
    )
    price_display = models.CharField(
        max_length=80,
        blank=True,
        help_text='Optional override, e.g. "From 600,000" or "30,000 Rwf / Hour"',
    )
    options_heading = models.CharField(max_length=50, default='Options')
    options_text = models.TextField(
        blank=True,
        help_text='Card bullets: one per line as Title|Price|Description',
    )
    book_button_text = models.CharField(max_length=40, default='Book')
    whatsapp_message = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'price_amount']
        verbose_name = 'Pricing package'
        verbose_name_plural = 'Pricing packages'

    def __str__(self):
        label = self.title or self.tier_label or f'Item #{self.pk}'
        return f"{self.group.title} — {label}"

    def get_badge_class(self):
        return BADGE_STYLE_CLASSES.get(self.badge_style, BADGE_STYLE_CLASSES['primary'])

    def get_price_display(self):
        if self.price_display.strip():
            return self.price_display.strip()
        if self.price_amount is not None:
            return f'{self.price_amount:,}'
        return ''

    def get_card_options(self):
        if not self.options_text.strip():
            return []
        options = []
        for line in self.options_text.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split('|')]
            if len(parts) >= 3:
                options.append({'title': parts[0], 'price': parts[1], 'description': parts[2]})
            elif len(parts) == 2:
                options.append({'title': parts[0], 'price': parts[1], 'description': ''})
            else:
                options.append({'title': parts[0], 'price': '', 'description': ''})
        return options

    def get_whatsapp_url(self):
        if self.whatsapp_message.strip():
            message = self.whatsapp_message.strip()
        else:
            group_title = self.group.title
            if self.group.display_style == 'table' and self.tier_label:
                price_part = self.get_price_display()
                message = (
                    f"Hello ABIB Media, I am interested in booking the {self.tier_label} "
                    f"{group_title} package ({price_part} Rwf)."
                )
            else:
                name = self.title or group_title
                message = f"Hello ABIB Media, I am interested in booking a {name} package."
        from .whatsapp import build_whatsapp_url
        return build_whatsapp_url(message, route='media')


class CompanyDivision(models.Model):
    title = models.CharField(max_length=120)
    subtitle = models.CharField(max_length=255, help_text='Short line under the division name')
    badge_label = models.CharField(max_length=50, default='Division', blank=True)
    link_type = models.CharField(max_length=30, choices=DIVISION_LINK_CHOICES, default='stationery')
    custom_url = models.CharField(
        max_length=500,
        blank=True,
        help_text='Used when link type is Custom URL (e.g. /stationery/ or https://...)',
    )
    image = models.ImageField(upload_to='divisions/', null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, null=True)
    order = models.IntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Company division'
        verbose_name_plural = 'Company divisions'

    def __str__(self):
        return self.title

    def get_image_url(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return '/static/images/placeholder.png'

    def get_link_href(self):
        if self.link_type == 'custom' and self.custom_url.strip():
            url = self.custom_url.strip()
            if url.startswith('/') or url.startswith('http'):
                return url
            return f'/{url}'
        url_name = DIVISION_LINK_URL_NAMES.get(self.link_type)
        if url_name:
            return reverse(url_name)
        return reverse('home')


class WhatsAppEndpoint(models.Model):
    ROUTE_CHOICES = [
        ('supplies', 'Shop / Supplies'),
        ('media', 'Media'),
        ('tech', 'Tech / IT'),
    ]

    route = models.CharField(max_length=20, choices=ROUTE_CHOICES, unique=True)
    whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        default='',
        help_text='Leave blank to use the global default WhatsApp number.',
    )
    is_active = models.BooleanField(
        default=True,
        help_text='When disabled, this division uses the global default.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['route']
        verbose_name = 'WhatsApp endpoint'
        verbose_name_plural = 'WhatsApp endpoints'

    def __str__(self):
        return self.get_route_display()

    def get_effective_number(self):
        from .whatsapp import resolve_whatsapp_number
        return resolve_whatsapp_number(self.route)


class SiteSettings(models.Model):
    """Singleton site-wide content (pk=1)."""

    # Homepage hero
    hero_badge = models.CharField(max_length=120, default='WELCOME TO ABIB LTD')
    hero_title = models.CharField(max_length=200, default='Your Digital & Creative')
    hero_title_highlight = models.CharField(max_length=120, default='Service Hub')
    hero_subtitle = models.TextField(blank=True, default='')
    hero_bg_image = models.ImageField(upload_to='site/hero/', null=True, blank=True)
    hero_bg_image_url = models.URLField(max_length=500, blank=True, default='')
    hero_btn1_label = models.CharField(max_length=60, default='Office Supplies')
    hero_btn1_link_type = models.CharField(max_length=30, choices=SITE_LINK_CHOICES, default='stationery')
    hero_btn1_custom_url = models.CharField(max_length=500, blank=True, default='')
    hero_btn2_label = models.CharField(max_length=60, default='Media Services')
    hero_btn2_link_type = models.CharField(max_length=30, choices=SITE_LINK_CHOICES, default='media')
    hero_btn2_custom_url = models.CharField(max_length=500, blank=True, default='')
    hero_btn3_label = models.CharField(max_length=60, default='IT Support')
    hero_btn3_link_type = models.CharField(max_length=30, choices=SITE_LINK_CHOICES, default='tech')
    hero_btn3_custom_url = models.CharField(max_length=500, blank=True, default='')

    # Homepage bottom CTA
    home_cta_title = models.CharField(max_length=200, default='Ready to Transform Your Workflow?')
    home_cta_subtitle = models.TextField(blank=True, default='')
    home_cta_button_label = models.CharField(max_length=80, default='Get in Touch Today')
    home_cta_link_type = models.CharField(max_length=30, choices=SITE_LINK_CHOICES, default='contact')
    home_cta_custom_url = models.CharField(max_length=500, blank=True, default='')

    # About page
    about_page_title = models.CharField(max_length=200, default='About ABIB Ltd')
    about_page_subtitle = models.CharField(max_length=255, blank=True, default='')
    mission_text = models.TextField(blank=True, default='')
    vision_text = models.TextField(blank=True, default='')
    values_text = models.TextField(
        blank=True,
        default='',
        help_text='One company value per line. Optional “Title — description” format is supported.',
    )
    about_image = models.ImageField(upload_to='site/about/', null=True, blank=True)
    about_image_url = models.URLField(max_length=500, blank=True, default='')

    # Tech / IT Support page
    tech_page_title = models.CharField(max_length=200, default='IT Support & Digital Skills')
    tech_page_subtitle = models.CharField(max_length=255, blank=True, default='')
    tech_section_title = models.CharField(max_length=200, default='Empowering Your Digital Workflow')
    tech_section_text = models.TextField(blank=True, default='')
    tech_features_text = models.TextField(
        blank=True,
        default='',
        help_text='One checklist item per line on the Tech page.',
    )
    tech_cta_label = models.CharField(max_length=80, default='Request IT Support')
    tech_cta_message = models.TextField(
        blank=True,
        default='Hello ABIB Tech, I would like to request IT support.',
        help_text='Pre-filled WhatsApp message when visitors click the Tech CTA.',
    )
    tech_card1_title = models.CharField(max_length=120, default='Computer Repair & Maintenance')
    tech_card1_icon = models.CharField(max_length=50, default='bi-pc-display')
    tech_card2_title = models.CharField(max_length=120, default='OS & Software Installation')
    tech_card2_icon = models.CharField(max_length=50, default='bi-windows')
    tech_card3_title = models.CharField(max_length=120, default='Security & Optimization')
    tech_card3_icon = models.CharField(max_length=50, default='bi-gear-wide-connected')
    tech_card4_title = models.CharField(max_length=120, default='IT Support & Training')
    tech_card4_icon = models.CharField(max_length=50, default='bi-headset')

    # Homepage — Our Advantage
    advantage_eyebrow = models.CharField(max_length=80, default='Our Advantage')
    advantage_title = models.CharField(max_length=200, default='')
    advantage_lead = models.TextField(blank=True, default='')
    advantage_image = models.ImageField(upload_to='site/advantage/', null=True, blank=True)
    advantage_image_url = models.URLField(max_length=500, blank=True, default='')
    advantage_item1_title = models.CharField(max_length=120, default='')
    advantage_item1_text = models.TextField(blank=True, default='')
    advantage_item1_icon = models.CharField(max_length=50, default='bi-box-seam')
    advantage_item2_title = models.CharField(max_length=120, default='')
    advantage_item2_text = models.TextField(blank=True, default='')
    advantage_item2_icon = models.CharField(max_length=50, default='bi-laptop')
    advantage_item3_title = models.CharField(max_length=120, default='')
    advantage_item3_text = models.TextField(blank=True, default='')
    advantage_item3_icon = models.CharField(max_length=50, default='bi-mortarboard')

    # Contact page & company details
    contact_page_title = models.CharField(max_length=200, default='Get in Touch')
    contact_page_subtitle = models.TextField(blank=True, default='')
    contact_location = models.CharField(max_length=255, default='Kigali, Rwanda')
    contact_phone_display = models.CharField(max_length=80, default='+250 783 558 316')
    contact_whatsapp = models.CharField(
        max_length=20,
        default='250783558316',
        help_text='Digits only, no + (used for wa.me links)',
    )
    contact_email = models.EmailField(default='abibltd10@gmail.com')
    contact_hours_weekdays_label = models.CharField(max_length=40, default='Mon - Fri:')
    contact_hours_weekdays = models.CharField(max_length=80, default='7:00 AM - 9:00 PM')
    contact_hours_saturday_label = models.CharField(max_length=40, default='Saturday:')
    contact_hours_saturday = models.CharField(max_length=80, default='8:00 AM - 5:00 PM')
    contact_hours_sunday_label = models.CharField(max_length=40, default='Sunday:')
    contact_hours_sunday = models.CharField(max_length=80, default='Appointment Only')
    contact_map_note = models.CharField(max_length=255, default='Find us at Kigali City Center')
    company_legal_name = models.CharField(max_length=120, default='ABIB Ltd')
    company_address = models.CharField(max_length=255, default='')
    company_tin = models.CharField(max_length=50, blank=True, default='')
    quotation_payment_accounts = models.TextField(
        blank=True,
        default=(
            'Bank of Kigali Account No: 100099262782\n'
            'Equity Bank Account No: 4002101314271\n'
            'MOMO PAY Account No: 082138'
        ),
        help_text='One bank account or payment method per line.',
    )
    quotation_terms = models.TextField(
        blank=True,
        default=(
            'This quotation is valid for 7 days from the issue date.\n'
            'Prices are subject to product availability.\n'
            'Delivery charges, where applicable, are calculated separately.\n'
            'Final prices may be adjusted after confirmation and mutual agreement.\n'
            'This quotation does not constitute a tax invoice or proof of payment.'
        ),
        help_text='One quotation term per line.',
    )
    quotation_prepared_by = models.CharField(max_length=120, default='NISHIMWE Tito')
    quotation_prepared_title = models.CharField(max_length=120, default='Operations Manager')

    # Social media (full URLs; leave blank to hide)
    social_facebook_url = models.URLField(max_length=500, blank=True, default='')
    social_instagram_url = models.URLField(max_length=500, blank=True, default='')
    social_youtube_url = models.URLField(max_length=500, blank=True, default='')
    social_twitter_url = models.URLField(
        max_length=500,
        blank=True,
        default='',
        help_text='X (Twitter) profile URL',
    )
    social_linkedin_url = models.URLField(max_length=500, blank=True, default='')
    social_tiktok_url = models.URLField(max_length=500, blank=True, default='')

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site settings'
        verbose_name_plural = 'Site settings'

    def __str__(self):
        return 'Site settings'

    @classmethod
    def load(cls):
        from .site_settings_defaults import SITE_SETTINGS_DEFAULTS
        obj, created = cls.objects.get_or_create(pk=1, defaults=SITE_SETTINGS_DEFAULTS)
        return obj

    def _resolve_link(self, link_type, custom_url):
        if link_type == 'custom' and custom_url.strip():
            url = custom_url.strip()
            if url.startswith('/') or url.startswith('http'):
                return url
            return f'/{url}'
        url_name = SITE_LINK_URL_NAMES.get(link_type)
        if url_name:
            return reverse(url_name)
        return reverse('home')

    def get_hero_bg_url(self):
        if self.hero_bg_image:
            return self.hero_bg_image.url
        if self.hero_bg_image_url.strip():
            return self.hero_bg_image_url.strip()
        from .site_settings_defaults import DEFAULT_HERO_BG_URL
        return DEFAULT_HERO_BG_URL

    def get_about_image_url(self):
        if self.about_image:
            return self.about_image.url
        if self.about_image_url.strip():
            return self.about_image_url.strip()
        from .site_settings_defaults import DEFAULT_ABOUT_IMAGE_URL
        return DEFAULT_ABOUT_IMAGE_URL

    def get_advantage_image_url(self):
        if self.advantage_image:
            return self.advantage_image.url
        if self.advantage_image_url.strip():
            return self.advantage_image_url.strip()
        from .site_settings_defaults import DEFAULT_ADVANTAGE_IMAGE_URL
        return DEFAULT_ADVANTAGE_IMAGE_URL

    def get_hero_buttons(self):
        buttons = []
        for i in range(1, 4):
            label = getattr(self, f'hero_btn{i}_label', '').strip()
            if not label:
                continue
            link_type = getattr(self, f'hero_btn{i}_link_type', 'home')
            custom = getattr(self, f'hero_btn{i}_custom_url', '')
            buttons.append({
                'label': label,
                'href': self._resolve_link(link_type, custom),
                'primary': i == 1,
            })
        return buttons

    def get_home_cta_href(self):
        return self._resolve_link(self.home_cta_link_type, self.home_cta_custom_url)

    def get_advantage_items(self):
        items = []
        for i in range(1, 4):
            title = getattr(self, f'advantage_item{i}_title', '').strip()
            text = getattr(self, f'advantage_item{i}_text', '').strip()
            icon = (getattr(self, f'advantage_item{i}_icon', '') or '').strip() or 'bi-star'
            if title or text:
                items.append({
                    'title': title,
                    'text': text,
                    'icon': icon,
                    'icon_class': self._icon_class(icon),
                })
        return items

    @staticmethod
    def _icon_class(icon):
        """Normalize Bootstrap Icons / Font Awesome class names for templates."""
        raw = (icon or '').strip() or 'bi-star'
        aliases = {
            'graduation-cap': 'bi-mortarboard',
            'fa-graduation-cap': 'bi-mortarboard',
            'mortarboard': 'bi-mortarboard',
            'training': 'bi-mortarboard',
            'people': 'bi-people',
            'person': 'bi-person',
            'laptop': 'bi-laptop',
            'pc-display': 'bi-pc-display',
            'shield-check': 'bi-shield-check',
            'headset': 'bi-headset',
            'windows': 'bi-windows',
            'gear': 'bi-gear',
            'briefcase': 'bi-briefcase',
            'lightbulb': 'bi-lightbulb',
            'tools': 'bi-tools',
            'wrench': 'bi-wrench',
            'chat': 'bi-chat-dots',
        }
        icon = aliases.get(raw, aliases.get(raw.lower(), raw))

        if icon.startswith(('fa-solid ', 'fa-regular ', 'fa-brands ', 'bi ')):
            return icon
        if icon.startswith('bi-'):
            return f'bi {icon}'
        if icon.startswith('fa-'):
            return f'fa-solid {icon}'
        if icon.startswith('fa '):
            return icon
        # Bare name → Bootstrap Icons (bi-{name})
        return f'bi bi-{icon}'

    def get_value_items(self):
        """Parse values_text into structured items (one per line).

        Supports either a plain title or “Title — description” / “Title: description”.
        """
        items = []
        for raw in (self.values_text or '').splitlines():
            line = raw.strip()
            if not line:
                continue
            title, text = line, ''
            for separator in (' — ', ' – ', ' - ', ': '):
                if separator in line:
                    left, right = line.split(separator, 1)
                    if left.strip():
                        title, text = left.strip(), right.strip()
                        break
            items.append({'title': title, 'text': text})
        return items

    def get_tech_feature_items(self):
        """Checklist lines for the Tech page."""
        return [
            line.strip()
            for line in (self.tech_features_text or '').splitlines()
            if line.strip()
        ]

    def get_tech_service_cards(self):
        """Service cards shown on the Tech page grid."""
        cards = []
        for i in range(1, 5):
            title = getattr(self, f'tech_card{i}_title', '').strip()
            icon = (getattr(self, f'tech_card{i}_icon', '') or '').strip() or 'bi-laptop'
            if title:
                cards.append({
                    'title': title,
                    'icon': icon,
                    'icon_class': self._icon_class(icon),
                })
        return cards

    def get_tech_cta_whatsapp_url(self):
        from .whatsapp import build_whatsapp_url
        message = (self.tech_cta_message or '').strip() or (
            'Hello ABIB Tech, I would like to request IT support.'
        )
        return build_whatsapp_url(message, route='tech')

    def get_social_links(self):
        """Active social profiles for footer and contact page."""
        platforms = [
            ('social_facebook_url', 'bi-facebook', 'Facebook'),
            ('social_instagram_url', 'bi-instagram', 'Instagram'),
            ('social_youtube_url', 'bi-youtube', 'YouTube'),
            ('social_twitter_url', 'bi-twitter-x', 'X (Twitter)'),
            ('social_linkedin_url', 'bi-linkedin', 'LinkedIn'),
            ('social_tiktok_url', 'bi-tiktok', 'TikTok'),
        ]
        links = []
        for field, icon, label in platforms:
            url = (getattr(self, field, '') or '').strip()
            if url:
                links.append({'url': url, 'icon': icon, 'label': label})
        if self.contact_whatsapp:
            links.append({
                'url': f'https://wa.me/{self.contact_whatsapp}',
                'icon': 'bi-whatsapp',
                'label': 'WhatsApp',
            })
        return links

    def as_company_dict(self):
        return {
            'legal_name': self.company_legal_name,
            'phone': self.contact_phone_display,
            'tin': self.company_tin,
            'email': self.contact_email,
            'address': self.company_address,
            'whatsapp': self.contact_whatsapp,
            'payments': self._nonempty_lines(self.quotation_payment_accounts),
            'terms': self._nonempty_lines(self.quotation_terms),
            'prepared_by': self.quotation_prepared_by,
            'prepared_title': self.quotation_prepared_title,
        }

    @staticmethod
    def _nonempty_lines(value):
        return [line.strip() for line in (value or '').splitlines() if line.strip()]


class ContactMessage(models.Model):
    SUBJECT_CHOICES = [
        ('stationery', 'Stationery Inquiry'),
        ('media', 'Media Booking'),
        ('it_training', 'IT Training'),
        ('bulk_quote', 'Bulk Order Quote'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('new', 'New'),
        ('read', 'Read'),
        ('responded', 'Responded'),
    ]
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=30, blank=True, default='')
    subject = models.CharField(max_length=30, choices=SUBJECT_CHOICES, default='other')
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact message'
        verbose_name_plural = 'Contact messages'

    def __str__(self):
        return f"Contact from {self.name} — {self.get_subject_display()}"


class Customer(models.Model):
    name = models.CharField(max_length=100)
    tin = models.CharField(max_length=50, blank=True, default='')
    whatsapp_number = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True, default='')
    address = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.whatsapp_number})"


class Quotation(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending'),
        ('negotiating', 'Negotiating'),
        ('approved', 'Approved'),
        ('converted', 'Converted to Invoice'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quotations',
    )
    quote_number = models.CharField(max_length=30, unique=True, null=True, blank=True, editable=False)
    # Customer details are intentionally snapshotted for historical quotation accuracy.
    name = models.CharField(max_length=100)
    client_tin = models.CharField(max_length=50, blank=True, default='', help_text="Client TIN for quotation")
    whatsapp_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        needs_number = not self.quote_number
        super().save(*args, **kwargs)
        if needs_number:
            self.quote_number = f'ABIB-Q-{self.created_at.year}-{self.pk:05d}'
            type(self).objects.filter(pk=self.pk).update(quote_number=self.quote_number)

    @property
    def total_amount(self):
        """Always calculate from immutable quotation-item price snapshots."""
        return sum(item.price * item.quantity for item in self.items.all())

    def __str__(self):
        return f"{self.quote_number or f'Quote #{self.pk}'} by {self.name}"

class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(StationeryProduct, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=200)
    packaging_detail = models.CharField(max_length=255, blank=True, default='')
    unit_type = models.CharField(max_length=20, choices=UNIT_TYPE_CHOICES, default='piece')
    unit_label = models.CharField(max_length=50, blank=True, default='')
    price = models.IntegerField(help_text="Unity price in RWF at time of quote")
    quantity = models.PositiveIntegerField(default=1)

    @property
    def line_total(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.quantity} x {self.product_name} in {self.quotation.quote_number}"
