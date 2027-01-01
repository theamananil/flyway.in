from django.contrib import admin
from .models import (
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    CustomerEnquiry,
    EnquiryNote,
    AuditLog,
    Notification,
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__username', 'recipient__email')
    readonly_fields = ('created_at', 'read_at')
    ordering = ('-created_at',)


class EnquiryNoteInline(admin.TabularInline):
    model = EnquiryNote
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(CustomerEnquiry)
class CustomerEnquiryAdmin(admin.ModelAdmin):
    list_display = (
        'enquiry_number',
        'full_name',
        'email',
        'phone',
        'enquiry_type',
        'related_service',
        'priority',
        'status',
        'assigned_employee',
        'created_at'
    )
    list_filter = ('status', 'priority', 'enquiry_type', 'target_department', 'created_at')
    search_fields = ('enquiry_number', 'full_name', 'email', 'phone', 'company_name', 'subject', 'message')
    readonly_fields = ('enquiry_number', 'created_at', 'updated_at', 'ip_address', 'source_url')
    inlines = [EnquiryNoteInline]
    ordering = ('-created_at',)


@admin.register(EnquiryNote)
class EnquiryNoteAdmin(admin.ModelAdmin):
    list_display = ('enquiry', 'author', 'status_at_time', 'created_at')
    list_filter = ('status_at_time', 'created_at')
    search_fields = ('enquiry__enquiry_number', 'note', 'author__username')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'manager', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code', 'description')
    ordering = ('name',)


@admin.register(SubDepartment)
class SubDepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'code', 'is_active', 'created_at')
    list_filter = ('department', 'is_active')
    search_fields = ('name', 'code', 'description')
    ordering = ('department', 'name')


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'sub_department', 'leader', 'is_active', 'created_at')
    list_filter = ('department', 'is_active')
    search_fields = ('name', 'department__name')
    ordering = ('department', 'name')


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'employee_id',
        'role',
        'job_title',
        'job_function',
        'department',
        'sub_department',
        'team',
        'employment_status',
        'availability_status',
        'is_active'
    )
    list_filter = ('role', 'department', 'employment_status', 'availability_status', 'is_active')
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'employee_id',
        'job_title',
        'job_function',
        'skills'
    )
    ordering = ('user__first_name', 'user__last_name')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'target_model', 'target_id', 'ip_address')
    list_filter = ('action', 'created_at')
    search_fields = ('action', 'target_model', 'target_id', 'description', 'user__username')
    readonly_fields = (
        'user',
        'action',
        'target_model',
        'target_id',
        'description',
        'previous_value',
        'new_value',
        'reason',
        'ip_address',
        'created_at'
    )
    ordering = ('-created_at',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
