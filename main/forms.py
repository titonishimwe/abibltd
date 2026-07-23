from django import forms

from .models import (
    StationeryCategory,
    StationeryProduct,
    GalleryItem,
    MediaPricingGroup,
    MediaPricingItem,
    ContactMessage,
    CompanyDivision,
    SiteSettings,
)
from .contact_messages import CONTACT_SUBJECT_CHOICES, normalize_phone
from .division_links import DIVISION_LINK_CHOICES, SITE_LINK_CHOICES

from .stationery_units import UNIT_TYPE_CHOICES

from .gallery_categories import GALLERY_CATEGORY_CHOICES

from .pricing_config import PRICING_TAB_CHOICES, DISPLAY_STYLE_CHOICES, BADGE_STYLE_CHOICES


class StationeryCategoryForm(forms.ModelForm):
    class Meta:
        model = StationeryCategory
        fields = ['name', 'icon', 'description', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 100}),
            'icon': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. bi-journal-text',
            }),
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Short line for the catalog sidebar',
            }),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    def clean_name(self):
        name = (self.cleaned_data.get('name') or '').strip()
        if not name:
            raise forms.ValidationError('Category name is required.')
        qs = StationeryCategory.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A category with this name already exists.')
        return name


class StationeryProductForm(forms.ModelForm):

    class Meta:

        model = StationeryProduct

        fields = [

            'category',

            'name',

            'short_description',

            'description',

            'price',

            'cost_price',

            'stock_quantity',

            'unit_type',

            'whatsapp_number',

            'image',

            'image_url',

            'is_available',

        ]

        widgets = {

            'category': forms.Select(attrs={'class': 'form-select'}),

            'name': forms.TextInput(attrs={'class': 'form-control'}),

            'short_description': forms.TextInput(attrs={

                'class': 'form-control',

                'placeholder': 'e.g. 96 Pages, Ruled / 500 Sheets',

            }),

            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),

            'price': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'cost_price': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'stock_quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'unit_type': forms.Select(attrs={'class': 'form-select'}),

            'whatsapp_number': forms.TextInput(attrs={

                'class': 'form-control',

                'placeholder': '250783558316',

                'inputmode': 'tel',

            }),

            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),

            'image_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),

            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

        }



    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['unit_type'].choices = UNIT_TYPE_CHOICES

        self.fields['cost_price'].required = False

        self.fields['stock_quantity'].required = False

        self.fields['whatsapp_number'].required = False

        self.fields['short_description'].help_text = (

            'Packaging or specs shown under the product name on the quotation (not the Unit column).'

        )

    def clean_cost_price(self):

        value = self.cleaned_data.get('cost_price')

        return 0 if value in (None, '') else value

    def clean_stock_quantity(self):

        value = self.cleaned_data.get('stock_quantity')

        return 0 if value in (None, '') else value

    def clean_whatsapp_number(self):

        from .contact_messages import normalize_phone

        return normalize_phone(self.cleaned_data.get('whatsapp_number') or '')

    def clean_price(self):

        price = self.cleaned_data.get('price')

        if price is not None and price < 0:

            raise forms.ValidationError('Price cannot be negative.')

        return price





class GalleryItemForm(forms.ModelForm):

    class Meta:

        model = GalleryItem

        fields = [

            'title',

            'category',

            'badge_label',

            'description',

            'image',

            'image_url',

            'whatsapp_message',

            'is_published',

            'order',

        ]

        widgets = {

            'title': forms.TextInput(attrs={'class': 'form-control'}),

            'category': forms.Select(attrs={'class': 'form-select'}),

            'badge_label': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional, e.g. IT Services'}),

            'description': forms.TextInput(attrs={'class': 'form-control'}),

            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),

            'image_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),

            'whatsapp_message': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),

            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

        }



    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['category'].choices = GALLERY_CATEGORY_CHOICES

        self.fields['image'].required = False

        self.fields['image_url'].required = False



    def clean(self):

        cleaned = super().clean()

        if not cleaned.get('image') and not cleaned.get('image_url'):

            if not self.instance.pk or not self.instance.image:

                raise forms.ValidationError('Upload an image or provide an image URL.')

        return cleaned





class MediaPricingGroupForm(forms.ModelForm):

    class Meta:

        model = MediaPricingGroup

        fields = [

            'tab',

            'title',

            'header_icon',

            'display_style',

            'table_details_header',

            'footer_note',

            'order',

            'is_published',

        ]

        widgets = {

            'tab': forms.Select(attrs={'class': 'form-select'}),

            'title': forms.TextInput(attrs={'class': 'form-control'}),

            'header_icon': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'bi-camera-fill'}),

            'display_style': forms.Select(attrs={'class': 'form-select'}),

            'table_details_header': forms.TextInput(attrs={'class': 'form-control'}),

            'footer_note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),

            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

        }



    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['tab'].choices = PRICING_TAB_CHOICES





