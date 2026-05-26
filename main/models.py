from django.db import models
from django.utils.text import slugify
from .stationery_units import UNIT_TYPE_CHOICES, infer_unit_type, unit_label_for_type
from .gallery_categories import GALLERY_CATEGORY_CHOICES, GALLERY_BADGE_CLASSES, COMPANY_WHATSAPP
from .pricing_config import (
    PRICING_TAB_CHOICES,
    DISPLAY_STYLE_CHOICES,
    BADGE_STYLE_CHOICES,
    BADGE_STYLE_CLASSES,
    COMPANY_WHATSAPP as PRICING_WHATSAPP,
)
from .division_links import DIVISION_LINK_CHOICES, DIVISION_LINK_URL_NAMES
from django.urls import reverse
import urllib.parse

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
    unit_type = models.CharField(
        max_length=20,
        choices=UNIT_TYPE_CHOICES,
        default='piece',
        help_text="How this product is sold and priced on the proforma (Unit column)",
    )
    unit = models.CharField(
        max_length=100,
        blank=True,
        help_text="Legacy display label; auto-filled from unit type if left empty",
    )
    image = models.ImageField(upload_to='stationery/', null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, null=True, help_text="External image URL (fallback if file is not uploaded)")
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
        if self.whatsapp_message.strip():
            message = self.whatsapp_message.strip()
        else:
            division = 'ABIB Media'
            if self.category == 'studio-tech' and 'server' in self.title.lower():
                division = 'ABIB Tech'
            message = (
                f"Hello {division}, I saw your {self.title} work in the gallery "
                f"and would like to inquire about your services."
            )
        return f"https://wa.me/{COMPANY_WHATSAPP}?text={urllib.parse.quote(message)}"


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
        return f"https://wa.me/{PRICING_WHATSAPP}?text={urllib.parse.quote(message)}"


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


class Quotation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('responded', 'Responded/Completed'),
        ('cancelled', 'Cancelled'),
    ]
    name = models.CharField(max_length=100)
    client_tin = models.CharField(max_length=50, blank=True, default='', help_text="Client TIN for proforma invoice")
    whatsapp_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Quote Request #{self.id} by {self.name}"

class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(StationeryProduct, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=200)
    packaging_detail = models.CharField(max_length=255, blank=True, default='')
    unit_type = models.CharField(max_length=20, choices=UNIT_TYPE_CHOICES, default='piece')
    unit_label = models.CharField(max_length=50, blank=True, default='')
    price = models.IntegerField(help_text="Unity price in RWF at time of quote")
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.product_name} in Quote #{self.quotation.id}"
