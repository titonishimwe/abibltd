from django.contrib import admin
from .models import (
    StationeryCategory,
    StationeryProduct,
    Customer,
    Quotation,
    QuotationItem,
    GalleryItem,
    MediaPricingGroup,
    MediaPricingItem,
    ContactMessage,
    CompanyDivision,
    WhatsAppEndpoint,
    SiteSettings,
)

@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WhatsAppEndpoint)
class WhatsAppEndpointAdmin(admin.ModelAdmin):
    list_display = ('route', 'whatsapp_number', 'is_active', 'updated_at')
    list_editable = ('whatsapp_number', 'is_active')
    readonly_fields = ('route', 'updated_at')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StationeryCategory)
class StationeryCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'order', 'description')
    list_editable = ('order', 'icon')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)

class MediaPricingItemInline(admin.TabularInline):
    model = MediaPricingItem
    extra = 0
    fields = ('tier_label', 'title', 'price_amount', 'order', 'is_published')


@admin.register(CompanyDivision)
class CompanyDivisionAdmin(admin.ModelAdmin):
    list_display = ('title', 'link_type', 'order', 'is_published', 'created_at')
    list_filter = ('link_type', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title', 'subtitle')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'phone', 'email', 'status', 'created_at')
    list_filter = ('status', 'subject', 'created_at')
    list_editable = ('status',)
    search_fields = ('name', 'email', 'phone', 'message')
    readonly_fields = ('created_at',)


@admin.register(MediaPricingGroup)
class MediaPricingGroupAdmin(admin.ModelAdmin):
    list_display = ('title', 'tab', 'display_style', 'order', 'is_published')
    list_filter = ('tab', 'display_style', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title',)
    inlines = [MediaPricingItemInline]


@admin.register(MediaPricingItem)
class MediaPricingItemAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'group', 'tier_label', 'title', 'price_amount', 'order', 'is_published')
    list_filter = ('group__tab', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title', 'tier_label', 'details')


@admin.register(GalleryItem)
class GalleryItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'badge_label', 'order', 'is_published', 'created_at')
    list_filter = ('category', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title', 'description')
    ordering = ('order', '-created_at')


@admin.register(StationeryProduct)
class StationeryProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'unit_type', 'short_description', 'is_available', 'created_at')
    list_filter = ('category', 'unit_type', 'is_available')
    list_editable = ('price', 'is_available')
    search_fields = ('name', 'short_description', 'description')
    readonly_fields = ('created_at', 'updated_at')

class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'packaging_detail', 'unit_type', 'unit_label', 'price', 'quantity')
    can_delete = False

@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ('quote_number', 'name', 'client_tin', 'whatsapp_number', 'total_amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    search_fields = ('quote_number', 'name', 'whatsapp_number', 'email')
    readonly_fields = ('quote_number', 'created_at', 'total_amount')
    inlines = [QuotationItemInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'whatsapp_number', 'email', 'tin', 'updated_at')
    search_fields = ('name', 'whatsapp_number', 'email', 'tin')
    readonly_fields = ('created_at', 'updated_at')
