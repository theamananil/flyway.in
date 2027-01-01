from django.contrib import admin
from django.utils.html import format_html
from .models import Career, JobApplication, PartnerEnquiry, TeamMember


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'department', 'is_leadership', 'is_active', 'sort_order', 'image_preview')
    list_filter = ('department', 'is_leadership', 'is_active')
    search_fields = ('name', 'role', 'department')
    ordering = ('sort_order', 'name')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'role', 'department', 'bio')
        }),
        ('Media & Links', {
            'fields': ('image', 'linkedin_url', 'twitter_url', 'email')
        }),
        ('Status & Ordering', {
            'fields': ('is_leadership', 'is_active', 'sort_order')
        }),
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:4px;" />', obj.image.url)
        return '—'
    image_preview.short_description = 'Preview'


@admin.register(Career)
class CareerAdmin(admin.ModelAdmin):
    list_display = ('title', 'department', 'location', 'employment_type', 'salary_range', 'application_deadline', 'is_active', 'sort_order')
    list_filter = ('department', 'employment_type', 'is_active')
    search_fields = ('title', 'department', 'location', 'skills')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ('sort_order', 'title')
    fieldsets = (
        ('Job Overview', {
            'fields': ('title', 'slug', 'department', 'sub_department', 'location', 'employment_type', 'experience', 'salary_range', 'application_deadline')
        }),
        ('Description & Requirements', {
            'fields': ('description', 'requirements', 'skills')
        }),
        ('Status & Ordering', {
            'fields': ('is_active', 'sort_order')
        }),
    )


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'job_title', 'department', 'email', 'status', 'candidate_rating', 'interview_date', 'created_at')
    list_filter = ('status', 'candidate_rating', 'department', 'created_at')
    search_fields = ('full_name', 'email', 'job_title', 'current_role', 'message')
    readonly_fields = ('created_at', 'updated_at', 'career')
    ordering = ('-created_at',)
    fieldsets = (
        ('Applicant Information', {
            'fields': ('full_name', 'email', 'phone', 'current_role', 'experience', 'website', 'linkedin', 'twitter')
        }),
        ('Applied Position', {
            'fields': ('job_title', 'department', 'location', 'career')
        }),
        ('Application Details & Resume', {
            'fields': ('message', 'resume')
        }),
        ('HR Evaluation & Review', {
            'fields': ('status', 'candidate_rating', 'reviewed_by', 'interview_date', 'internal_notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(PartnerEnquiry)
class PartnerEnquiryAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'contact_name', 'email', 'partnership_type', 'status', 'priority', 'created_at')
    list_filter = ('status', 'priority', 'partnership_type', 'created_at')
    search_fields = ('company_name', 'contact_name', 'email', 'industry', 'message')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    fieldsets = (
        ('Company Information', {
            'fields': ('company_name', 'company_website', 'industry', 'country_city')
        }),
        ('Contact Person', {
            'fields': ('contact_name', 'designation', 'email', 'phone')
        }),
        ('Proposal Details', {
            'fields': ('partnership_type', 'message')
        }),
        ('Workflow & Internal Handling', {
            'fields': ('status', 'priority', 'internal_notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
