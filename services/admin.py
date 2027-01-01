from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Destination,
    DestinationCategory,
    DestinationSectionHeader,
    HotelCategory,
    HolidayPackage,
    VisaCountry,
    CharterAircraft,
    CargoServiceOption,
    ServiceEnquiry,
)


@admin.register(HotelCategory)
class HotelCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'discount_badge', 'is_active', 'sort_order', 'image_preview')
    list_filter = ('is_active',)
    list_editable = ('is_active', 'sort_order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;" />', obj.image.url)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(DestinationSectionHeader)
class DestinationSectionHeaderAdmin(admin.ModelAdmin):
    list_display = ('title', 'subtitle', 'is_active')
    list_editable = ('is_active',)


@admin.register(DestinationCategory)
class DestinationCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'sort_order', 'is_active')
    list_editable = ('sort_order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'category', 'price_from', 'rating', 'is_popular', 'is_active', 'sort_order', 'image_preview')
    list_filter = ('category', 'is_popular', 'is_active')
    list_editable = ('is_popular', 'is_active', 'sort_order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'location', 'category')

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;" />', obj.image.url)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(HolidayPackage)
class HolidayPackageAdmin(admin.ModelAdmin):
    list_display = ('title', 'destination', 'duration', 'price', 'discount_price', 'rating', 'badge', 'is_featured', 'is_active', 'image_preview')
    list_filter = ('is_featured', 'is_active', 'rating')
    list_editable = ('is_featured', 'is_active')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title', 'destination__name', 'overview')
    readonly_fields = ('image_preview',)

    def image_preview(self, obj):
        if obj.cover_image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;object-fit:cover;" />', obj.cover_image)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(VisaCountry)
class VisaCountryAdmin(admin.ModelAdmin):
    list_display = ('country_name', 'visa_type', 'processing_time', 'validity', 'fee_from', 'is_popular', 'is_active', 'image_preview')
    list_filter = ('is_popular', 'is_active')
    list_editable = ('is_popular', 'is_active')
    prepopulated_fields = {'slug': ('country_name',)}
    search_fields = ('country_name', 'visa_type', 'description')
    readonly_fields = ('image_preview',)
    fieldsets = (
        ('Country & Visa Details', {
            'fields': ('country_name', 'slug', 'visa_type', 'badge', 'fee_from', 'processing_time', 'validity')
        }),
        ('Cover Image & Visuals', {
            'fields': ('image', 'image_preview')
        }),
        ('Information & Requirements', {
            'fields': ('description', 'requirements')
        }),
        ('Status & Ordering', {
            'fields': ('is_popular', 'is_active', 'sort_order')
        }),
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;object-fit:cover;" />', obj.image.url)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(CharterAircraft)
class CharterAircraftAdmin(admin.ModelAdmin):
    list_display = ('name', 'aircraft_type', 'passenger_capacity', 'speed', 'range_km', 'is_featured', 'is_active', 'image_preview')
    list_filter = ('aircraft_type', 'is_featured', 'is_active')
    list_editable = ('is_featured', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'aircraft_type', 'description')
    readonly_fields = ('image_preview',)

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;object-fit:cover;" />', obj.image.url)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(CargoServiceOption)
class CargoServiceOptionAdmin(admin.ModelAdmin):
    list_display = ('title', 'delivery_speed', 'capacity', 'badge', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    list_editable = ('is_active', 'sort_order')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title', 'description')


@admin.register(ServiceEnquiry)
class ServiceEnquiryAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'service', 'service_category', 'destination', 'travel_date', 'num_travelers', 'email', 'created_at', 'is_resolved')
    list_filter = ('service_category', 'room_type', 'is_resolved', 'created_at', 'travel_date')
    search_fields = ('full_name', 'email', 'phone', 'destination', 'service')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Personal Information', {
            'fields': ('full_name', 'email', 'phone')
        }),
        ('Booking Details', {
            'fields': ('service', 'service_category', 'destination', 'travel_date', 'num_travelers', 'room_type')
        }),
        ('Additional Info', {
            'fields': ('message',)
        }),
        ('Status', {
            'fields': ('is_resolved', 'created_at')
        }),
    )
