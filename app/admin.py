from django.contrib import admin
from .models import ContactEnquiry, NewsletterSubscriber


@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'subject', 'department', 'created_at', 'is_resolved')
    list_filter = ('is_resolved', 'department', 'created_at')
    search_fields = ('full_name', 'email', 'phone', 'subject', 'message')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'country', 'phone', 'is_active', 'created_at')
    list_filter = ('is_active', 'country', 'created_at')
    search_fields = ('full_name', 'email', 'country', 'phone')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