class MediaPricingItemForm(forms.ModelForm):

    class Meta:

        model = MediaPricingItem

        fields = [

            'group',

            'tier_label',

            'badge_style',

            'title',

            'details',

            'price_amount',

            'price_display',

            'options_heading',

            'options_text',

            'book_button_text',

            'whatsapp_message',

            'order',

            'is_published',

        ]

        widgets = {

            'group': forms.Select(attrs={'class': 'form-select'}),

            'tier_label': forms.TextInput(attrs={'class': 'form-control'}),

            'badge_style': forms.Select(attrs={'class': 'form-select'}),

            'title': forms.TextInput(attrs={'class': 'form-control'}),

            'details': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),

            'price_amount': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'price_display': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional, e.g. From 600,000'}),

            'options_heading': forms.TextInput(attrs={'class': 'form-control'}),

            'options_text': forms.Textarea(attrs={

                'class': 'form-control',

                'rows': 5,

                'placeholder': 'Half-Day (4 hrs)|120,000 Rwf|Photos + 1 Videographer...',

            }),

            'book_button_text': forms.TextInput(attrs={'class': 'form-control'}),

            'whatsapp_message': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),

            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),

            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

        }



    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['group'].queryset = MediaPricingGroup.objects.order_by('tab', 'order', 'title')

        self.fields['badge_style'].choices = BADGE_STYLE_CHOICES

        self.fields['price_amount'].required = False



    def clean(self):

        cleaned = super().clean()

        group = cleaned.get('group')

        if not group:

            return cleaned

        if group.display_style == 'table':

            if not cleaned.get('tier_label') and not cleaned.get('price_amount') and not cleaned.get('price_display'):

                raise forms.ValidationError(

                    'Table packages need a tier label and a price (amount or display text).'

                )

        elif group.display_style == 'cards':

            if not cleaned.get('title'):

                raise forms.ValidationError('Card packages need a title.')

        return cleaned


class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control rounded-3',
                'placeholder': 'Enter your name',
                'autocomplete': 'name',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control rounded-3',
                'placeholder': 'Enter your email',
                'autocomplete': 'email',
            }),
            'phone': forms.TelInput(attrs={
                'class': 'form-control rounded-3',
                'placeholder': '+250 7XX XXX XXX',
                'autocomplete': 'tel',
            }),
            'subject': forms.Select(attrs={'class': 'form-select rounded-3'}),
            'message': forms.Textarea(attrs={
                'class': 'form-control rounded-3',
                'rows': 5,
                'placeholder': 'How can we help you?',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subject'].choices = CONTACT_SUBJECT_CHOICES
        self.fields['email'].required = False
        self.fields['phone'].required = False

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone:
            return normalize_phone(phone) or phone
        return ''

    def clean_message(self):
        message = (self.cleaned_data.get('message') or '').strip()
        if len(message) < 10:
            raise forms.ValidationError('Please enter at least 10 characters in your message.')
        return message


class CompanyDivisionForm(forms.ModelForm):
    class Meta:
        model = CompanyDivision
        fields = [
            'title',
            'subtitle',
            'badge_label',
            'link_type',
            'custom_url',
            'image',
            'image_url',
            'order',
            'is_published',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'subtitle': forms.TextInput(attrs={'class': 'form-control'}),
            'badge_label': forms.TextInput(attrs={'class': 'form-control'}),
            'link_type': forms.Select(attrs={'class': 'form-select'}),
            'custom_url': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '/page/ or https://...'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'image_url': forms.URLInput(attrs={'class': 'form-control'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['link_type'].choices = DIVISION_LINK_CHOICES
        self.fields['image'].required = False
        self.fields['image_url'].required = False

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('link_type') == 'custom' and not cleaned.get('custom_url', '').strip():
            raise forms.ValidationError('Enter a custom URL when link type is Custom URL.')
        if not cleaned.get('image') and not cleaned.get('image_url'):
            if not self.instance.pk or not self.instance.image:
                raise forms.ValidationError('Upload an image or provide an image URL.')
        return cleaned


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        exclude = ('updated_at',)
        widgets = {
            'hero_subtitle': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'home_cta_subtitle': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'mission_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'vision_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'values_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Integrity — We work honestly...\nExcellence — We deliver quality...',
            }),
            'tech_section_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'tech_features_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Computer repair & Maintenance\nOS & Software Installation',
            }),
            'tech_cta_message': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'advantage_lead': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'advantage_item1_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'advantage_item2_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'advantage_item3_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'contact_page_subtitle': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'quotation_payment_accounts': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'quotation_terms': forms.Textarea(attrs={'class': 'form-control', 'rows': 7}),
            'hero_bg_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'about_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'advantage_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        link_fields = [
            'hero_btn1_link_type', 'hero_btn2_link_type', 'hero_btn3_link_type',
            'home_cta_link_type',
        ]
        for name in link_fields:
            self.fields[name].choices = SITE_LINK_CHOICES
        for name, field in self.fields.items():
            if name not in self.Meta.widgets and field.widget.__class__.__name__ != 'CheckboxInput':
                if 'widget' not in str(type(field.widget)) or True:
                    existing = field.widget.attrs.get('class', '')
                    if isinstance(field.widget, forms.Select):
                        field.widget.attrs['class'] = f'form-select {existing}'.strip()
                    elif not isinstance(field.widget, (forms.Textarea, forms.ClearableFileInput)):
                        field.widget.attrs['class'] = f'form-control {existing}'.strip()

    def clean_contact_whatsapp(self):
        raw = (self.cleaned_data.get('contact_whatsapp') or '').strip()
        digits = normalize_phone(raw)
        if len(digits) < 9:
            raise forms.ValidationError('Enter a valid WhatsApp number (digits only, e.g. 250783558316).')
        return digits

    def clean(self):
        cleaned = super().clean()
        icon_fields = [
            'advantage_item1_icon', 'advantage_item2_icon', 'advantage_item3_icon',
            'tech_card1_icon', 'tech_card2_icon', 'tech_card3_icon', 'tech_card4_icon',
        ]
        for name in icon_fields:
            if name not in cleaned:
                continue
            raw = (cleaned.get(name) or '').strip()
            if not raw:
                continue
            # Store a canonical short token (bi-... / fa-...) after alias resolution
            normalized = SiteSettings._icon_class(raw)
            if normalized.startswith('bi '):
                cleaned[name] = normalized[3:]
            elif normalized.startswith('fa-solid '):
                cleaned[name] = normalized.replace('fa-solid ', '', 1)
            else:
                cleaned[name] = raw
        return cleaned

