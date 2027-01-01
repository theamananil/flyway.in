from django.core.exceptions import PermissionDenied
from datetime import timedelta
from functools import wraps
from django.db import models
from django.db.models import Count, Q
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from .models import (
    Customer,
    VIPTier,
    CustomerEnquiry,
    EnquiryNote,
    CustomerDocument,
    DocumentType,
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    Role,
    AuditLog,
    AssignmentLog,
    Task,
    TaskStatus,
    EnquiryStatus,
    EnquiryPriority,
    EnquiryType,
    TransferRequest,
    TransferRequestStatus,
    Notification,
    NotificationType,
    AvailabilityStatus,
    SystemSetting,
)
from .analytics import (
    calculate_sla_forecast,
    calculate_resolution_speed_and_csat,
    get_employee_kpi_leaderboard,
)
from .bulk_service import (
    import_customers_from_csv,
    import_employees_from_csv,
    generate_sample_customer_csv,
    generate_sample_employee_csv,
)
from .rate_limit import is_rate_limited
from .permissions import (
    is_super_admin,
    is_admin,
    is_department_manager,
    is_team_leader,
    can_view_department,
    can_edit_department,
    can_delete_department,
    can_create_sub_department,
    can_edit_sub_department,
    can_delete_sub_department,
    can_create_team,
    can_edit_team,
    can_delete_team,
    can_create_employee,
    can_view_employee,
    can_edit_employee,
    can_toggle_employee_active,
    can_view_enquiry,
    can_edit_enquiry,
    can_assign_enquiry,
    can_delete_enquiry,
    can_approve_transfers,
    can_view_audit_logs,
    can_export_data,
    can_manage_system_settings,
    require_roles,
    require_admin_access,
    require_manager_access,
)
from app.models import ContactEnquiry, NewsletterSubscriber
from services.models import ServiceEnquiry
from about.models import JobApplication, PartnerEnquiry


def get_user_profile(user):
    """Safely retrieves or initialises an EmployeeProfile for an authenticated user."""
    if not user.is_authenticated:
        return None
    profile, created = EmployeeProfile.objects.get_or_create(
        user=user,
        defaults={
            'role': Role.SUPER_ADMIN if user.is_superuser else (Role.ADMIN if user.is_staff else Role.EMPLOYEE),
            'designation': 'Executive' if user.is_superuser else 'Staff Member',
        }
    )
    return profile


def dashboard_auth_required(view_func):
    """Enforces authentication and active employee status for internal dashboard views."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/dashboard/login/?next={request.path}")
        profile = get_user_profile(request.user)
        if profile and not profile.is_active:
            messages.error(request, "Your account has been deactivated. Please contact your system administrator.")
            logout(request)
            return redirect('dashboard_login')
        request.employee_profile = profile
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# ==============================================================================
# Authentication Views
# ==============================================================================
def dashboard_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard_home')

    raw_next = request.GET.get('next') or request.POST.get('next') or ''
    # Validate the 'next' URL to prevent open redirect attacks.
    # Only allow relative URLs that belong to the same host.
    if raw_next and url_has_allowed_host_and_scheme(
        url=raw_next,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        next_url = raw_next
    else:
        next_url = '/dashboard/'

    if request.method == 'POST':
        # Rate-limit login attempts per IP to mitigate brute-force attacks.
        limited, remaining = is_rate_limited(
            request, action='dashboard_login', max_requests=10, timeout_seconds=300
        )
        if limited:
            messages.error(
                request,
                f"Too many login attempts. Please wait {remaining} seconds before trying again."
            )
            return render(request, 'dashboard/login.html', {'next_url': next_url})

        identifier = (request.POST.get('email', '') or request.POST.get('username', '')).strip()
        password = request.POST.get('password', '').strip()

        # Lookup user by email or username
        user = User.objects.filter(email__iexact=identifier).first()
        if not user:
            user = User.objects.filter(username__iexact=identifier).first()

        auth_username = user.username if user else identifier
        authenticated_user = authenticate(request, username=auth_username, password=password)

        if authenticated_user is not None:
            login(request, authenticated_user)
            profile = get_user_profile(authenticated_user)
            # Log audit trail
            AuditLog.objects.create(
                user=authenticated_user,
                action='LOGIN',
                target_model='User',
                target_id=str(authenticated_user.id),
                description=f"User {authenticated_user.username} logged into internal dashboard.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Welcome to Flyway Workspace, {authenticated_user.get_full_name() or authenticated_user.username}!")
            return redirect(next_url)
        else:
            # Log failed attempt for security monitoring
            AuditLog.objects.create(
                user=None,
                action='FAILED_LOGIN',
                target_model='User',
                target_id='',
                description=f"Failed login attempt for identifier '{identifier}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.error(request, "Invalid credentials. Please check your username/email and password.")

    return render(request, 'dashboard/login.html', {'next_url': next_url})


def dashboard_logout(request):
    if request.user.is_authenticated:
        AuditLog.objects.create(
            user=request.user,
            action='LOGOUT',
            target_model='User',
            target_id=str(request.user.id),
            description=f"User {request.user.username} logged out from internal dashboard.",
            ip_address=request.META.get('REMOTE_ADDR')
        )
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('dashboard_login')


# ==============================================================================
# Core Dashboard View
# ==============================================================================
@dashboard_auth_required
def dashboard_home(request):
    """
    Unified central dashboard entrypoint for all 6 roles.
    Dynamically renders role-tailored metrics, task boards, workloads, and operational queues.
    """
    profile = request.employee_profile
    user = request.user
    role = profile.role

    # 1. Personal Workload & Queue (Applicable to Intern, Employee, and up)
    my_enquiries = CustomerEnquiry.objects.filter(
        assigned_employee=profile
    ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED, EnquiryStatus.CANCELLED]).order_by('-created_at')[:6]

    my_tasks = Task.objects.filter(
        assigned_to=profile
    ).exclude(status=TaskStatus.COMPLETED).order_by('due_date', '-created_at')[:6]

    my_notifications = Notification.objects.filter(recipient=user).order_by('-created_at')[:5]

    my_transfers = TransferRequest.objects.filter(
        current_employee=profile
    ).order_by('-created_at')[:5]

    supervisor_profile = None
    if profile.supervisor:
        supervisor_profile = EmployeeProfile.objects.filter(user=profile.supervisor, is_active=True).first()

    team_peers = []
    if profile.team:
        team_peers = EmployeeProfile.objects.filter(
            team=profile.team, is_active=True
        ).exclude(id=profile.id).select_related('user')[:8]

    # 2. Team Level Metrics (For Team Leader and up)
    team_members = []
    team_enquiries = []
    team_tasks = []
    pending_team_transfers = []
    team_stats = {}

    if profile.team or is_admin(profile) or profile.role == Role.DEPARTMENT_MANAGER:
        t_id = profile.team_id
        if t_id:
            team_members = EmployeeProfile.objects.filter(team_id=t_id, is_active=True).select_related('user')
            team_enquiries = CustomerEnquiry.objects.filter(
                Q(assigned_team_id=t_id) | Q(assigned_employee__team_id=t_id)
            ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).order_by('-created_at')[:8]
            team_tasks = Task.objects.filter(team_id=t_id).exclude(status=TaskStatus.COMPLETED).order_by('due_date')[:6]
            pending_team_transfers = TransferRequest.objects.filter(
                current_employee__team_id=t_id, status=TransferRequestStatus.PENDING
            ).select_related('enquiry', 'current_employee__user', 'target_employee__user')[:5]

            team_stats = {
                'total_members': team_members.count(),
                'active_cases': team_enquiries.count(),
                'open_tasks': team_tasks.count(),
                'pending_approvals': pending_team_transfers.count(),
            }

    # 3. Department Level Metrics (For Department Manager and up)
    dept_sub_departments = []
    dept_teams = []
    dept_staff = []
    dept_enquiries = []
    pending_dept_transfers = []
    dept_stats = {}

    if profile.department or is_admin(profile):
        d_id = profile.department_id
        if d_id:
            dept_sub_departments = SubDepartment.objects.filter(department_id=d_id, is_active=True)
            dept_teams = Team.objects.filter(department_id=d_id, is_active=True)
            dept_staff = EmployeeProfile.objects.filter(department_id=d_id, is_active=True).select_related('user', 'team')
            dept_enquiries = CustomerEnquiry.objects.filter(
                Q(target_department_id=d_id) | Q(assigned_employee__department_id=d_id)
            ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).order_by('-created_at')[:8]
            pending_dept_transfers = TransferRequest.objects.filter(
                Q(current_employee__department_id=d_id) | Q(target_department_id=d_id),
                status=TransferRequestStatus.PENDING
            ).select_related('enquiry', 'current_employee__user', 'target_employee__user')[:6]

            dept_stats = {
                'sub_departments_count': dept_sub_departments.count(),
                'teams_count': dept_teams.count(),
                'staff_count': dept_staff.count(),
                'active_cases': dept_enquiries.count(),
                'pending_transfers': pending_dept_transfers.count(),
            }

    # 4. Organization-Wide & Executive Metrics (Super Admin and Admin)
    org_stats = {
        'total_departments': Department.objects.filter(is_active=True).count(),
        'total_sub_departments': SubDepartment.objects.filter(is_active=True).count(),
        'total_teams': Team.objects.filter(is_active=True).count(),
        'total_employees': EmployeeProfile.objects.filter(is_active=True).count(),
        'total_enquiries': CustomerEnquiry.objects.count(),
        'active_enquiries': CustomerEnquiry.objects.exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count(),
        'pending_transfers': TransferRequest.objects.filter(status=TransferRequestStatus.PENDING).count(),
        'open_tasks': Task.objects.exclude(status=TaskStatus.COMPLETED).count(),
        'contact_enquiries': ContactEnquiry.objects.filter(is_resolved=False).count(),
        'service_enquiries': ServiceEnquiry.objects.filter(is_resolved=False).count(),
        'job_applications': JobApplication.objects.count(),
        'partner_enquiries': PartnerEnquiry.objects.count(),
        'subscribers': NewsletterSubscriber.objects.filter(is_active=True).count(),
    }

    recent_logs = AuditLog.objects.select_related('user')[:8]

    # Predictive Intelligence & CSAT
    dept_obj = profile.department if profile.role == Role.DEPARTMENT_MANAGER else None
    sla_forecast = calculate_sla_forecast(dept_obj)
    speed_and_csat = calculate_resolution_speed_and_csat(dept_obj)

    context = {
        'profile': profile,
        'role': role,
        'Role': Role,
        'active_tab': 'dashboard',
        'my_enquiries': my_enquiries,
        'my_tasks': my_tasks,
        'my_notifications': my_notifications,
        'my_transfers': my_transfers,
        'supervisor_profile': supervisor_profile,
        'team_peers': team_peers,
        'team_members': team_members,
        'team_enquiries': team_enquiries,
        'team_tasks': team_tasks,
        'team_stats': team_stats,
        'pending_team_transfers': pending_team_transfers,
        'dept_sub_departments': dept_sub_departments,
        'dept_teams': dept_teams,
        'dept_staff': dept_staff,
        'dept_enquiries': dept_enquiries,
        'dept_stats': dept_stats,
        'pending_dept_transfers': pending_dept_transfers,
        'org_stats': org_stats,
        'recent_logs': recent_logs,
        'stats': org_stats,  # backward compatibility for generic stat cards
        'sla_forecast': sla_forecast,
        'speed_and_csat': speed_and_csat,
    }
    return render(request, 'dashboard/index.html', context)


# ==============================================================================
# Target Internal Section Views
# ==============================================================================
@dashboard_auth_required
def tasks_view(request):
    """
    Centralized operational task management workspace across all 6 roles.
    Supports task creation, assignment, due date scheduling, status filtering, and search.
    """
    profile = request.employee_profile
    user = request.user

    # Handle Task Creation & Bulk Updates
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_task':
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            assigned_to_id = request.POST.get('assigned_to_id')
            priority_val = request.POST.get('priority', EnquiryPriority.MEDIUM)
            due_date_str = request.POST.get('due_date')
            related_enquiry_id = request.POST.get('related_enquiry_id')

            if not title:
                messages.error(request, "Task title is required.")
                return redirect('dashboard_tasks')

            assigned_profile = None
            if assigned_to_id:
                assigned_profile = EmployeeProfile.objects.filter(pk=assigned_to_id, is_active=True).first()
                # Security: verify the requesting user is authorized to assign work
                # to the target employee based on their role hierarchy.
                if assigned_profile and assigned_profile.id != profile.id:
                    if is_admin(profile):
                        pass  # Full access
                    elif profile.role == Role.DEPARTMENT_MANAGER:
                        if assigned_profile.department_id != profile.department_id:
                            messages.error(request, "Permission denied: you can only assign tasks within your department.")
                            return redirect('dashboard_tasks')
                    elif profile.role == Role.TEAM_LEADER:
                        if assigned_profile.team_id != profile.team_id:
                            messages.error(request, "Permission denied: you can only assign tasks within your team.")
                            return redirect('dashboard_tasks')
                    else:
                        # Employees and Interns cannot assign tasks to others
                        messages.error(request, "Permission denied: you can only create tasks for yourself.")
                        return redirect('dashboard_tasks')
            elif profile.role in [Role.EMPLOYEE, Role.INTERN]:
                assigned_profile = profile

            related_enquiry = None
            if related_enquiry_id:
                related_enquiry = CustomerEnquiry.objects.filter(pk=related_enquiry_id).first()

            due_date = None
            if due_date_str:
                from datetime import datetime
                try:
                    due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
                except ValueError:
                    due_date = None

            task = Task.objects.create(
                title=title,
                description=description,
                assigned_to=assigned_profile,
                assigned_by=user,
                department=assigned_profile.department if assigned_profile else profile.department,
                team=assigned_profile.team if assigned_profile else profile.team,
                related_enquiry=related_enquiry,
                priority=priority_val if priority_val in dict(EnquiryPriority.choices) else EnquiryPriority.MEDIUM,
                due_date=due_date,
                status=TaskStatus.TODO
            )

            # In-app notification for assigned employee
            if assigned_profile and assigned_profile.user != user:
                Notification.objects.create(
                    recipient=assigned_profile.user,
                    sender=user,
                    title="New Task Assigned",
                    message=f"You have been assigned task: '{task.title}' by {user.get_full_name() or user.username}.",
                    notification_type=NotificationType.TASK_NEW,
                    related_model='Task',
                    related_id=str(task.id),
                    link_url=f"/dashboard/tasks/{task.id}/"
                )

            AuditLog.objects.create(
                user=user,
                action='CREATE_TASK',
                target_model='Task',
                target_id=str(task.id),
                description=f"Created task '{task.title}' assigned to {assigned_profile.user.username if assigned_profile else 'Unassigned'}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )

            messages.success(request, f"Task '{task.title}' created successfully.")
            return redirect('dashboard_tasks')

        elif action == 'quick_status':
            task_id = request.POST.get('task_id')
            new_status = request.POST.get('status')
            task = get_object_or_404(Task, pk=task_id)

            # Permission check: assignee, creator, supervisor, manager, admin
            can_edit = (
                is_admin(profile) or
                (profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == task.department_id) or
                (profile.role == Role.TEAM_LEADER and profile.team_id == task.team_id) or
                (task.assigned_to_id == profile.id) or
                (task.assigned_by_id == user.id)
            )
            if not can_edit:
                messages.error(request, "Permission denied to update this task status.")
                return redirect('dashboard_tasks')

            if new_status in dict(TaskStatus.choices):
                task.status = new_status
                if new_status == TaskStatus.COMPLETED:
                    task.completed_at = timezone.now()
                task.save()
                messages.success(request, f"Task status updated to '{task.get_status_display()}'.")
            return redirect('dashboard_tasks')

    # Queryset building with role scoping
    tasks_qs = Task.objects.select_related('assigned_to__user', 'assigned_by', 'department', 'team', 'related_enquiry').all()

    if is_admin(profile):
        pass  # All tasks
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        tasks_qs = tasks_qs.filter(
            Q(department_id=profile.department_id) |
            Q(assigned_to__department_id=profile.department_id) |
            Q(assigned_to_id=profile.id)
        )
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        tasks_qs = tasks_qs.filter(
            Q(team_id=profile.team_id) |
            Q(assigned_to__team_id=profile.team_id) |
            Q(assigned_to_id=profile.id)
        )
    else:  # Employee and Intern see their assigned and self-created tasks
        tasks_qs = tasks_qs.filter(
            Q(assigned_to_id=profile.id) | Q(assigned_by_id=user.id)
        )

    # Filter parameters
    status_filter = request.GET.get('status', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    search_query = request.GET.get('q', '').strip()
    view_filter = request.GET.get('view', '').strip()

    if view_filter == 'my_tasks':
        tasks_qs = tasks_qs.filter(assigned_to_id=profile.id)
    elif view_filter == 'delegated':
        tasks_qs = tasks_qs.filter(assigned_by_id=user.id).exclude(assigned_to_id=profile.id)

    if status_filter:
        tasks_qs = tasks_qs.filter(status=status_filter)
    if priority_filter:
        tasks_qs = tasks_qs.filter(priority=priority_filter)
    if search_query:
        tasks_qs = tasks_qs.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(assigned_to__user__username__icontains=search_query) |
            Q(assigned_to__user__first_name__icontains=search_query)
        )

    # Metrics
    stats = {
        'total': tasks_qs.count(),
        'todo': tasks_qs.filter(status=TaskStatus.TODO).count(),
        'in_progress': tasks_qs.filter(status=TaskStatus.IN_PROGRESS).count(),
        'review': tasks_qs.filter(status=TaskStatus.REVIEW).count(),
        'completed': tasks_qs.filter(status=TaskStatus.COMPLETED).count(),
    }

    # Active assignable employees
    assignable_employees = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
    if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        assignable_employees = assignable_employees.filter(department_id=profile.department_id)
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        assignable_employees = assignable_employees.filter(team_id=profile.team_id)

    # Related active enquiries
    active_enquiries = CustomerEnquiry.objects.exclude(
        status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]
    ).order_by('-created_at')[:20]

    layout_mode = request.GET.get('layout', 'list').strip().lower()
    if layout_mode not in ['list', 'kanban', 'calendar']:
        layout_mode = 'list'

    kanban_tasks = {
        'todo': tasks_qs.filter(status=TaskStatus.TODO),
        'in_progress': tasks_qs.filter(status=TaskStatus.IN_PROGRESS),
        'review': tasks_qs.filter(status=TaskStatus.REVIEW),
        'completed': tasks_qs.filter(status=TaskStatus.COMPLETED),
    }

    calendar_tasks = tasks_qs.filter(due_date__isnull=False).order_by('due_date')[:30]
    calendar_departures = CustomerEnquiry.objects.filter(
        travel_date__isnull=False
    ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).order_by('travel_date')[:30]

    return render(request, 'dashboard/tasks.html', {
        'profile': profile,
        'active_tab': 'tasks',
        'page_title': 'Task Management & Planning',
        'tasks': tasks_qs,
        'stats': stats,
        'status_choices': TaskStatus.choices,
        'priority_choices': EnquiryPriority.choices,
        'current_status': status_filter,
        'current_priority': priority_filter,
        'current_view': view_filter,
        'current_layout': layout_mode,
        'search_query': search_query,
        'assignable_employees': assignable_employees,
        'active_enquiries': active_enquiries,
        'kanban_tasks': kanban_tasks,
        'calendar_tasks': calendar_tasks,
        'calendar_departures': calendar_departures,
    })


@dashboard_auth_required
def task_detail_view(request, id):
    """
    Detail and edit workspace for a single internal operational task.
    Supports status updates, priority modification, description editing, and deletion.
    """
    profile = request.employee_profile
    user = request.user
    task = get_object_or_404(
        Task.objects.select_related('assigned_to__user', 'assigned_by', 'department', 'team', 'related_enquiry'),
        pk=id
    )

    # Role permission check
    can_view = (
        is_admin(profile) or
        (profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == task.department_id) or
        (profile.role == Role.TEAM_LEADER and profile.team_id == task.team_id) or
        (task.assigned_to_id == profile.id) or
        (task.assigned_by_id == user.id)
    )
    if not can_view:
        messages.error(request, "Permission denied to view this task.")
        return redirect('dashboard_tasks')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_task':
            task.title = request.POST.get('title', task.title).strip()
            task.description = request.POST.get('description', task.description).strip()
            new_status = request.POST.get('status')
            new_priority = request.POST.get('priority')
            due_date_str = request.POST.get('due_date')

            if new_status in dict(TaskStatus.choices):
                task.status = new_status
                if new_status == TaskStatus.COMPLETED and not task.completed_at:
                    task.completed_at = timezone.now()
                elif new_status != TaskStatus.COMPLETED:
                    task.completed_at = None

            if new_priority in dict(EnquiryPriority.choices):
                task.priority = new_priority

            if due_date_str:
                from datetime import datetime
                try:
                    task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
                except ValueError:
                    pass
            else:
                task.due_date = None

            # Reassignment if supervisor/admin
            new_assignee_id = request.POST.get('assigned_to_id')
            if new_assignee_id and (is_admin(profile) or profile.role in [Role.DEPARTMENT_MANAGER, Role.TEAM_LEADER]):
                new_assignee = EmployeeProfile.objects.filter(pk=new_assignee_id, is_active=True).first()
                if new_assignee and new_assignee != task.assigned_to:
                    task.assigned_to = new_assignee
                    task.department = new_assignee.department
                    task.team = new_assignee.team
                    Notification.objects.create(
                        recipient=new_assignee.user,
                        sender=user,
                        title="Task Reassigned to You",
                        message=f"Task '{task.title}' was reassigned to you by {user.get_full_name() or user.username}.",
                        notification_type=NotificationType.TASK_NEW,
                        related_model='Task',
                        related_id=str(task.id),
                        link_url=f"/dashboard/tasks/{task.id}/"
                    )

            task.save()
            AuditLog.objects.create(
                user=user,
                action='UPDATE_TASK',
                target_model='Task',
                target_id=str(task.id),
                description=f"Updated task '{task.title}' status to {task.get_status_display()}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Task '{task.title}' updated successfully.")
            return redirect('dashboard_task_detail', id=task.id)

        elif action == 'delete_task':
            if not (is_admin(profile) or task.assigned_by_id == user.id):
                messages.error(request, "Only the task creator or administrators can delete this task.")
                return redirect('dashboard_task_detail', id=task.id)

            task_title = task.title
            task.delete()
            AuditLog.objects.create(
                user=user,
                action='DELETE_TASK',
                target_model='Task',
                target_id=str(id),
                description=f"Deleted task '{task_title}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Task '{task_title}' deleted.")
            return redirect('dashboard_tasks')

    assignable_employees = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
    return render(request, 'dashboard/task_detail.html', {
        'profile': profile,
        'active_tab': 'tasks',
        'page_title': f"Task: {task.title}",
        'task': task,
        'status_choices': TaskStatus.choices,
        'priority_choices': EnquiryPriority.choices,
        'assignable_employees': assignable_employees,
    })


@dashboard_auth_required
def enquiries_view(request):
    """Central unified customer enquiry inbox with status filters, search, and metrics."""
    from .models import CustomerEnquiry, EnquiryType, EnquiryPriority, EnquiryStatus
    from django.db.models import Q

    profile = request.employee_profile

    # Handle manual enquiry creation from dashboard
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_enquiry':
            from .enquiry_service import create_customer_enquiry
            full_name = request.POST.get('full_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone = request.POST.get('phone', '').strip()
            company_name = request.POST.get('company_name', '').strip()
            city_country = request.POST.get('city_country', '').strip()
            enquiry_type = request.POST.get('enquiry_type', EnquiryType.GENERAL_CONTACT)
            priority = request.POST.get('priority', EnquiryPriority.MEDIUM)
            subject = request.POST.get('subject', '').strip()
            destination = request.POST.get('destination', '').strip()
            travel_date = request.POST.get('travel_date') or None
            num_travelers = request.POST.get('num_travelers', '').strip()
            message = request.POST.get('message', '').strip()

            if not full_name or not email or not message:
                messages.error(request, "Full name, email address, and requirements message are required.")
                return redirect('dashboard_enquiries')

            enquiry = create_customer_enquiry(
                full_name=full_name,
                email=email,
                phone=phone or '0000000000',
                message=message,
                enquiry_type=enquiry_type,
                subject=subject,
                destination=destination,
                company_name=company_name,
                city_country=city_country,
                travel_date=travel_date,
                num_travelers=num_travelers,
                priority=priority,
                ip_address=request.META.get('REMOTE_ADDR'),
                source_url=request.build_absolute_uri(),
            )

            AuditLog.objects.create(
                user=request.user,
                action='CREATE_ENQUIRY',
                target_model='CustomerEnquiry',
                target_id=str(enquiry.id),
                description=f"Manually created enquiry {enquiry.enquiry_number} for {enquiry.full_name}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Enquiry {enquiry.enquiry_number} created and assigned successfully.")
            return redirect('dashboard_enquiry_detail', id=enquiry.id)

    status_filter = request.GET.get('status', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    type_filter = request.GET.get('type', '').strip()
    search_query = request.GET.get('q', '').strip()

    enquiries_qs = CustomerEnquiry.objects.select_related(
        'assigned_employee',
        'target_department',
        'assigned_employee__user'
    ).all()

    # Scope queryset based on role hierarchy
    if is_admin(profile):
        pass  # Super Admin and Admin can access all enquiries across organization
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        enquiries_qs = enquiries_qs.filter(
            Q(target_department_id=profile.department_id) |
            Q(assigned_employee__department_id=profile.department_id)
        )
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        enquiries_qs = enquiries_qs.filter(
            Q(assigned_employee__team_id=profile.team_id) |
            Q(assigned_employee_id=profile.id)
        )
    else:  # Employee and Intern see only their assigned workload
        enquiries_qs = enquiries_qs.filter(assigned_employee_id=profile.id)

    if status_filter:
        enquiries_qs = enquiries_qs.filter(status=status_filter)
    if priority_filter:
        enquiries_qs = enquiries_qs.filter(priority=priority_filter)
    if type_filter:
        enquiries_qs = enquiries_qs.filter(enquiry_type=type_filter)
    if search_query:
        enquiries_qs = enquiries_qs.filter(
            Q(enquiry_number__icontains=search_query) |
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(company_name__icontains=search_query) |
            Q(subject__icontains=search_query) |
            Q(message__icontains=search_query) |
            Q(destination__icontains=search_query)
        )

    # Counter statistics
    stats = {
        'total': enquiries_qs.count(),
        'new': enquiries_qs.filter(status=EnquiryStatus.NEW).count(),
        'in_progress': enquiries_qs.filter(status=EnquiryStatus.IN_PROGRESS).count(),
        'follow_up': enquiries_qs.filter(status=EnquiryStatus.FOLLOW_UP).count(),
        'completed': enquiries_qs.filter(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count(),
    }

    return render(request, 'dashboard/enquiries.html', {
        'profile': profile,
        'active_tab': 'enquiries',
        'page_title': 'Customer & Partner Enquiries',
        'enquiries': enquiries_qs,
        'stats': stats,
        'status_choices': EnquiryStatus.choices,
        'priority_choices': EnquiryPriority.choices,
        'type_choices': EnquiryType.choices,
        'current_status': status_filter,
        'current_priority': priority_filter,
        'current_type': type_filter,
        'search_query': search_query,
    })


@dashboard_auth_required
def enquiry_detail_view(request, id):
    """Detail view for a specific CustomerEnquiry with workflow updates, notes, and employee assignment."""
    from .models import CustomerEnquiry, EnquiryNote, EnquiryPriority, EnquiryStatus, EmployeeProfile
    from django.http import Http404
    profile = request.employee_profile

    # Resolve enquiry by integer PK or unique string enquiry_number
    if str(id).isdigit():
        enquiry = get_object_or_404(
            CustomerEnquiry.objects.select_related('assigned_employee', 'target_department', 'assigned_employee__user'),
            pk=int(id)
        )
    else:
        enquiry = get_object_or_404(
            CustomerEnquiry.objects.select_related('assigned_employee', 'target_department', 'assigned_employee__user'),
            enquiry_number=str(id).strip()
        )

    # Authorization Check
    if not can_view_enquiry(profile, enquiry):
        messages.error(request, "Permission denied. You are not authorized to view this customer enquiry.")
        return redirect('dashboard_enquiries')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_status':
            if not can_edit_enquiry(profile, enquiry):
                messages.error(request, "Permission denied. You do not have permission to modify status for this case.")
                return redirect('dashboard_enquiry_detail', id=enquiry.id)

            old_status = enquiry.status
            new_status = request.POST.get('status')
            new_priority = request.POST.get('priority')

            if new_status in dict(EnquiryStatus.choices):
                enquiry.status = new_status
            if new_priority in dict(EnquiryPriority.choices):
                enquiry.priority = new_priority
            enquiry.save()

            note_text = f"Status updated from {old_status.upper()} to {enquiry.status.upper()} (Priority: {enquiry.priority.upper()})."
            EnquiryNote.objects.create(
                enquiry=enquiry,
                author=request.user,
                note=note_text,
                status_at_time=enquiry.status
            )
            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_ENQUIRY_STATUS',
                target_model='CustomerEnquiry',
                target_id=str(enquiry.id),
                description=f"Enquiry {enquiry.enquiry_number} status updated to {enquiry.status}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )

            # Send automated customer status update notification
            try:
                from flyway.emails import send_customer_status_update_email
                send_customer_status_update_email(
                    enquiry=enquiry,
                    previous_status=old_status.upper(),
                    new_status=enquiry.get_status_display(),
                    note_text=note_text
                )
            except Exception:
                pass

            messages.success(request, f"Enquiry {enquiry.enquiry_number} status updated successfully.")

        elif action == 'assign_employee':
            if not can_assign_enquiry(profile, enquiry):
                messages.error(request, "Permission denied. You do not have authorization to reassign cases.")
                return redirect('dashboard_enquiry_detail', id=enquiry.id)
            employee_id = request.POST.get('employee_id')
            if employee_id:
                employee = EmployeeProfile.objects.filter(pk=employee_id, is_active=True).first()
                if employee:
                    enquiry.assigned_employee = employee
                    if enquiry.status == EnquiryStatus.NEW:
                        enquiry.status = EnquiryStatus.ASSIGNED
                    enquiry.save()

                    # Trigger email and in-app assignment notification
                    from .notifications import notify_employee_assignment
                    notify_employee_assignment(enquiry, employee, request.user)

                    EnquiryNote.objects.create(
                        enquiry=enquiry,
                        author=request.user,
                        note=f"Assigned to {employee.user.get_full_name() or employee.user.username} ({employee.get_role_display()}).",
                        status_at_time=enquiry.status
                    )
                    AuditLog.objects.create(
                        user=request.user,
                        action='ASSIGN_ENQUIRY',
                        target_model='CustomerEnquiry',
                        target_id=str(enquiry.id),
                        description=f"Enquiry {enquiry.enquiry_number} assigned to {employee.user.username}.",
                        ip_address=request.META.get('REMOTE_ADDR')
                    )
                    messages.success(request, f"Assigned to {employee.user.get_full_name() or employee.user.username}.")
            else:
                enquiry.assigned_employee = None
                enquiry.save()
                messages.info(request, "Employee unassigned.")

        elif action == 'add_note':
            note_content = request.POST.get('note', '').strip()
            if note_content:
                EnquiryNote.objects.create(
                    enquiry=enquiry,
                    author=request.user,
                    note=note_content,
                    status_at_time=enquiry.status
                )
                messages.success(request, "Internal note added.")

        elif action == 'schedule_follow_up':
            follow_date_str = request.POST.get('follow_up_date', '').strip()
            notes_str = request.POST.get('follow_up_notes', '').strip()

            from datetime import datetime
            if follow_date_str:
                try:
                    enquiry.follow_up_date = datetime.strptime(follow_date_str, '%Y-%m-%d').date()
                except ValueError:
                    pass
            enquiry.follow_up_notes = notes_str
            if enquiry.status != EnquiryStatus.COMPLETED and enquiry.status != EnquiryStatus.CLOSED:
                enquiry.status = EnquiryStatus.FOLLOW_UP
            enquiry.save()

            EnquiryNote.objects.create(
                enquiry=enquiry,
                author=request.user,
                note=f"Follow-up scheduled for {enquiry.follow_up_date}. Note: {notes_str}",
                status_at_time=enquiry.status
            )
            messages.success(request, "Follow-up schedule updated.")

        elif action == 'edit_enquiry':
            if not can_edit_enquiry(profile, enquiry):
                messages.error(request, "Permission denied. You do not have permission to edit this enquiry.")
                return redirect('dashboard_enquiry_detail', id=enquiry.id)

            full_name = request.POST.get('full_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone = request.POST.get('phone', '').strip()
            company_name = request.POST.get('company_name', '').strip()
            city_country = request.POST.get('city_country', '').strip()
            enquiry_type = request.POST.get('enquiry_type')
            subject = request.POST.get('subject', '').strip()
            destination = request.POST.get('destination', '').strip()
            travel_date_str = request.POST.get('travel_date', '').strip()
            num_travelers = request.POST.get('num_travelers', '').strip()
            message = request.POST.get('message', '').strip()

            if full_name:
                enquiry.full_name = full_name
            if email:
                enquiry.email = email
            enquiry.phone = phone
            enquiry.company_name = company_name
            enquiry.city_country = city_country
            if enquiry_type in dict(EnquiryType.choices):
                enquiry.enquiry_type = enquiry_type
            enquiry.subject = subject
            enquiry.destination = destination
            if travel_date_str:
                from datetime import datetime
                try:
                    enquiry.travel_date = datetime.strptime(travel_date_str, '%Y-%m-%d').date()
                except ValueError:
                    pass
            else:
                enquiry.travel_date = None
            enquiry.num_travelers = num_travelers
            if message:
                enquiry.message = message
            enquiry.save()

            EnquiryNote.objects.create(
                enquiry=enquiry,
                author=request.user,
                note="Enquiry details updated.",
                status_at_time=enquiry.status
            )
            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_ENQUIRY',
                target_model='CustomerEnquiry',
                target_id=str(enquiry.id),
                description=f"Updated details for enquiry {enquiry.enquiry_number}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Enquiry {enquiry.enquiry_number} updated successfully.")
            return redirect('dashboard_enquiry_detail', id=enquiry.id)

        elif action == 'delete_enquiry':
            if not can_delete_enquiry(profile, enquiry):
                messages.error(request, "Permission denied. Only Administrators can delete customer enquiries.")
                return redirect('dashboard_enquiry_detail', id=enquiry.id)

            enq_number = enquiry.enquiry_number
            enquiry.delete()
            AuditLog.objects.create(
                user=request.user,
                action='DELETE_ENQUIRY',
                target_model='CustomerEnquiry',
                target_id=str(id),
                description=f"Deleted enquiry '{enq_number}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Enquiry '{enq_number}' deleted successfully.")
            return redirect('dashboard_enquiries')
        elif action == 'request_transfer':
            reason = request.POST.get('reason', '').strip()
            target_emp_id = request.POST.get('target_employee_id')
            priority_val = request.POST.get('priority')
            target_emp = EmployeeProfile.objects.filter(pk=target_emp_id).first() if target_emp_id else None

            from .transfer_service import request_work_transfer
            try:
                t_req = request_work_transfer(
                    enquiry=enquiry,
                    current_employee=enquiry.assigned_employee or profile,
                    reason=reason,
                    target_employee=target_emp,
                    priority=priority_val,
                    actor_user=request.user
                )
                messages.success(request, f"Transfer request submitted for case {enquiry.enquiry_number}.")
            except Exception as e:
                messages.error(request, f"Could not submit transfer request: {e}")

        return redirect('dashboard_enquiry_detail', id=enquiry.id)

    timeline_notes = enquiry.timeline_notes.select_related('author').order_by('-created_at')
    active_employees = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
    documents = enquiry.documents.select_related('uploaded_by').all()

    return render(request, 'dashboard/enquiry_detail.html', {
        'profile': request.employee_profile,
        'active_tab': 'enquiries',
        'page_title': f"Enquiry {enquiry.enquiry_number}",
        'enquiry': enquiry,
        'timeline_notes': timeline_notes,
        'active_employees': active_employees,
        'documents': documents,
        'document_types': DocumentType.choices,
        'status_choices': EnquiryStatus.choices,
        'priority_choices': EnquiryPriority.choices,
    })


@dashboard_auth_required
def assignments_view(request):
    """Workload, capacity headroom, availability state, and duty allocation management."""
    from .models import AvailabilityStatus, CustomerEnquiry, EnquiryStatus
    profile = request.employee_profile

    # Handle status & capacity updates
    if request.method == 'POST':
        action = request.POST.get('action')
        target_emp_id = request.POST.get('employee_id')

        target_emp = get_object_or_404(EmployeeProfile, pk=target_emp_id) if target_emp_id else profile

        # Permission check
        can_modify_target = (
            is_admin(profile) or
            (profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == target_emp.department_id) or
            (profile.role == Role.TEAM_LEADER and profile.team_id and profile.team_id == target_emp.team_id) or
            (profile.id == target_emp.id)
        )

        if not can_modify_target:
            messages.error(request, "Permission denied to modify this employee's workload settings.")
            return redirect('dashboard_assignments')

        if action == 'update_availability':
            new_status = request.POST.get('availability_status')
            if new_status in dict(AvailabilityStatus.choices):
                target_emp.availability_status = new_status
                target_emp.save()

                AuditLog.objects.create(
                    user=request.user,
                    action='UPDATE_AVAILABILITY',
                    target_model='EmployeeProfile',
                    target_id=str(target_emp.id),
                    description=f"Changed availability of {target_emp.user.username} to {target_emp.get_availability_status_display()}.",
                    ip_address=request.META.get('REMOTE_ADDR')
                )
                messages.success(request, f"Availability for {target_emp.user.get_full_name() or target_emp.user.username} updated to '{target_emp.get_availability_status_display()}'.")

        elif action == 'update_capacity':
            if not (is_admin(profile) or (profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == target_emp.department_id)):
                messages.error(request, "Only Administrators and Department Managers can modify capacity thresholds.")
                return redirect('dashboard_assignments')

            try:
                new_cap = int(request.POST.get('capacity', 10))
                if 1 <= new_cap <= 100:
                    target_emp.capacity = new_cap
                    target_emp.save()

                    AuditLog.objects.create(
                        user=request.user,
                        action='UPDATE_CAPACITY',
                        target_model='EmployeeProfile',
                        target_id=str(target_emp.id),
                        description=f"Set workload capacity limit of {target_emp.user.username} to {new_cap}.",
                        ip_address=request.META.get('REMOTE_ADDR')
                    )
                    messages.success(request, f"Capacity limit for {target_emp.user.get_full_name() or target_emp.user.username} updated to {new_cap}.")
            except (ValueError, TypeError):
                messages.error(request, "Invalid capacity value.")

        return redirect('dashboard_assignments')

    # Scoping staff queryset based on role
    staff_qs = EmployeeProfile.objects.select_related('user', 'department', 'sub_department', 'team').filter(is_active=True)

    if is_admin(profile):
        dept_filter = request.GET.get('department', '').strip()
        if dept_filter:
            staff_qs = staff_qs.filter(department_id=dept_filter)
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        staff_qs = staff_qs.filter(department_id=profile.department_id)
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        staff_qs = staff_qs.filter(team_id=profile.team_id)
    else:
        # Regular employee / intern
        if profile.team_id:
            staff_qs = staff_qs.filter(team_id=profile.team_id)
        else:
            staff_qs = staff_qs.filter(id=profile.id)

    # Filter by availability status
    status_filter = request.GET.get('availability_status', '').strip()
    if status_filter:
        staff_qs = staff_qs.filter(availability_status=status_filter)

    search_query = request.GET.get('q', '').strip()
    if search_query:
        staff_qs = staff_qs.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(job_title__icontains=search_query) |
            Q(job_function__icontains=search_query) |
            Q(skills__icontains=search_query)
        )

    # Compute live metrics per staff member
    staff_list = list(staff_qs)
    total_active_load = 0
    total_max_capacity = 0
    overloaded_count = 0
    on_leave_count = 0

    for emp in staff_list:
        emp.computed_active = emp.get_active_assignments_count()
        emp.computed_pending = emp.get_pending_assignments_count()
        emp.computed_completed = emp.get_completed_assignments_count()
        emp.computed_available = emp.get_available_capacity()
        emp.computed_score = emp.get_workload_score()
        emp.computed_overloaded = emp.is_overloaded()
        emp.computed_assignable, emp.computed_assign_reason = emp.is_assignable()

        total_active_load += emp.computed_active
        total_max_capacity += emp.max_capacity
        if emp.computed_overloaded:
            overloaded_count += 1
        if emp.availability_status == AvailabilityStatus.ON_LEAVE:
            on_leave_count += 1

    total_staff = len(staff_list)
    available_headroom = max(0, total_max_capacity - total_active_load)
    avg_utilization = int(round((total_active_load / total_max_capacity) * 100)) if total_max_capacity > 0 else 0

    # User's personal workload
    personal_active_enquiries = profile.assigned_enquiries.filter(
        status__in=['assigned', 'in_progress', 'waiting', 'follow_up']
    ).select_related('target_department')[:10]

    # Recent assignment logs (scoped by role)
    from .models import AssignmentLog
    assignment_logs_qs = AssignmentLog.objects.select_related(
        'enquiry', 'employee', 'employee__user', 'matched_department', 'matched_sub_department', 'assigned_by'
    ).order_by('-assigned_at')

    if not is_admin(profile):
        if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
            assignment_logs_qs = assignment_logs_qs.filter(matched_department_id=profile.department_id)
        elif profile.role == Role.TEAM_LEADER and profile.team_id:
            assignment_logs_qs = assignment_logs_qs.filter(matched_team_id=profile.team_id)
        else:
            assignment_logs_qs = assignment_logs_qs.filter(employee_id=profile.id)

    recent_assignment_logs = assignment_logs_qs[:25]
    departments = Department.objects.filter(is_active=True).order_by('name')

    return render(request, 'dashboard/assignments.html', {
        'profile': profile,
        'active_tab': 'assignments',
        'page_title': 'Workload & Capacity Management',
        'staff_list': staff_list,
        'total_staff': total_staff,
        'total_active_load': total_active_load,
        'total_max_capacity': total_max_capacity,
        'available_headroom': available_headroom,
        'avg_utilization': avg_utilization,
        'overloaded_count': overloaded_count,
        'on_leave_count': on_leave_count,
        'personal_active_enquiries': personal_active_enquiries,
        'recent_assignment_logs': recent_assignment_logs,
        'departments': departments,
        'availability_statuses': AvailabilityStatus.choices,
        'current_department': request.GET.get('department', ''),
        'current_status': status_filter,
        'search_query': search_query,
    })


@dashboard_auth_required
def assignment_detail_view(request, id):
    """Assignment decision workspace showing candidate scoring scoreboard, audit logs, and manual override controls."""
    from .models import AssignmentLog, CustomerEnquiry, EnquiryStatus, EnquiryNote
    from .assignment_engine import resolve_enquiry_routing_targets, evaluate_employee_for_enquiry
    profile = request.employee_profile

    # Resolve assignment log (or fallback to CustomerEnquiry ID if passed)
    log = AssignmentLog.objects.select_related(
        'enquiry', 'employee', 'employee__user', 'matched_department', 'matched_sub_department', 'assigned_by'
    ).filter(pk=id).first()

    if log:
        enquiry = log.enquiry
    else:
        enquiry = get_object_or_404(CustomerEnquiry.objects.select_related('assigned_employee', 'target_department'), pk=id)
        log = enquiry.assignment_logs.first()

    # Permission check to view this case
    if not can_view_enquiry(profile, enquiry):
        messages.error(request, "Permission denied to view this assignment decision.")
        return redirect('dashboard_assignments')

    # Handle Manual Reassignment / Override
    can_reassign = is_admin(profile) or (
        profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == enquiry.target_department_id
    ) or (
        profile.role == Role.TEAM_LEADER and enquiry.assigned_team_id == profile.team_id
    )

    if request.method == 'POST' and can_reassign:
        action = request.POST.get('action')

        if action == 'manual_reassign':
            target_emp_id = request.POST.get('employee_id')
            is_override = request.POST.get('force_override') == 'true'
            target_emp = get_object_or_404(EmployeeProfile, pk=target_emp_id)

            assignable, reason = target_emp.is_assignable(allow_manager_override=is_override)
            if not assignable:
                messages.error(request, f"Cannot assign: {reason}. Check 'Force Manager Override' to bypass capacity limits.")
                return redirect('dashboard_assignment_detail', id=log.id if log else enquiry.id)

            # Execute reassignment
            enquiry.assigned_employee = target_emp
            if target_emp.department:
                enquiry.target_department = target_emp.department
            if target_emp.sub_department:
                enquiry.sub_department = target_emp.sub_department
            if target_emp.team:
                enquiry.assigned_team = target_emp.team
            enquiry.status = EnquiryStatus.ASSIGNED
            enquiry.auto_assignment_failed = False
            enquiry.save()

            method_val = 'override' if is_override else 'manual'
            new_log = AssignmentLog.objects.create(
                enquiry=enquiry,
                employee=target_emp,
                assigned_by=request.user,
                assignment_method=method_val,
                matched_department=target_emp.department,
                matched_sub_department=target_emp.sub_department,
                matched_team=target_emp.team,
                matched_job_function=target_emp.job_function,
                matched_skills=target_emp.skills,
                employee_capacity_at_time=target_emp.max_capacity,
                employee_active_load_at_time=target_emp.get_active_assignments_count(),
                employee_workload_score_at_time=target_emp.get_workload_score(),
                status='assigned',
                notes=f"{'Manager Override' if is_override else 'Manual allocation'} by {request.user.username}."
            )

            EnquiryNote.objects.create(
                enquiry=enquiry,
                author=request.user,
                note=f"Reassigned to {target_emp.user.get_full_name() or target_emp.user.username} via {method_val} allocation.",
                status_at_time=enquiry.status
            )

            from .notifications import notify_employee_assignment
            try:
                notify_employee_assignment(enquiry, target_emp, request.user)
            except Exception:
                pass

            messages.success(request, f"Enquiry reassigned to {target_emp.user.get_full_name() or target_emp.user.username}.")
            return redirect('dashboard_assignment_detail', id=new_log.id)

    # Candidate live evaluation scoreboard
    targets = resolve_enquiry_routing_targets(enquiry)
    target_dept = targets['department'] or enquiry.target_department
    candidate_qs = EmployeeProfile.objects.filter(is_active=True, user__is_active=True)
    if target_dept:
        candidate_qs = candidate_qs.filter(department=target_dept)

    candidate_evaluations = []
    for cand in candidate_qs.select_related('user', 'department', 'team'):
        ev = evaluate_employee_for_enquiry(
            cand, enquiry, targets['sub_department'], targets['job_function'], targets['required_skills']
        )
        candidate_evaluations.append(ev)

    candidate_evaluations.sort(key=lambda x: x['score'], reverse=True)

    all_eligible_staff = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team').order_by('user__first_name')

    return render(request, 'dashboard/assignment_detail.html', {
        'profile': profile,
        'active_tab': 'assignments',
        'page_title': f"Assignment Decision: {enquiry.enquiry_number}",
        'log': log,
        'enquiry': enquiry,
        'targets': targets,
        'candidate_evaluations': candidate_evaluations,
        'all_eligible_staff': all_eligible_staff,
        'can_reassign': can_reassign,
    })


@dashboard_auth_required
@require_manager_access
def approvals_view(request):
    """
    Central Approval and Work Transfer Workspace:
    - View pending transfer requests scoped by role & hierarchy
    - Action Approve / Reject with target staff reassignments
    - Review historical approved and rejected transfer logs
    - Manager-assisted bulk redistribution for overloaded or unavailable staff
    """
    from .models import TransferRequest, TransferRequestStatus, EmployeeProfile, CustomerEnquiry, Department, Role, AvailabilityStatus
    from .transfer_service import approve_work_transfer, reject_work_transfer, request_work_transfer, redistribute_employee_workload
    profile = request.employee_profile

    # Handle POST Actions
    if request.method == 'POST':
        action = request.POST.get('action')

        # 1. Approve Transfer
        if action == 'approve_transfer':
            req_id = request.POST.get('transfer_request_id')
            transfer_req = get_object_or_404(TransferRequest, pk=req_id)
            target_emp_id = request.POST.get('target_employee_id')
            manager_notes = request.POST.get('notes', '').strip()
            force_override = request.POST.get('force_override') == 'true'

            target_emp = None
            if target_emp_id:
                target_emp = get_object_or_404(EmployeeProfile, pk=target_emp_id)

            try:
                success, msg = approve_work_transfer(
                    transfer_req,
                    approver_profile=profile,
                    target_employee=target_emp,
                    manager_notes=manager_notes,
                    force_override=force_override
                )
                if success:
                    messages.success(request, msg)
                else:
                    messages.error(request, msg)
            except PermissionDenied as e:
                messages.error(request, str(e) or "You do not have permission to approve this transfer.")
            return redirect('dashboard_approvals')

        # 2. Reject Transfer
        elif action == 'reject_transfer':
            req_id = request.POST.get('transfer_request_id')
            transfer_req = get_object_or_404(TransferRequest, pk=req_id)
            rejection_reason = request.POST.get('rejection_reason', '').strip()

            try:
                success, msg = reject_work_transfer(
                    transfer_req,
                    approver_profile=profile,
                    rejection_reason=rejection_reason
                )
                if success:
                    messages.success(request, msg)
                else:
                    messages.error(request, msg)
            except PermissionDenied as e:
                messages.error(request, str(e) or "You do not have permission to reject this transfer.")
            return redirect('dashboard_approvals')

        # 3. New Transfer Request Submission
        elif action == 'request_transfer':
            enquiry_id = request.POST.get('enquiry_id')
            reason = request.POST.get('reason', '').strip()
            target_emp_id = request.POST.get('target_employee_id')
            priority_val = request.POST.get('priority')

            enquiry = get_object_or_404(CustomerEnquiry, pk=enquiry_id)
            target_emp = EmployeeProfile.objects.filter(pk=target_emp_id).first() if target_emp_id else None

            # Only currently assigned staff or managers can request transfer
            if enquiry.assigned_employee_id != profile.id and not (profile.is_admin or profile.is_department_manager):
                messages.error(request, "You can only request transfers for enquiries currently assigned to you.")
                return redirect('dashboard_approvals')

            try:
                t_req = request_work_transfer(
                    enquiry=enquiry,
                    current_employee=enquiry.assigned_employee or profile,
                    reason=reason,
                    target_employee=target_emp,
                    priority=priority_val,
                    actor_user=request.user
                )
                messages.success(request, f"Transfer request submitted for case {enquiry.enquiry_number}.")
            except Exception as e:
                messages.error(request, f"Could not submit transfer request: {e}")
            return redirect('dashboard_approvals')

        # 4. Manager-Assisted Redistribution
        elif action == 'redistribute_staff':
            if not (profile.is_admin or profile.is_department_manager or profile.is_team_leader):
                messages.error(request, "Unauthorized to trigger workload redistribution.")
                return redirect('dashboard_approvals')

            source_emp_id = request.POST.get('source_employee_id')
            source_emp = get_object_or_404(EmployeeProfile, pk=source_emp_id)

            try:
                count, msg = redistribute_employee_workload(source_emp, manager_profile=profile)
                if count > 0:
                    messages.success(request, msg)
                else:
                    messages.info(request, msg)
            except Exception as e:
                messages.error(request, f"Redistribution error: {e}")
            return redirect('dashboard_approvals')

    # Query scoping based on role & hierarchy
    base_qs = TransferRequest.objects.select_related(
        'enquiry', 'current_employee', 'current_employee__user', 'target_employee', 'target_employee__user',
        'target_department', 'approver'
    ).order_by('-created_at')

    if is_admin(profile):
        scoped_qs = base_qs
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        scoped_qs = base_qs.filter(
            Q(current_employee__department_id=profile.department_id) |
            Q(target_department_id=profile.department_id) |
            Q(enquiry__target_department_id=profile.department_id)
        )
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        scoped_qs = base_qs.filter(
            Q(current_employee__team_id=profile.team_id) |
            Q(target_employee__team_id=profile.team_id)
        )
    else:
        # Regular employee / intern only sees their own initiated or incoming transfers
        scoped_qs = base_qs.filter(
            Q(current_employee_id=profile.id) |
            Q(target_employee_id=profile.id)
        )

    pending_requests = [req for req in scoped_qs if req.status == TransferRequestStatus.PENDING]
    for r in pending_requests:
        r.user_can_action = r.can_user_approve(profile)

    approved_history = scoped_qs.filter(status=TransferRequestStatus.APPROVED)[:20]
    rejected_history = scoped_qs.filter(status=TransferRequestStatus.REJECTED)[:20]
    my_requests = base_qs.filter(current_employee_id=profile.id)[:15]

    # Staff list for reassignments
    all_eligible_staff = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team').order_by('user__first_name')

    # Overloaded or on-leave staff list for redistribution desk
    overloaded_staff_list = []
    if profile.is_admin or profile.is_department_manager or profile.is_team_leader:
        staff_pool = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
        if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
            staff_pool = staff_pool.filter(department_id=profile.department_id)
        elif profile.role == Role.TEAM_LEADER and profile.team_id:
            staff_pool = staff_pool.filter(team_id=profile.team_id)

        for emp in staff_pool:
            active_cnt = emp.get_active_assignments_count()
            if active_cnt > 0 and (emp.is_overloaded() or emp.availability_status in [AvailabilityStatus.ON_LEAVE, AvailabilityStatus.OFFLINE, AvailabilityStatus.AT_CAPACITY]):
                emp.active_cases_count = active_cnt
                overloaded_staff_list.append(emp)

    return render(request, 'dashboard/approvals.html', {
        'profile': profile,
        'active_tab': 'approvals',
        'page_title': 'Work Transfers & Approvals',
        'pending_requests': pending_requests,
        'approved_history': approved_history,
        'rejected_history': rejected_history,
        'my_requests': my_requests,
        'pending_count': len(pending_requests),
        'all_eligible_staff': all_eligible_staff,
        'overloaded_staff_list': overloaded_staff_list,
        'is_manager_or_admin': profile.is_admin or profile.is_department_manager or profile.is_team_leader,
    })


# ==============================================================================
# Employee Management
# ==============================================================================
@dashboard_auth_required
def employees_view(request):
    """Employee directory with advanced filtering, multi-field search, and creation modal."""
    from .forms import EmployeeCreateForm
    from .models import EmploymentStatus, AvailabilityStatus
    profile = request.employee_profile

    # Handle creation
    if request.method == 'POST':
        if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN]:
            messages.error(request, "Permission denied. Only Administrators can onboard new employees.")
            return redirect('dashboard_employees')

        form = EmployeeCreateForm(request.POST, creator_role=profile.role)
        if form.is_valid():
            new_emp = form.save()
            AuditLog.objects.create(
                user=request.user,
                action='CREATE_EMPLOYEE',
                target_model='EmployeeProfile',
                target_id=str(new_emp.id),
                description=f"Created employee profile for {new_emp.user.get_full_name() or new_emp.user.username} ({new_emp.employee_id}).",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Employee '{new_emp.user.get_full_name() or new_emp.user.username}' created successfully.")
            return redirect('dashboard_employee_detail', id=new_emp.id)
        else:
            first_err = next(iter(form.errors.values()))[0] if form.errors else "Validation error."
            messages.error(request, f"Error creating employee: {first_err}")
    else:
        form = EmployeeCreateForm(creator_role=profile.role)

    search_query = request.GET.get('q', '').strip()
    dept_filter = request.GET.get('department', '').strip()
    role_filter = request.GET.get('role', '').strip()
    employment_filter = request.GET.get('employment_status', '').strip()
    availability_filter = request.GET.get('availability_status', '').strip()
    status_filter = request.GET.get('status', '').strip()

    employees_qs = EmployeeProfile.objects.select_related(
        'user',
        'department',
        'sub_department',
        'team',
        'supervisor'
    ).order_by('-created_at')

    # -----------------------------------------------------------------------
    # Server-side RBAC scoping: restrict the visible employee pool based on
    # the authenticated user's role and organizational position.
    # -----------------------------------------------------------------------
    if is_admin(profile):
        pass  # Super Admin and Admin see the full organization
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        # Department Managers see only their department's employees
        employees_qs = employees_qs.filter(department_id=profile.department_id)
    elif profile.role == Role.TEAM_LEADER and profile.team_id:
        # Team Leaders see only their team's members plus themselves
        employees_qs = employees_qs.filter(
            Q(team_id=profile.team_id) | Q(pk=profile.pk)
        )
    else:
        # Employees and Interns see only themselves
        employees_qs = employees_qs.filter(pk=profile.pk)

    # Apply additional filters on the already-scoped queryset.
    # dept_filter is only meaningful for admin-level roles (managers are already scoped).
    if dept_filter and is_admin(profile):
        employees_qs = employees_qs.filter(department_id=dept_filter)
    if role_filter:
        employees_qs = employees_qs.filter(role=role_filter)
    if employment_filter:
        employees_qs = employees_qs.filter(employment_status=employment_filter)
    if availability_filter:
        employees_qs = employees_qs.filter(availability_status=availability_filter)
    if status_filter == 'active':
        employees_qs = employees_qs.filter(is_active=True)
    elif status_filter == 'inactive':
        employees_qs = employees_qs.filter(is_active=False)

    if search_query:
        employees_qs = employees_qs.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(employee_id__icontains=search_query) |
            Q(job_title__icontains=search_query) |
            Q(job_function__icontains=search_query) |
            Q(skills__icontains=search_query)
        )

    departments = Department.objects.filter(is_active=True).prefetch_related('sub_departments').order_by('name')
    can_create = profile.role in [Role.SUPER_ADMIN, Role.ADMIN]

    return render(request, 'dashboard/employees.html', {
        'profile': profile,
        'active_tab': 'employees',
        'page_title': 'Employee Directory',
        'employees': employees_qs,
        'form': form,
        'departments': departments,
        'roles': Role.choices,
        'employment_statuses': EmploymentStatus.choices,
        'availability_statuses': AvailabilityStatus.choices,
        'current_department': dept_filter,
        'current_role': role_filter,
        'current_employment': employment_filter,
        'current_availability': availability_filter,
        'status_filter': status_filter,
        'search_query': search_query,
        'can_create': can_create,
    })


@dashboard_auth_required
def employee_detail_view(request, id):
    """Detailed employee workspace with role, position, work function, capacity, and edit controls."""
    from .forms import EmployeeUpdateForm
    from .models import EmploymentStatus, AvailabilityStatus
    profile = request.employee_profile

    employee = get_object_or_404(
        EmployeeProfile.objects.select_related('user', 'department', 'sub_department', 'team', 'supervisor'),
        pk=id
    )

    # Server-side authorization check: enforce visibility rules regardless of
    # URL guessing. Employees must not be able to view arbitrary profiles.
    if not can_view_employee(profile, employee):
        messages.error(request, "Permission denied. You do not have access to this employee record.")
        return redirect('dashboard_employees')

    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
        profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == employee.department_id
    ) or (profile.id == employee.id)

    can_change_role_or_dept = profile.role in [Role.SUPER_ADMIN, Role.ADMIN]

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'toggle_status':
            if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER]:
                messages.error(request, "Permission denied.")
                return redirect('dashboard_employee_detail', id=employee.id)

            employee.is_active = not employee.is_active
            employee.user.is_active = employee.is_active
            employee.user.save()
            employee.save()

            AuditLog.objects.create(
                user=request.user,
                action='TOGGLE_EMPLOYEE_STATUS',
                target_model='EmployeeProfile',
                target_id=str(employee.id),
                description=f"Set employee active state to {employee.is_active}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            state_str = "activated" if employee.is_active else "deactivated"
            messages.success(request, f"Employee '{employee.user.get_full_name() or employee.user.username}' has been {state_str}.")
            return redirect('dashboard_employee_detail', id=employee.id)

        elif action == 'change_availability':
            new_avail = request.POST.get('availability_status')
            if new_avail in [c[0] for c in AvailabilityStatus.choices]:
                employee.availability_status = new_avail
                employee.is_available = (new_avail == AvailabilityStatus.AVAILABLE and employee.is_active)
                employee.save()
                messages.success(request, f"Availability set to '{employee.get_availability_status_display()}'.")
            return redirect('dashboard_employee_detail', id=employee.id)

        elif action == 'update':
            if not can_manage:
                messages.error(request, "Permission denied to edit this profile.")
                return redirect('dashboard_employee_detail', id=employee.id)

            form = EmployeeUpdateForm(request.POST, request.FILES, instance=employee, editor_profile=profile)
            if form.is_valid():
                form.save()
                from .audit_service import log_audit_event
                log_audit_event(
                    user=request.user,
                    action='UPDATE_EMPLOYEE',
                    target_model='EmployeeProfile',
                    target_id=str(employee.id),
                    description=f"Updated profile for {employee.user.get_full_name() or employee.user.username}.",
                    request=request
                )
                messages.success(request, "Employee profile updated successfully.")
                return redirect('dashboard_employee_detail', id=employee.id)
            else:
                first_err = next(iter(form.errors.values()))[0] if form.errors else "Validation error."
                messages.error(request, f"Error updating profile: {first_err}")
                return redirect('dashboard_employee_detail', id=employee.id)

        elif action == 'reset_password':
            if not is_admin(profile):
                messages.error(request, "Permission denied. Only Administrators can reset employee passwords.")
                return redirect('dashboard_employee_detail', id=employee.id)

            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()

            if len(new_password) < 6:
                messages.error(request, "New password must be at least 6 characters long.")
                return redirect('dashboard_employee_detail', id=employee.id)

            if new_password != confirm_password:
                messages.error(request, "Passwords do not match.")
                return redirect('dashboard_employee_detail', id=employee.id)

            employee.user.set_password(new_password)
            employee.user.save()

            AuditLog.objects.create(
                user=request.user,
                action='ADMIN_RESET_PASSWORD',
                target_model='User',
                target_id=str(employee.user.id),
                description=f"Admin reset password for employee {employee.user.username}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Password for {employee.user.get_full_name() or employee.user.username} has been reset successfully.")
            return redirect('dashboard_employee_detail', id=employee.id)

        elif action == 'delete_employee':
            if not is_super_admin(profile):
                messages.error(request, "Permission denied. Only Super Administrators can delete employee accounts.")
                return redirect('dashboard_employee_detail', id=employee.id)

            if employee.id == profile.id:
                messages.error(request, "Security violation: you cannot delete your own active administrator account.")
                return redirect('dashboard_employee_detail', id=employee.id)

            emp_name = employee.user.get_full_name() or employee.user.username
            user_obj = employee.user

            # Cleanly dissociate or unlink manager/leader references before deletion
            Department.objects.filter(manager=user_obj).update(manager=None)
            Team.objects.filter(leader=user_obj).update(leader=None)
            EmployeeProfile.objects.filter(supervisor=user_obj).update(supervisor=None)

            employee.delete()
            user_obj.delete()

            AuditLog.objects.create(
                user=request.user,
                action='DELETE_EMPLOYEE',
                target_model='EmployeeProfile',
                target_id=str(id),
                description=f"Permanently deleted employee account for '{emp_name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Employee account '{emp_name}' permanently deleted.")
            return redirect('dashboard_employees')

    update_form = EmployeeUpdateForm(instance=employee, editor_profile=profile)
    all_departments = Department.objects.filter(is_active=True).prefetch_related('sub_departments', 'teams').order_by('name')
    all_supervisors = User.objects.filter(is_active=True).exclude(pk=employee.user_id).order_by('first_name', 'username')

    return render(request, 'dashboard/employee_detail.html', {
        'profile': profile,
        'active_tab': 'employees',
        'page_title': f"{employee.user.get_full_name() or employee.user.username} | Profile",
        'employee': employee,
        'update_form': update_form,
        'all_departments': all_departments,
        'all_supervisors': all_supervisors,
        'can_manage': can_manage,
        'can_change_role_or_dept': can_change_role_or_dept,
        'roles': Role.choices,
        'employment_statuses': EmploymentStatus.choices,
        'availability_statuses': AvailabilityStatus.choices,
    })



# ==============================================================================
# Organization Hierarchy: Departments, Sub-Departments, and Teams
# ==============================================================================
@dashboard_auth_required
def departments_view(request):
    """Department listing, search, and creation for authorized administrators."""
    from django.db.models import Count, Q
    profile = request.employee_profile

    # Handle creation
    if request.method == 'POST':
        if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN]:
            messages.error(request, "Permission denied. Only Administrators can create departments.")
            return redirect('dashboard_departments')

        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip().upper()
        description = request.POST.get('description', '').strip()
        manager_id = request.POST.get('manager_id')

        if not name:
            messages.error(request, "Department name is required.")
            return redirect('dashboard_departments')

        if Department.objects.filter(name__iexact=name).exists():
            messages.error(request, f"Department '{name}' already exists.")
            return redirect('dashboard_departments')

        manager_user = User.objects.filter(pk=manager_id).first() if manager_id else None
        dept = Department.objects.create(
            name=name,
            code=code or name[:6].upper(),
            description=description,
            manager=manager_user,
            is_active=True
        )
        AuditLog.objects.create(
            user=request.user,
            action='CREATE_DEPARTMENT',
            target_model='Department',
            target_id=str(dept.id),
            description=f"Created department '{dept.name}' ({dept.code}).",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        messages.success(request, f"Department '{dept.name}' created successfully.")
        return redirect('dashboard_department_detail', id=dept.id)

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    departments_qs = Department.objects.select_related('manager').annotate(
        sub_dept_count=Count('sub_departments', distinct=True),
        teams_count=Count('teams', distinct=True),
        employees_count=Count('employees', distinct=True)
    )

    if status_filter == 'active':
        departments_qs = departments_qs.filter(is_active=True)
    elif status_filter == 'inactive':
        departments_qs = departments_qs.filter(is_active=False)

    if search_query:
        departments_qs = departments_qs.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    all_managers = User.objects.filter(is_active=True).order_by('first_name', 'username')
    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN]

    return render(request, 'dashboard/departments.html', {
        'profile': profile,
        'active_tab': 'departments',
        'page_title': 'Department Structure',
        'departments': departments_qs,
        'all_managers': all_managers,
        'can_manage': can_manage,
        'search_query': search_query,
        'status_filter': status_filter,
    })


@dashboard_auth_required
def department_detail_view(request, id):
    """Department workspace showing sub-departments, operational teams, and staff members."""
    profile = request.employee_profile
    dept = get_object_or_404(
        Department.objects.select_related('manager'),
        pk=id
    )

    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
        profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == dept.id
    )

    if request.method == 'POST':
        if not can_manage:
            messages.error(request, "Permission denied. You do not have management access for this department.")
            return redirect('dashboard_department_detail', id=dept.id)

        action = request.POST.get('action')

        if action == 'update':
            name = request.POST.get('name', '').strip()
            code = request.POST.get('code', '').strip().upper()
            description = request.POST.get('description', '').strip()
            manager_id = request.POST.get('manager_id')
            is_active = request.POST.get('is_active') == 'true'

            if name:
                dept.name = name
            if code:
                dept.code = code
            dept.description = description
            dept.is_active = is_active
            dept.manager = User.objects.filter(pk=manager_id).first() if manager_id else None
            dept.save()

            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_DEPARTMENT',
                target_model='Department',
                target_id=str(dept.id),
                description=f"Updated department '{dept.name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Department '{dept.name}' updated successfully.")

        elif action == 'add_sub_department':
            sub_name = request.POST.get('name', '').strip()
            sub_code = request.POST.get('code', '').strip().upper()
            sub_desc = request.POST.get('description', '').strip()

            if sub_name:
                sub_dept, created = SubDepartment.objects.get_or_create(
                    department=dept,
                    name=sub_name,
                    defaults={'code': sub_code, 'description': sub_desc, 'is_active': True}
                )
                if created:
                    messages.success(request, f"Sub-department '{sub_name}' added.")
                else:
                    messages.info(request, f"Sub-department '{sub_name}' already exists.")

        elif action == 'delete':
            if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN]:
                messages.error(request, "Only Super Admins or Admins can delete departments.")
                return redirect('dashboard_department_detail', id=dept.id)

            if dept.employees.filter(is_active=True).exists():
                messages.error(request, "Cannot delete department with active assigned employees. Deactivate instead.")
                return redirect('dashboard_department_detail', id=dept.id)

            dept_name = dept.name
            dept.delete()
            AuditLog.objects.create(
                user=request.user,
                action='DELETE_DEPARTMENT',
                target_model='Department',
                target_id=str(id),
                description=f"Deleted department '{dept_name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Department '{dept_name}' deleted.")
            return redirect('dashboard_departments')

        return redirect('dashboard_department_detail', id=dept.id)

    sub_departments = dept.sub_departments.annotate(
        teams_count=models.Count('teams', distinct=True),
        employees_count=models.Count('employees', distinct=True)
    )
    teams = dept.teams.select_related('leader', 'sub_department').annotate(
        members_count=models.Count('members', distinct=True)
    )
    employees = dept.employees.select_related('user', 'team', 'sub_department')
    all_managers = User.objects.filter(is_active=True).order_by('first_name', 'username')

    return render(request, 'dashboard/department_detail.html', {
        'profile': profile,
        'active_tab': 'departments',
        'page_title': f"{dept.name} Department",
        'department': dept,
        'sub_departments': sub_departments,
        'teams': teams,
        'employees': employees,
        'all_managers': all_managers,
        'can_manage': can_manage,
    })


@dashboard_auth_required
def sub_departments_view(request):
    """Sub-department directory with department filtering, search, and creation."""
    from django.db.models import Count, Q
    profile = request.employee_profile

    if request.method == 'POST':
        dept_id = request.POST.get('department_id')
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip().upper()
        description = request.POST.get('description', '').strip()

        dept = get_object_or_404(Department, pk=dept_id)
        can_create = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
            profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == dept.id
        )

        if not can_create:
            messages.error(request, "Permission denied. You cannot create sub-departments in this department.")
            return redirect('dashboard_sub_departments')

        if not name:
            messages.error(request, "Sub-department name is required.")
            return redirect('dashboard_sub_departments')

        sub_dept, created = SubDepartment.objects.get_or_create(
            department=dept,
            name=name,
            defaults={'code': code or name[:6].upper(), 'description': description, 'is_active': True}
        )
        if created:
            AuditLog.objects.create(
                user=request.user,
                action='CREATE_SUB_DEPARTMENT',
                target_model='SubDepartment',
                target_id=str(sub_dept.id),
                description=f"Created sub-department '{sub_dept.name}' in {dept.name}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Sub-department '{name}' created successfully.")
            return redirect('dashboard_sub_department_detail', id=sub_dept.id)
        else:
            messages.info(request, f"Sub-department '{name}' already exists in {dept.name}.")
            return redirect('dashboard_sub_departments')

    dept_filter = request.GET.get('department', '').strip()
    search_query = request.GET.get('q', '').strip()

    sub_departments_qs = SubDepartment.objects.select_related('department').annotate(
        teams_count=Count('teams', distinct=True),
        employees_count=Count('employees', distinct=True)
    )

    if dept_filter:
        sub_departments_qs = sub_departments_qs.filter(department_id=dept_filter)

    if search_query:
        sub_departments_qs = sub_departments_qs.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query) |
            Q(department__name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    departments = Department.objects.filter(is_active=True).order_by('name')
    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER]

    return render(request, 'dashboard/sub_departments.html', {
        'profile': profile,
        'active_tab': 'sub_departments',
        'page_title': 'Sub-Department Units',
        'sub_departments': sub_departments_qs,
        'departments': departments,
        'current_department': dept_filter,
        'search_query': search_query,
        'can_manage': can_manage,
    })


@dashboard_auth_required
def sub_department_detail_view(request, id):
    """Sub-department detail with teams and assigned personnel."""
    profile = request.employee_profile
    sub_dept = get_object_or_404(
        SubDepartment.objects.select_related('department'),
        pk=id
    )

    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
        profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == sub_dept.department_id
    )

    if request.method == 'POST':
        if not can_manage:
            messages.error(request, "Permission denied.")
            return redirect('dashboard_sub_department_detail', id=sub_dept.id)

        action = request.POST.get('action')

        if action == 'update':
            name = request.POST.get('name', '').strip()
            code = request.POST.get('code', '').strip().upper()
            description = request.POST.get('description', '').strip()
            is_active = request.POST.get('is_active') == 'true'

            if name:
                sub_dept.name = name
            if code:
                sub_dept.code = code
            sub_dept.description = description
            sub_dept.is_active = is_active
            sub_dept.save()

            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_SUB_DEPARTMENT',
                target_model='SubDepartment',
                target_id=str(sub_dept.id),
                description=f"Updated sub-department '{sub_dept.name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Sub-department '{sub_dept.name}' updated.")

        elif action == 'add_team':
            team_name = request.POST.get('name', '').strip()
            leader_id = request.POST.get('leader_id')
            leader_user = User.objects.filter(pk=leader_id).first() if leader_id else None

            if team_name:
                team, created = Team.objects.get_or_create(
                    department=sub_dept.department,
                    sub_department=sub_dept,
                    name=team_name,
                    defaults={'leader': leader_user, 'is_active': True}
                )
                if created:
                    messages.success(request, f"Team '{team_name}' created.")
                else:
                    messages.info(request, f"Team '{team_name}' already exists.")

        elif action == 'delete':
            if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN]:
                messages.error(request, "Only Super Admins or Admins can delete sub-departments.")
                return redirect('dashboard_sub_department_detail', id=sub_dept.id)

            sub_name = sub_dept.name
            sub_dept.delete()
            AuditLog.objects.create(
                user=request.user,
                action='DELETE_SUB_DEPARTMENT',
                target_model='SubDepartment',
                target_id=str(id),
                description=f"Deleted sub-department '{sub_name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Sub-department '{sub_name}' deleted.")
            return redirect('dashboard_sub_departments')

        return redirect('dashboard_sub_department_detail', id=sub_dept.id)

    teams = sub_dept.teams.select_related('leader').annotate(
        members_count=models.Count('members', distinct=True)
    )
    employees = sub_dept.employees.select_related('user', 'team')
    all_users = User.objects.filter(is_active=True).order_by('first_name', 'username')

    return render(request, 'dashboard/sub_department_detail.html', {
        'profile': profile,
        'active_tab': 'sub_departments',
        'page_title': f"{sub_dept.name}",
        'sub_department': sub_dept,
        'teams': teams,
        'employees': employees,
        'all_users': all_users,
        'can_manage': can_manage,
    })


@dashboard_auth_required
def teams_view(request):
    """Operational team directory with filtering by department/sub-department and creation."""
    from django.db.models import Count, Q
    profile = request.employee_profile

    if request.method == 'POST':
        dept_id = request.POST.get('department_id')
        sub_dept_id = request.POST.get('sub_department_id')
        name = request.POST.get('name', '').strip()
        leader_id = request.POST.get('leader_id')

        dept = get_object_or_404(Department, pk=dept_id)
        sub_dept = SubDepartment.objects.filter(pk=sub_dept_id, department=dept).first() if sub_dept_id else None
        leader_user = User.objects.filter(pk=leader_id).first() if leader_id else None

        can_create = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
            profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == dept.id
        )

        if not can_create:
            messages.error(request, "Permission denied. You cannot create teams in this department.")
            return redirect('dashboard_teams')

        if not name:
            messages.error(request, "Team name is required.")
            return redirect('dashboard_teams')

        team, created = Team.objects.get_or_create(
            department=dept,
            sub_department=sub_dept,
            name=name,
            defaults={'leader': leader_user, 'is_active': True}
        )
        if created:
            AuditLog.objects.create(
                user=request.user,
                action='CREATE_TEAM',
                target_model='Team',
                target_id=str(team.id),
                description=f"Created team '{team.name}' in {dept.name}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Team '{name}' created successfully.")
            return redirect('dashboard_team_detail', id=team.id)
        else:
            messages.info(request, f"Team '{name}' already exists.")
            return redirect('dashboard_teams')

    dept_filter = request.GET.get('department', '').strip()
    search_query = request.GET.get('q', '').strip()

    teams_qs = Team.objects.select_related('department', 'sub_department', 'leader').annotate(
        members_count=Count('members', distinct=True)
    )

    if dept_filter:
        teams_qs = teams_qs.filter(department_id=dept_filter)

    if search_query:
        teams_qs = teams_qs.filter(
            Q(name__icontains=search_query) |
            Q(department__name__icontains=search_query) |
            Q(leader__first_name__icontains=search_query) |
            Q(leader__username__icontains=search_query)
        )

    departments = Department.objects.filter(is_active=True).prefetch_related('sub_departments').order_by('name')
    all_users = User.objects.filter(is_active=True).order_by('first_name', 'username')
    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER]

    return render(request, 'dashboard/teams.html', {
        'profile': profile,
        'active_tab': 'teams',
        'page_title': 'Operational Teams',
        'teams': teams_qs,
        'departments': departments,
        'all_users': all_users,
        'current_department': dept_filter,
        'search_query': search_query,
        'can_manage': can_manage,
    })


@dashboard_auth_required
def team_detail_view(request, id):
    """Team workspace showing assigned staff members, duty leader, and operational scope."""
    profile = request.employee_profile
    team = get_object_or_404(
        Team.objects.select_related('department', 'sub_department', 'leader'),
        pk=id
    )

    can_manage = profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or (
        profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == team.department_id
    ) or (
        profile.role == Role.TEAM_LEADER and team.leader_id == profile.user_id
    )

    if request.method == 'POST':
        if not can_manage:
            messages.error(request, "Permission denied.")
            return redirect('dashboard_team_detail', id=team.id)

        action = request.POST.get('action')

        if action == 'update':
            name = request.POST.get('name', '').strip()
            sub_dept_id = request.POST.get('sub_department_id')
            leader_id = request.POST.get('leader_id')
            is_active = request.POST.get('is_active') == 'true'

            if name:
                team.name = name
            team.sub_department = SubDepartment.objects.filter(pk=sub_dept_id, department=team.department).first() if sub_dept_id else None
            team.leader = User.objects.filter(pk=leader_id).first() if leader_id else None
            team.is_active = is_active
            team.save()

            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_TEAM',
                target_model='Team',
                target_id=str(team.id),
                description=f"Updated team '{team.name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Team '{team.name}' updated.")

        elif action == 'add_member':
            employee_id = request.POST.get('employee_id')
            if employee_id:
                emp = EmployeeProfile.objects.filter(pk=employee_id).first()
                if emp:
                    emp.team = team
                    emp.department = team.department
                    if team.sub_department:
                        emp.sub_department = team.sub_department
                    emp.save()
                    messages.success(request, f"Added {emp.user.get_full_name() or emp.user.username} to {team.name}.")

        elif action == 'remove_member':
            employee_id = request.POST.get('employee_id')
            if employee_id:
                emp = EmployeeProfile.objects.filter(pk=employee_id, team=team).first()
                if emp:
                    emp.team = None
                    emp.save()
                    messages.info(request, f"Removed {emp.user.get_full_name() or emp.user.username} from {team.name}.")

        elif action == 'delete':
            if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER]:
                messages.error(request, "Permission denied to delete team.")
                return redirect('dashboard_team_detail', id=team.id)

            team_name = team.name
            team.delete()
            AuditLog.objects.create(
                user=request.user,
                action='DELETE_TEAM',
                target_model='Team',
                target_id=str(id),
                description=f"Deleted team '{team_name}'.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Team '{team_name}' deleted.")
            return redirect('dashboard_teams')

        return redirect('dashboard_team_detail', id=team.id)

    members = team.members.select_related('user', 'department', 'sub_department')
    sub_departments = team.department.sub_departments.filter(is_active=True)
    all_users = User.objects.filter(is_active=True).order_by('first_name', 'username')
    available_employees = EmployeeProfile.objects.filter(
        is_active=True,
        department=team.department
    ).exclude(team=team).select_related('user')

    return render(request, 'dashboard/team_detail.html', {
        'profile': profile,
        'active_tab': 'teams',
        'page_title': f"{team.name}",
        'team': team,
        'members': members,
        'sub_departments': sub_departments,
        'all_users': all_users,
        'available_employees': available_employees,
        'can_manage': can_manage,
    })


@dashboard_auth_required
def customers_view(request):
    """
    Customer Directory, Client Accounts, and Newsletter Audience Dashboard.
    Supports search, VIP tier filtering, new customer profile creation, and metrics.
    """
    profile = request.employee_profile

    # -----------------------------------------------------------------------
    # RBAC access control: restrict who can access the customer directory.
    # Employees and Interns should not have broad CRM access to all customers.
    # -----------------------------------------------------------------------
    customer_access_roles = [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER, Role.TEAM_LEADER]
    can_create_customer = profile.role in [Role.SUPER_ADMIN, Role.ADMIN]
    # Full-list read access is limited to managers and above; Employees/Interns
    # will only see customers linked to their own assigned enquiries.
    has_full_customer_access = profile.role in customer_access_roles

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_customer':
            if not can_create_customer:
                messages.error(request, "Permission denied. Only Administrators can create customer profiles.")
                return redirect('dashboard_customers')
            full_name = request.POST.get('full_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone = request.POST.get('phone', '').strip()
            company_name = request.POST.get('company_name', '').strip()
            city_country = request.POST.get('city_country', '').strip()
            vip_tier = request.POST.get('vip_tier', VIPTier.STANDARD)
            notes = request.POST.get('notes', '').strip()

            if not full_name or not email:
                messages.error(request, "Full name and email address are required.")
                return redirect('dashboard_customers')

            # Check for existing customer
            if Customer.objects.filter(email__iexact=email).exists():
                messages.warning(request, f"Customer with email '{email}' already exists in CRM.")
                return redirect('dashboard_customers')

            customer = Customer.objects.create(
                full_name=full_name,
                email=email,
                phone=phone,
                company_name=company_name,
                city_country=city_country,
                vip_tier=vip_tier if vip_tier in dict(VIPTier.choices) else VIPTier.STANDARD,
                notes=notes,
            )

            AuditLog.objects.create(
                user=request.user,
                action='CREATE_CUSTOMER',
                target_model='Customer',
                target_id=str(customer.id),
                description=f"Created customer profile {customer.customer_number} ({customer.full_name}).",
                ip_address=request.META.get('REMOTE_ADDR')
            )

            messages.success(request, f"Customer '{customer.full_name}' ({customer.customer_number}) created successfully.")
            return redirect('dashboard_customer_detail', id=customer.id)

    # Search & Filtering
    search_query = request.GET.get('q', '').strip()
    tier_filter = request.GET.get('tier', '').strip()

    customers_qs = Customer.objects.filter(is_active=True).prefetch_related('enquiries')

    # Apply role-based scoping to the customer queryset
    if has_full_customer_access:
        pass  # Full CRM access for managers and above
    else:
        # Employees and Interns see only customers linked to their own assigned enquiries
        my_customer_ids = CustomerEnquiry.objects.filter(
            assigned_employee=profile
        ).values_list('customer_id', flat=True).distinct()
        customers_qs = customers_qs.filter(pk__in=my_customer_ids)

    if search_query:
        customers_qs = customers_qs.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(company_name__icontains=search_query) |
            Q(customer_number__icontains=search_query) |
            Q(city_country__icontains=search_query)
        )

    if tier_filter and tier_filter in dict(VIPTier.choices):
        customers_qs = customers_qs.filter(vip_tier=tier_filter)

    # Metrics
    total_customers_count = Customer.objects.filter(is_active=True).count()
    vip_customers_count = Customer.objects.filter(is_active=True, vip_tier__in=[VIPTier.GOLD, VIPTier.PLATINUM_VIP]).count()
    active_inquiries_count = CustomerEnquiry.objects.exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED, EnquiryStatus.CANCELLED]).count()
    subscribers = NewsletterSubscriber.objects.all()[:50]
    subscribers_count = NewsletterSubscriber.objects.count()

    return render(request, 'dashboard/customers.html', {
        'profile': profile,
        'active_tab': 'customers',
        'page_title': 'Customer & Client Management',
        'customers': customers_qs[:100],
        'subscribers': subscribers,
        'total_customers_count': total_customers_count,
        'vip_customers_count': vip_customers_count,
        'active_inquiries_count': active_inquiries_count,
        'subscribers_count': subscribers_count,
        'search_query': search_query,
        'current_tier': tier_filter,
    })


@dashboard_auth_required
def customer_detail_view(request, id):
    """
    Detailed profile view for a specific Customer record with complete booking history,
    VIP tier adjustments, contact updates, and quick case creation.
    """
    profile = request.employee_profile
    customer = get_object_or_404(Customer, pk=id)

    # -----------------------------------------------------------------------
    # Server-side authorization: block unauthorized access even via direct URL.
    # -----------------------------------------------------------------------
    can_view_customer = False
    if is_admin(profile):
        can_view_customer = True
    elif profile.role in [Role.DEPARTMENT_MANAGER, Role.TEAM_LEADER]:
        can_view_customer = True
    else:
        # Employees and Interns: only see customers from their own enquiries
        has_linked_enquiry = CustomerEnquiry.objects.filter(
            assigned_employee=profile,
            customer=customer
        ).exists()
        if not has_linked_enquiry and customer.email:
            # Also allow if they're the assigned employee on any enquiry for this email
            has_linked_enquiry = CustomerEnquiry.objects.filter(
                assigned_employee=profile,
                email__iexact=customer.email
            ).exists()
        can_view_customer = has_linked_enquiry

    if not can_view_customer:
        messages.error(request, 'Permission denied. You do not have access to this customer record.')
        return redirect('dashboard_customers')

    can_edit_customer = profile.role in [Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER]

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_customer':
            customer.full_name = request.POST.get('full_name', customer.full_name).strip()
            customer.email = request.POST.get('email', customer.email).strip().lower()
            customer.phone = request.POST.get('phone', '').strip()
            customer.company_name = request.POST.get('company_name', '').strip()
            customer.city_country = request.POST.get('city_country', '').strip()
            vip_tier = request.POST.get('vip_tier', customer.vip_tier)
            if vip_tier in dict(VIPTier.choices):
                customer.vip_tier = vip_tier
            customer.notes = request.POST.get('notes', '').strip()
            customer.save()

            AuditLog.objects.create(
                user=request.user,
                action='UPDATE_CUSTOMER',
                target_model='Customer',
                target_id=str(customer.id),
                description=f"Updated profile for customer {customer.customer_number} ({customer.full_name}).",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Customer profile for '{customer.full_name}' updated.")
            return redirect('dashboard_customer_detail', id=customer.id)

        elif action == 'create_enquiry_for_customer':
            from .enquiry_service import create_customer_enquiry
            enquiry_type = request.POST.get('enquiry_type', EnquiryType.GENERAL_CONTACT)
            priority = request.POST.get('priority', EnquiryPriority.MEDIUM)
            subject = request.POST.get('subject', '').strip()
            destination = request.POST.get('destination', '').strip()
            travel_date = request.POST.get('travel_date') or None
            message = request.POST.get('message', '').strip()

            enquiry = create_customer_enquiry(
                full_name=customer.full_name,
                email=customer.email,
                phone=customer.phone or '0000000000',
                message=message,
                enquiry_type=enquiry_type,
                subject=subject,
                destination=destination,
                company_name=customer.company_name,
                city_country=customer.city_country,
                travel_date=travel_date,
                priority=priority,
                ip_address=request.META.get('REMOTE_ADDR'),
                source_url=request.build_absolute_uri(),
            )
            messages.success(request, f"Enquiry {enquiry.enquiry_number} created and assigned automatically.")
            return redirect('dashboard_customer_detail', id=customer.id)

        elif action == 'toggle_active':
            if not can_edit_customer:
                messages.error(request, "Permission denied.")
                return redirect('dashboard_customer_detail', id=customer.id)

            customer.is_active = not customer.is_active
            customer.save()
            state_str = "activated" if customer.is_active else "deactivated"
            AuditLog.objects.create(
                user=request.user,
                action='TOGGLE_CUSTOMER_STATUS',
                target_model='Customer',
                target_id=str(customer.id),
                description=f"Set customer '{customer.full_name}' active state to {customer.is_active}.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Customer '{customer.full_name}' has been {state_str}.")
            return redirect('dashboard_customer_detail', id=customer.id)

        elif action == 'delete_customer':
            if profile.role not in [Role.SUPER_ADMIN, Role.ADMIN]:
                messages.error(request, "Permission denied. Only Administrators can delete customer records.")
                return redirect('dashboard_customer_detail', id=customer.id)

            cust_name = customer.full_name
            cust_number = customer.customer_number
            customer.delete()
            AuditLog.objects.create(
                user=request.user,
                action='DELETE_CUSTOMER',
                target_model='Customer',
                target_id=str(id),
                description=f"Deleted customer record {cust_number} ({cust_name}).",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, f"Customer '{cust_name}' ({cust_number}) deleted successfully.")
            return redirect('dashboard_customers')

    enquiries = customer.enquiries.select_related('assigned_employee__user', 'target_department').all()
    documents = customer.documents.select_related('uploaded_by').all()

    return render(request, 'dashboard/customer_detail.html', {
        'profile': profile,
        'active_tab': 'customers',
        'page_title': f"Customer: {customer.full_name}",
        'customer': customer,
        'enquiries': enquiries,
        'documents': documents,
        'document_types': DocumentType.choices,
        'total_enquiries_count': customer.get_total_enquiries(),
        'active_enquiries_count': customer.get_active_enquiries(),
        'completed_enquiries_count': customer.get_completed_enquiries(),
    })


@dashboard_auth_required
@require_manager_access
def reports_view(request):
    """
    Central Executive & Management Analytics Suite.
    Generates multidimensional reports on Customer Enquiries, Workload Distribution,
    Assignment Efficiencies, Completion Rates, Response Times, and Transfer Approvals.
    """
    import csv
    from datetime import datetime, timedelta
    from django.http import HttpResponse

    profile = request.employee_profile
    user = request.user

    # 1. Base Querysets with Role Scoping
    enquiries_qs = CustomerEnquiry.objects.select_related(
        'assigned_employee__user', 'target_department', 'sub_department', 'assigned_team'
    ).all()

    logs_qs = AssignmentLog.objects.select_related(
        'enquiry', 'employee__user', 'matched_department', 'matched_team'
    ).all()

    transfers_qs = TransferRequest.objects.select_related(
        'enquiry', 'current_employee__user', 'target_employee__user', 'target_department'
    ).all()

    employees_qs = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
    departments_qs = Department.objects.filter(is_active=True)
    teams_qs = Team.objects.filter(is_active=True)

    if is_admin(profile):
        pass  # Super Admin and Admin have organization-wide reporting access
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        d_id = profile.department_id
        enquiries_qs = enquiries_qs.filter(
            Q(target_department_id=d_id) | Q(assigned_employee__department_id=d_id)
        )
        logs_qs = logs_qs.filter(
            Q(matched_department_id=d_id) | Q(employee__department_id=d_id)
        )
        transfers_qs = transfers_qs.filter(
            Q(current_employee__department_id=d_id) | Q(target_department_id=d_id)
        )
        employees_qs = employees_qs.filter(department_id=d_id)
        departments_qs = departments_qs.filter(id=d_id)
        teams_qs = teams_qs.filter(department_id=d_id)

    # 2. Date Filtering
    range_param = request.GET.get('range', 'all').strip()
    now = timezone.now()
    date_from = None

    if range_param == 'today':
        date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif range_param == '7d':
        date_from = now - timedelta(days=7)
    elif range_param == '30d':
        date_from = now - timedelta(days=30)
    elif range_param == 'this_year':
        date_from = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    if date_from:
        enquiries_qs = enquiries_qs.filter(created_at__gte=date_from)
        logs_qs = logs_qs.filter(assigned_at__gte=date_from)
        transfers_qs = transfers_qs.filter(created_at__gte=date_from)

    # Department / Team / Type / Status Filters
    dept_filter = request.GET.get('department', '').strip()
    team_filter = request.GET.get('team', '').strip()
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if dept_filter and is_admin(profile):
        enquiries_qs = enquiries_qs.filter(target_department_id=dept_filter)
        logs_qs = logs_qs.filter(matched_department_id=dept_filter)
    if team_filter:
        enquiries_qs = enquiries_qs.filter(assigned_team_id=team_filter)
        logs_qs = logs_qs.filter(matched_team_id=team_filter)
    if type_filter:
        enquiries_qs = enquiries_qs.filter(enquiry_type=type_filter)
    if status_filter:
        enquiries_qs = enquiries_qs.filter(status=status_filter)

    # 3. CSV Export Generation
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="flyway_operational_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'Enquiry Number', 'Customer Name', 'Email', 'Phone', 'Type', 'Department', 'Sub-Department',
            'Team', 'Assigned Employee', 'Status', 'Priority', 'Follow Up Date', 'Created At'
        ])
        for eq in enquiries_qs:
            writer.writerow([
                eq.enquiry_number,
                eq.full_name,
                eq.email,
                eq.phone,
                eq.get_enquiry_type_display(),
                eq.target_department.name if eq.target_department else '',
                eq.sub_department.name if eq.sub_department else '',
                eq.assigned_team.name if eq.assigned_team else '',
                eq.assigned_employee.user.username if eq.assigned_employee else 'Unassigned',
                eq.get_status_display(),
                eq.get_priority_display(),
                eq.follow_up_date.strftime('%Y-%m-%d') if eq.follow_up_date else '',
                eq.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        return response

    # 4. Multidimensional Metrics Computation
    total_enquiries = enquiries_qs.count()
    completed_enquiries = enquiries_qs.filter(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count()
    active_enquiries = enquiries_qs.exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED, EnquiryStatus.CANCELLED]).count()
    cancelled_enquiries = enquiries_qs.filter(status=EnquiryStatus.CANCELLED).count()

    completion_rate = round((completed_enquiries / total_enquiries * 100), 1) if total_enquiries > 0 else 0.0

    # Type & Service Breakdown
    type_breakdown = []
    for t_val, t_lbl in EnquiryType.choices:
        cnt = enquiries_qs.filter(enquiry_type=t_val).count()
        if cnt > 0:
            type_breakdown.append({
                'key': t_val,
                'label': t_lbl,
                'count': cnt,
                'pct': round((cnt / total_enquiries * 100), 1) if total_enquiries > 0 else 0
            })
    type_breakdown.sort(key=lambda x: x['count'], reverse=True)

    # Status Breakdown
    status_breakdown = []
    for s_val, s_lbl in EnquiryStatus.choices:
        cnt = enquiries_qs.filter(status=s_val).count()
        status_breakdown.append({
            'key': s_val,
            'label': s_lbl,
            'count': cnt,
            'pct': round((cnt / total_enquiries * 100), 1) if total_enquiries > 0 else 0
        })

    # Priority Breakdown
    priority_breakdown = []
    for p_val, p_lbl in EnquiryPriority.choices:
        cnt = enquiries_qs.filter(priority=p_val).count()
        priority_breakdown.append({
            'key': p_val,
            'label': p_lbl,
            'count': cnt,
            'pct': round((cnt / total_enquiries * 100), 1) if total_enquiries > 0 else 0
        })

    # Assignment Strategy & Efficiency Metrics
    total_logs = logs_qs.count()
    auto_count = logs_qs.filter(assignment_method='automatic').count()
    manual_count = logs_qs.filter(assignment_method='manual').count()
    override_count = logs_qs.filter(assignment_method='override').count()
    transfer_log_count = logs_qs.filter(assignment_method='transfer').count()

    assignment_stats = {
        'total': total_logs,
        'automatic': auto_count,
        'manual': manual_count,
        'override': override_count,
        'transfer': transfer_log_count,
        'auto_pct': round((auto_count / total_logs * 100), 1) if total_logs > 0 else 0.0,
    }

    # Department Workload & Headroom Matrix
    dept_workloads = []
    for d in departments_qs:
        d_staff = employees_qs.filter(department=d)
        d_total_capacity = sum(emp.capacity for emp in d_staff)
        d_active_cases = enquiries_qs.filter(
            Q(target_department=d) | Q(assigned_employee__department=d)
        ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count()
        d_utilization = round((d_active_cases / d_total_capacity * 100), 1) if d_total_capacity > 0 else 0.0

        dept_workloads.append({
            'department': d,
            'staff_count': d_staff.count(),
            'total_capacity': d_total_capacity,
            'active_cases': d_active_cases,
            'utilization_pct': d_utilization,
            'available_slots': max(0, d_total_capacity - d_active_cases)
        })

    # Team Workload Matrix
    team_workloads = []
    for t in teams_qs:
        t_staff = employees_qs.filter(team=t)
        t_capacity = sum(emp.capacity for emp in t_staff)
        t_active = enquiries_qs.filter(
            Q(assigned_team=t) | Q(assigned_employee__team=t)
        ).exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count()
        t_util = round((t_active / t_capacity * 100), 1) if t_capacity > 0 else 0.0

        team_workloads.append({
            'team': t,
            'staff_count': t_staff.count(),
            'total_capacity': t_capacity,
            'active_cases': t_active,
            'utilization_pct': t_util,
            'available_slots': max(0, t_capacity - t_active)
        })

    # Staff Workload Scores
    staff_roster = []
    for emp in employees_qs:
        active_count = emp.get_active_assignments_count()
        staff_roster.append({
            'employee': emp,
            'active_count': active_count,
            'capacity': emp.capacity,
            'headroom': emp.get_available_capacity(),
            'score': emp.get_workload_score(),
            'is_overloaded': emp.is_overloaded(),
            'is_at_capacity': emp.is_at_capacity(),
        })
    staff_roster.sort(key=lambda x: x['score'], reverse=True)

    overloaded_staff_count = sum(1 for s in staff_roster if s['is_overloaded'])
    at_capacity_staff_count = sum(1 for s in staff_roster if s['is_at_capacity'])

    # Transfer & Approval Statistics
    total_transfers = transfers_qs.count()
    pending_transfers = transfers_qs.filter(status=TransferRequestStatus.PENDING).count()
    approved_transfers = transfers_qs.filter(status=TransferRequestStatus.APPROVED).count()
    rejected_transfers = transfers_qs.filter(status=TransferRequestStatus.REJECTED).count()
    actioned_transfers = approved_transfers + rejected_transfers
    approval_rate = round((approved_transfers / actioned_transfers * 100), 1) if actioned_transfers > 0 else 0.0

    transfer_stats = {
        'total': total_transfers,
        'pending': pending_transfers,
        'approved': approved_transfers,
        'rejected': rejected_transfers,
        'approval_rate': approval_rate,
    }

    # Response & Follow-up Compliance
    follow_ups_total = enquiries_qs.filter(follow_up_date__isnull=False).count()
    follow_ups_pending = enquiries_qs.filter(
        follow_up_date__gte=timezone.now().date(),
        status__in=[EnquiryStatus.IN_PROGRESS, EnquiryStatus.FOLLOW_UP, EnquiryStatus.ASSIGNED]
    ).count()
    urgent_cases = enquiries_qs.filter(priority=EnquiryPriority.URGENT).count()

    # Predictive Intelligence & Agent Performance KPI Leaderboard
    active_dept_obj = None
    if dept_filter and is_admin(profile):
        active_dept_obj = Department.objects.filter(id=dept_filter).first()
    elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
        active_dept_obj = profile.department

    sla_forecast = calculate_sla_forecast(active_dept_obj)
    speed_and_csat = calculate_resolution_speed_and_csat(active_dept_obj)
    kpi_leaderboard = get_employee_kpi_leaderboard(active_dept_obj)

    context = {
        'profile': profile,
        'active_tab': 'reports',
        'page_title': 'Operational Analytics & Reports',
        'total_enquiries': total_enquiries,
        'completed_enquiries': completed_enquiries,
        'active_enquiries': active_enquiries,
        'cancelled_enquiries': cancelled_enquiries,
        'completion_rate': completion_rate,
        'type_breakdown': type_breakdown,
        'status_breakdown': status_breakdown,
        'priority_breakdown': priority_breakdown,
        'assignment_stats': assignment_stats,
        'dept_workloads': dept_workloads,
        'team_workloads': team_workloads,
        'staff_roster': staff_roster[:15],
        'overloaded_staff_count': overloaded_staff_count,
        'at_capacity_staff_count': at_capacity_staff_count,
        'transfer_stats': transfer_stats,
        'follow_ups_total': follow_ups_total,
        'follow_ups_pending': follow_ups_pending,
        'urgent_cases': urgent_cases,
        'departments': departments_qs,
        'teams': teams_qs,
        'current_range': range_param,
        'current_department': dept_filter,
        'current_team': team_filter,
        'current_type': type_filter,
        'current_status': status_filter,
        'sla_forecast': sla_forecast,
        'speed_and_csat': speed_and_csat,
        'kpi_leaderboard': kpi_leaderboard,
    }
    return render(request, 'dashboard/reports.html', context)


@dashboard_auth_required
def notifications_view(request):
    """Internal dashboard notification center with read/unread filtering, batch actions, and routing links."""
    from .models import Notification, NotificationType

    if request.method == 'POST':
        action = request.POST.get('action')
        notification_id = request.POST.get('notification_id')

        if action == 'mark_read' and notification_id:
            notif = Notification.objects.filter(pk=notification_id, recipient=request.user).first()
            if notif:
                notif.mark_as_read()
                messages.success(request, "Notification marked as read.")
        elif action == 'mark_all_read':
            unread_qs = Notification.objects.filter(recipient=request.user, is_read=False)
            count = unread_qs.count()
            unread_qs.update(is_read=True, read_at=timezone.now())
            messages.success(request, f"Marked {count} notifications as read.")
        elif action == 'delete' and notification_id:
            Notification.objects.filter(pk=notification_id, recipient=request.user).delete()
            messages.success(request, "Notification dismissed.")

        return redirect('dashboard_notifications')

    status_filter = request.GET.get('status', '').strip()
    type_filter = request.GET.get('type', '').strip()

    notifications_qs = Notification.objects.filter(recipient=request.user).select_related('sender')

    if status_filter == 'unread':
        notifications_qs = notifications_qs.filter(is_read=False)
    elif status_filter == 'read':
        notifications_qs = notifications_qs.filter(is_read=True)

    if type_filter:
        notifications_qs = notifications_qs.filter(notification_type=type_filter)

    total_count = Notification.objects.filter(recipient=request.user).count()
    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    read_count = total_count - unread_count

    return render(request, 'dashboard/notifications.html', {
        'profile': request.employee_profile,
        'active_tab': 'notifications',
        'page_title': 'Notification Center',
        'notifications': notifications_qs,
        'total_count': total_count,
        'unread_count': unread_count,
        'read_count': read_count,
        'current_status': status_filter,
        'current_type': type_filter,
        'type_choices': NotificationType.choices,
    })


@dashboard_auth_required
def profile_view(request):
    profile = request.employee_profile
    user = request.user

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone = request.POST.get('phone', '').strip()
            job_title = request.POST.get('job_title', '').strip()
            skills = request.POST.get('skills', '').strip()
            bio = request.POST.get('bio', '').strip()

            if email:
                # Check email uniqueness except for current user
                if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
                    messages.error(request, f"Email address '{email}' is already in use by another account.")
                    return redirect('dashboard_profile')
                user.email = email

            user.first_name = first_name
            user.last_name = last_name
            user.save()

            if profile:
                profile.phone = phone
                if job_title:
                    profile.job_title = job_title
                profile.skills = skills
                profile.bio = bio
                profile.save()

            AuditLog.objects.create(
                user=user,
                action='UPDATE_OWN_PROFILE',
                target_model='EmployeeProfile',
                target_id=str(profile.id) if profile else str(user.id),
                description="Updated personal account details and profile information.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, "Your profile has been updated successfully.")
            return redirect('dashboard_profile')

        elif action == 'change_password':
            old_password = request.POST.get('old_password', '').strip()
            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()

            if not user.check_password(old_password):
                messages.error(request, "Current password is incorrect.")
                return redirect('dashboard_profile')

            if len(new_password) < 6:
                messages.error(request, "New password must be at least 6 characters long.")
                return redirect('dashboard_profile')

            if new_password != confirm_password:
                messages.error(request, "New password and confirmation do not match.")
                return redirect('dashboard_profile')

            user.set_password(new_password)
            user.save()
            update_session_auth_hash(request, user)

            AuditLog.objects.create(
                user=user,
                action='CHANGE_PASSWORD',
                target_model='User',
                target_id=str(user.id),
                description="Changed personal account password.",
                ip_address=request.META.get('REMOTE_ADDR')
            )
            messages.success(request, "Your password has been changed successfully.")
            return redirect('dashboard_profile')

    return render(request, 'dashboard/profile.html', {
        'profile': profile,
        'active_tab': 'profile',
        'page_title': 'My Profile',
    })


@dashboard_auth_required
@require_admin_access
def settings_view(request):
    """
    Enterprise Platform Settings, Email Provider Configuration,
    Diagnostic Email Tool, and Administrative Audit Trail Workspace.
    """
    profile = request.employee_profile
    if not is_admin(profile):
        messages.error(request, "Access Denied: Only administrators can configure system settings.")
        return redirect('dashboard_home')

    setting = SystemSetting.get_settings()
    from .forms import SystemSettingsForm
    from .email_service import EmailService
    from .audit_service import log_audit_event

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_settings':
            reason = request.POST.get('reason', 'Administrative settings adjustment').strip()
            db_setting = SystemSetting.objects.get(id=setting.id)
            form = SystemSettingsForm(request.POST, instance=setting)
            if form.is_valid():
                changed_fields = form.changed_data
                old_values = {f: getattr(db_setting, f) for f in changed_fields}
                saved_setting = form.save(commit=False)
                saved_setting.updated_by = request.user
                saved_setting.save()

                for f in changed_fields:
                    old_val = old_values[f]
                    new_val = getattr(saved_setting, f)
                    log_audit_event(
                        user=request.user,
                        action='SETTING_UPDATE',
                        target_model='SystemSetting',
                        target_id=str(saved_setting.id),
                        description=f"Updated parameter '{f}' from '{old_val}' to '{new_val}'.",
                        previous_value=str(old_val),
                        new_value=str(new_val),
                        reason=reason,
                        request=request
                    )

                if changed_fields:
                    log_audit_event(
                        user=request.user,
                        action='SETTINGS_CHANGE',
                        target_model='SystemSetting',
                        target_id=str(saved_setting.id),
                        description=f"Administrative system settings modified by {request.user.username}.",
                        previous_value="Previous Configuration",
                        new_value=f"Updated fields: {', '.join(changed_fields)}",
                        reason=reason,
                        request=request
                    )

                messages.success(
                    request,
                    f"System settings updated successfully. ({len(changed_fields)} parameter{'s' if len(changed_fields) != 1 else ''} saved)"
                )
                return redirect('dashboard_settings')
            else:
                # Do NOT save invalid values, do NOT create false success audit event
                first_err = next(iter(form.errors.values()))[0] if form.errors else "Invalid settings provided."
                messages.error(request, f"Error updating settings: {first_err}")
                provider_status = EmailService.get_provider_status()
                recent_setting_logs = AuditLog.objects.filter(target_model='SystemSetting').order_by('-created_at')[:8]
                return render(request, 'dashboard/settings.html', {
                    'profile': profile,
                    'active_tab': 'settings',
                    'page_title': 'System Settings',
                    'setting': setting,
                    'form': form,
                    'provider_status': provider_status,
                    'recent_setting_logs': recent_setting_logs,
                })

        elif action == 'send_test_email':
            test_email = request.POST.get('test_recipient', '').strip() or request.user.email
            if not test_email:
                messages.error(request, "Please enter a valid recipient email address.")
            else:
                result = EmailService.send_test_email(test_email)
                if result['success']:
                    if result['is_dev_mode']:
                        messages.warning(request, result['message'])
                    else:
                        messages.success(request, result['message'])
                else:
                    messages.error(request, result['message'])

                log_audit_event(
                    user=request.user,
                    action='TEST_EMAIL_DISPATCH',
                    target_model='SystemSetting',
                    target_id=str(setting.id),
                    description=f"Admin test email triggered for {test_email} using provider {result['provider'].upper()}.",
                    previous_value='',
                    new_value=f"Recipient: {test_email}, DevMode: {result['is_dev_mode']}",
                    reason="Administrative Email System Diagnostic",
                    request=request
                )
                return redirect('dashboard_settings')

    form = SystemSettingsForm(instance=setting)
    provider_status = EmailService.get_provider_status()
    recent_setting_logs = AuditLog.objects.filter(target_model='SystemSetting').order_by('-created_at')[:8]

    return render(request, 'dashboard/settings.html', {
        'profile': profile,
        'active_tab': 'settings',
        'page_title': 'System Settings',
        'setting': setting,
        'form': form,
        'provider_status': provider_status,
        'recent_setting_logs': recent_setting_logs,
    })


@dashboard_auth_required
@require_admin_access
def audit_logs_view(request):
    """
    Enterprise Audit History, Activity Tracking & Compliance Workspace.
    Tracks user sessions, employee edits, role escalations, assignments, transfers,
    enquiry status mutations, and security events with previous/new state diffs.
    """
    import csv
    from django.http import HttpResponse

    profile = request.employee_profile
    logs_qs = AuditLog.objects.select_related('user').all()

    # Search & Filtering
    action_filter = request.GET.get('action_type', '').strip()
    model_filter = request.GET.get('model_type', '').strip()
    user_filter = request.GET.get('user_id', '').strip()
    search_query = request.GET.get('q', '').strip()
    range_param = request.GET.get('range', 'all').strip()

    if action_filter:
        logs_qs = logs_qs.filter(action=action_filter.upper())
    if model_filter:
        logs_qs = logs_qs.filter(target_model__icontains=model_filter)
    if user_filter:
        logs_qs = logs_qs.filter(user_id=user_filter)
    if search_query:
        logs_qs = logs_qs.filter(
            Q(description__icontains=search_query) |
            Q(reason__icontains=search_query) |
            Q(previous_value__icontains=search_query) |
            Q(new_value__icontains=search_query) |
            Q(action__icontains=search_query) |
            Q(target_model__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )

    if range_param == 'today':
        logs_qs = logs_qs.filter(created_at__gte=timezone.now().replace(hour=0, minute=0, second=0, microsecond=0))
    elif range_param == '7d':
        logs_qs = logs_qs.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif range_param == '30d':
        logs_qs = logs_qs.filter(created_at__gte=timezone.now() - timedelta(days=30))

    # CSV Export
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="flyway_audit_trail_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Timestamp', 'User', 'Action', 'Target Model', 'Target ID', 'Description', 'Previous Value', 'New Value', 'Reason', 'IP Address'])
        for log in logs_qs[:500]:
            writer.writerow([
                log.id,
                log.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                log.user.username if log.user else 'System',
                log.action,
                log.target_model,
                log.target_id,
                log.description,
                log.previous_value,
                log.new_value,
                log.reason,
                log.ip_address or ''
            ])
        return response

    # Metric Counters
    total_logs = logs_qs.count()
    security_count = logs_qs.filter(action__in=['LOGIN', 'LOGOUT', 'FAILED_LOGIN', 'PASSWORD_CHANGE']).count()
    assignment_count = logs_qs.filter(action__in=['ASSIGN_ENQUIRY', 'REASSIGN_ENQUIRY', 'AUTO_ASSIGN', 'MANUAL_REASSIGN']).count()
    transfer_count = logs_qs.filter(action__in=['TRANSFER_REQUEST', 'TRANSFER_APPROVE', 'TRANSFER_REJECT', 'REDISTRIBUTE_WORKLOAD']).count()
    admin_count = logs_qs.filter(action__in=['CREATE_EMPLOYEE', 'UPDATE_EMPLOYEE', 'ROLE_CHANGE', 'CREATE_DEPARTMENT', 'SETTINGS_CHANGE']).count()

    # Distinct actions & models for filters
    action_types = AuditLog.objects.values_list('action', flat=True).distinct()[:20]
    model_types = AuditLog.objects.exclude(target_model='').values_list('target_model', flat=True).distinct()[:15]
    all_users = User.objects.filter(is_active=True).order_by('username')

    # Paginated/Limited Slice
    logs_slice = logs_qs[:100]

    return render(request, 'dashboard/audit_logs.html', {
        'profile': profile,
        'active_tab': 'audit_logs',
        'page_title': 'Security & Compliance Audit Trail',
        'logs': logs_slice,
        'total_logs': total_logs,
        'security_count': security_count,
        'assignment_count': assignment_count,
        'transfer_count': transfer_count,
        'admin_count': admin_count,
        'action_types': action_types,
        'model_types': model_types,
        'all_users': all_users,
        'current_action': action_filter,
        'current_model': model_filter,
        'current_user': user_filter,
        'current_range': range_param,
        'search_query': search_query,
    })


# ==============================================================================
# PUBLIC CUSTOMER PORTAL & ENQUIRY SUBMISSION VIEWS
# ==============================================================================

def public_enquiry_view(request):
    """Redirects legacy /enquiry/ and /book/ shortcuts to contact page."""
    return redirect('contact')


def customer_portal_track(request):
    """
    Customer Self-Service Portal Tracker Lookup.
    Allows customers to verify and look up real-time enquiry status via reference number and email,
    or via direct secure tracking token link.
    """
    from .models import SystemSetting
    system_setting = SystemSetting.get_settings()
    if not system_setting.allow_public_tracking:
        messages.error(request, "Public enquiry tracking is currently disabled by system administrators.")
        return render(request, 'portal/track.html', {
            'tracking_disabled': True,
        })

    ref_param = request.GET.get('ref', '').strip().upper()
    token_param = request.GET.get('token', '').strip()

    # Direct token landing check
    if ref_param and token_param:
        enquiry = CustomerEnquiry.objects.filter(enquiry_number=ref_param, tracking_token=token_param).first()
        if enquiry:
            request.session['tracked_enquiry'] = enquiry.enquiry_number
            request.session['tracked_token'] = enquiry.tracking_token
            return redirect('portal_dashboard', enquiry_number=enquiry.enquiry_number)
        else:
            limited, remaining = is_rate_limited(request, action='portal_probe', max_requests=10, timeout_seconds=300)
            if limited:
                messages.error(request, f"Too many lookup attempts. Please wait {remaining} seconds.")
                return render(request, 'portal/track.html', {'ref_param': ref_param})
            messages.error(request, "Invalid enquiry reference number or tracking token.")

    if request.method == 'POST':
        # Rate Limiting Check
        limited, remaining = is_rate_limited(request, action='portal_lookup', max_requests=10, timeout_seconds=300)
        if limited:
            messages.error(request, f"Too many lookup attempts. Please wait {remaining} seconds.")
            return render(request, 'portal/track.html', {'ref_param': ref_param})

        ref_number = request.POST.get('ref_number', '').strip().upper()
        email = request.POST.get('email', '').strip().lower()

        enquiry = CustomerEnquiry.objects.filter(enquiry_number=ref_number, email__iexact=email).first()
        if enquiry:
            request.session['tracked_enquiry'] = enquiry.enquiry_number
            request.session['tracked_token'] = enquiry.tracking_token
            return redirect('portal_dashboard', enquiry_number=enquiry.enquiry_number)
        else:
            messages.error(request, "No matching enquiry found for that Reference Number and Email combination.")
            return render(request, 'portal/track.html', {'ref_param': ref_number})

    return render(request, 'portal/track.html', {
        'ref_param': ref_param,
    })


def customer_portal_dashboard(request, enquiry_number):
    """
    Customer Self-Service Portal Dashboard for a specific Enquiry.
    Shows real-time status progression, handling specialist desk,
    communication history, and interactive follow-up note submission.
    """
    from .models import SystemSetting
    system_setting = SystemSetting.get_settings()
    is_staff = request.user.is_authenticated and hasattr(request.user, 'employee_profile')
    if not system_setting.allow_public_tracking and not is_staff:
        messages.error(request, "Public enquiry tracking is currently disabled by system administrators.")
        return redirect('portal_root')

    enquiry = get_object_or_404(
        CustomerEnquiry.objects.select_related('assigned_employee__user', 'target_department'),
        enquiry_number=enquiry_number.strip().upper()
    )

    token_param = request.GET.get('token', '').strip()
    session_enquiry = request.session.get('tracked_enquiry')
    session_token = request.session.get('tracked_token')

    # Security Verification Check
    has_access = (
        (token_param and token_param == enquiry.tracking_token) or
        (session_enquiry == enquiry.enquiry_number and session_token == enquiry.tracking_token) or
        (request.user.is_authenticated and request.user.email and request.user.email.lower() == enquiry.email.lower()) or
        is_staff
    )

    if not has_access:
        is_rate_limited(request, action='portal_auth_fail', max_requests=10, timeout_seconds=300)
        messages.warning(request, "Please enter your reference number and email to access this enquiry.")
        return redirect(f"/portal/?ref={enquiry.enquiry_number}")

    # Fetch Timeline Notes - hide internal staff notes from public customer view
    notes = enquiry.timeline_notes.exclude(note__startswith='[Internal]').select_related('author').order_by('created_at')

    other_enquiries = []

    return render(request, 'portal/dashboard.html', {
        'enquiry': enquiry,
        'notes': notes,
        'other_enquiries': other_enquiries,
    })


def customer_portal_add_note(request, enquiry_number):
    """
    Allows the customer to post follow-up comments, questions, or requirements
    directly from their self-service portal, notifying the assigned specialist.
    """
    if request.method != 'POST':
        return redirect('portal_root')

    from .models import SystemSetting
    system_setting = SystemSetting.get_settings()
    if not system_setting.allow_public_tracking:
        messages.error(request, "Public enquiry updates are currently disabled.")
        return redirect('portal_root')

    enquiry = get_object_or_404(CustomerEnquiry, enquiry_number=enquiry_number.strip().upper())

    # Rate Limiting Check
    limited, remaining = is_rate_limited(request, action='portal_add_note', max_requests=10, timeout_seconds=300)
    if limited:
        messages.error(request, f"Please wait {remaining} seconds before posting another update.")
        return redirect(f"/portal/dashboard/{enquiry.enquiry_number}/?token={enquiry.tracking_token}")

    token = request.POST.get('token', '').strip()
    session_token = request.session.get('tracked_token')

    if token != enquiry.tracking_token and session_token != enquiry.tracking_token:
        messages.error(request, "Session expired or invalid token. Please log in again.")
        return redirect(f"/portal/?ref={enquiry.enquiry_number}")

    follow_up_text = request.POST.get('follow_up_text', '').strip()
    if not follow_up_text:
        messages.error(request, "Please enter your message.")
        return redirect(f"/portal/dashboard/{enquiry.enquiry_number}/?token={enquiry.tracking_token}")

    # Create Enquiry Note
    EnquiryNote.objects.create(
        enquiry=enquiry,
        author=None,  # Customer submitted
        note=f"[Customer Note]: {follow_up_text}",
        status_at_time=enquiry.status
    )

    # Notify assigned employee if present
    if enquiry.assigned_employee:
        Notification.objects.create(
            recipient=enquiry.assigned_employee.user,
            title=f"Customer Follow-Up on #{enquiry.enquiry_number}",
            message=f"{enquiry.full_name} added a note: \"{follow_up_text[:100]}...\"",
            notification_type=NotificationType.ENQUIRY_ASSIGNED,
            link_url=f"/dashboard/enquiries/{enquiry.enquiry_number}/"
        )

    AuditLog.objects.create(
        user=None,
        action='CUSTOMER_FOLLOW_UP',
        target_model='CustomerEnquiry',
        target_id=str(enquiry.id),
        description=f"Customer {enquiry.full_name} added follow-up note on {enquiry.enquiry_number}.",
        ip_address=request.META.get('REMOTE_ADDR')
    )

    messages.success(request, "Your update has been sent to your handling specialist.")
    return redirect(f"/portal/dashboard/{enquiry.enquiry_number}/?token={enquiry.tracking_token}")


# ==============================================================================
# Global Search, Document Repository, Bulk CSV & Invoice Generation Views
# ==============================================================================

@dashboard_auth_required
def global_search_view(request):
    """
    Unified multi-entity global search across Enquiries, Customers, Tasks, Employees, and Audit Logs.
    """
    profile = request.employee_profile
    query = request.GET.get('q', '').strip()
    category = request.GET.get('cat', 'all').strip()

    enquiries = []
    customers = []
    tasks = []
    employees = []
    audit_logs = []

    if query:
        # 1. Enquiries Search
        enq_qs = CustomerEnquiry.objects.select_related('assigned_employee__user', 'target_department')
        if not is_admin(profile) and profile.role != Role.DEPARTMENT_MANAGER:
            enq_qs = enq_qs.filter(Q(assigned_employee=profile) | Q(customer__user=request.user))
        elif profile.role == Role.DEPARTMENT_MANAGER and profile.department_id:
            enq_qs = enq_qs.filter(Q(target_department_id=profile.department_id) | Q(assigned_employee__department_id=profile.department_id))

        enquiries = enq_qs.filter(
            Q(enquiry_number__icontains=query) |
            Q(full_name__icontains=query) |
            Q(email__icontains=query) |
            Q(phone__icontains=query) |
            Q(destination__icontains=query) |
            Q(message__icontains=query)
        )[:15]

        # 2. Customers Search
        cust_qs = Customer.objects.filter(is_active=True)
        if not is_admin(profile) and profile.role not in [Role.DEPARTMENT_MANAGER, Role.TEAM_LEADER]:
            my_cust_ids = CustomerEnquiry.objects.filter(assigned_employee=profile).values_list('customer_id', flat=True)
            cust_qs = cust_qs.filter(pk__in=my_cust_ids)

        customers = cust_qs.filter(
            Q(customer_number__icontains=query) |
            Q(full_name__icontains=query) |
            Q(email__icontains=query) |
            Q(phone__icontains=query) |
            Q(company_name__icontains=query) |
            Q(city_country__icontains=query)
        )[:15]

        # 3. Tasks Search
        t_qs = Task.objects.select_related('assigned_to__user', 'department')
        if not is_admin(profile):
            if profile.role == Role.DEPARTMENT_MANAGER:
                t_qs = t_qs.filter(Q(department_id=profile.department_id) | Q(assigned_to_id=profile.id))
            elif profile.role == Role.TEAM_LEADER:
                t_qs = t_qs.filter(Q(team_id=profile.team_id) | Q(assigned_to_id=profile.id))
            else:
                t_qs = t_qs.filter(Q(assigned_to_id=profile.id) | Q(assigned_by_id=request.user.id))

        tasks = t_qs.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query)
        )[:15]

        # 4. Employees Search
        emp_qs = EmployeeProfile.objects.filter(is_active=True).select_related('user', 'department', 'team')
        employees = emp_qs.filter(
            Q(user__username__icontains=query) |
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__email__icontains=query) |
            Q(job_title__icontains=query) |
            Q(skills__icontains=query)
        )[:10]

        # 5. Audit Logs (Super Admin and Admin only)
        if is_admin(profile):
            audit_logs = AuditLog.objects.select_related('user').filter(
                Q(action__icontains=query) |
                Q(description__icontains=query) |
                Q(target_model__icontains=query) |
                Q(target_id__icontains=query)
            )[:10]

    total_results = len(enquiries) + len(customers) + len(tasks) + len(employees) + len(audit_logs)

    return render(request, 'dashboard/search_results.html', {
        'profile': profile,
        'active_tab': 'search',
        'page_title': f"Search Results: {query}" if query else "Global Search",
        'search_query': query,
        'category': category,
        'enquiries': enquiries,
        'customers': customers,
        'tasks': tasks,
        'employees': employees,
        'audit_logs': audit_logs,
        'total_results': total_results,
    })


@dashboard_auth_required
def enquiry_invoice_view(request, id):
    """
    Generates a printable, PDF-ready luxury travel Itinerary & Tax Invoice document
    for a specific Customer Enquiry / booking.
    """
    profile = request.employee_profile
    # Accept either numeric pk or enquiry_number
    if str(id).isdigit():
        enquiry = get_object_or_404(CustomerEnquiry.objects.select_related('customer', 'assigned_employee__user', 'target_department'), pk=id)
    else:
        enquiry = get_object_or_404(CustomerEnquiry.objects.select_related('customer', 'assigned_employee__user', 'target_department'), enquiry_number=str(id).strip().upper())

    if not can_view_enquiry(profile, enquiry):
        messages.error(request, "Permission denied to access this document.")
        return redirect('dashboard_enquiries')

    # Invoice number & calculation metadata
    invoice_number = f"INV-{enquiry.enquiry_number.replace('FLY-', '')}"
    invoice_date = timezone.now().date()
    due_date = invoice_date + timedelta(days=7)

    # Calculate itemized charges based on service type
    pricing_map = {
        EnquiryType.FLIGHT: 48500,
        EnquiryType.HOLIDAY: 125000,
        EnquiryType.HOTEL: 32000,
        EnquiryType.VISA: 9500,
        EnquiryType.CHARTER: 450000,
        EnquiryType.CARGO: 85000,
    }
    base_rate = pricing_map.get(enquiry.enquiry_type, 45000)

    try:
        travelers_count = max(1, int(''.join(filter(str.isdigit, str(enquiry.num_travelers) or '1')) or '1'))
    except Exception:
        travelers_count = 1

    subtotal = base_rate * travelers_count
    cgst = round(subtotal * 0.09, 2)
    sgst = round(subtotal * 0.09, 2)
    total_tax = cgst + sgst
    grand_total = subtotal + total_tax

    # Sample day-wise itinerary for holidays / travel
    itinerary_days = [
        {'day': 1, 'title': 'Arrival & VIP Airport Concierge Transfer', 'desc': 'Personal meet-and-greet at arrivals gate, expedited immigration clearance, luxury chauffeur transfer to accommodation.'},
        {'day': 2, 'title': 'Curated Private Destination Tour & Excursion', 'desc': 'Full-day private guided sightseeing tour with tailored lunch and exclusive monument access.'},
        {'day': 3, 'title': 'Leisure & Customized Premium Experiences', 'desc': 'Relaxation, fine dining reservations, and bespoke evening leisure itinerary.'},
        {'day': 4, 'title': 'Private Chauffeur Departure Transfer', 'desc': 'Check-out assistance, seamless luggage handling, and airport transfer for return flight.'},
    ]

    context = {
        'profile': profile,
        'enquiry': enquiry,
        'customer': enquiry.customer,
        'invoice_number': invoice_number,
        'invoice_date': invoice_date,
        'due_date': due_date,
        'subtotal': subtotal,
        'cgst': cgst,
        'sgst': sgst,
        'total_tax': total_tax,
        'grand_total': grand_total,
        'travelers_count': travelers_count,
        'base_rate': base_rate,
        'itinerary_days': itinerary_days,
        'system_setting': SystemSetting.get_settings(),
    }
    return render(request, 'dashboard/invoice.html', context)


@dashboard_auth_required
def customer_document_upload_view(request):
    """
    Handles secure upload of Passports, Visas, Tickets, Vouchers, and Identity documents.
    """
    profile = request.employee_profile
    if request.method != 'POST':
        return redirect('dashboard_customers')

    customer_id = request.POST.get('customer_id')
    enquiry_id = request.POST.get('enquiry_id')
    doc_type = request.POST.get('document_type', DocumentType.PASSPORT)
    title = request.POST.get('title', '').strip()
    notes = request.POST.get('notes', '').strip()
    file_obj = request.FILES.get('file') or request.FILES.get('document_file')

    redirect_url = 'dashboard_customers'
    redirect_kwargs = {}

    customer = None
    if customer_id:
        customer = Customer.objects.filter(pk=customer_id).first()
        redirect_url = 'dashboard_customer_detail'
        redirect_kwargs = {'id': customer_id}

    enquiry = None
    if enquiry_id:
        enquiry = CustomerEnquiry.objects.filter(pk=enquiry_id).first()
        if not customer and enquiry and enquiry.customer:
            customer = enquiry.customer
        redirect_url = 'dashboard_enquiry_detail'
        redirect_kwargs = {'id': enquiry.enquiry_number if enquiry else enquiry_id}

    if not file_obj:
        messages.error(request, "Please select a document file to upload.")
        return redirect(redirect_url, **redirect_kwargs)

    # Validate file extension
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx']
    file_name = file_obj.name.lower()
    if not any(file_name.endswith(ext) for ext in allowed_extensions):
        messages.error(request, f"Invalid file format. Allowed extensions: {', '.join(allowed_extensions)}")
        return redirect(redirect_url, **redirect_kwargs)

    # Limit file size to 15MB
    if file_obj.size > 15 * 1024 * 1024:
        messages.error(request, "File size exceeds maximum allowed limit of 15MB.")
        return redirect(redirect_url, **redirect_kwargs)

    if not title:
        title = file_obj.name

    doc = CustomerDocument.objects.create(
        customer=customer,
        enquiry=enquiry,
        document_type=doc_type if doc_type in dict(DocumentType.choices) else DocumentType.OTHER,
        title=title,
        file=file_obj,
        file_size=file_obj.size,
        notes=notes,
        uploaded_by=request.user,
    )

    AuditLog.objects.create(
        user=request.user,
        action='UPLOAD_DOCUMENT',
        target_model='CustomerDocument',
        target_id=str(doc.id),
        description=f"Uploaded document '{doc.title}' ({doc.get_document_type_display()}) for {customer.full_name if customer else (enquiry.full_name if enquiry else 'General')}.",
        ip_address=request.META.get('REMOTE_ADDR')
    )

    messages.success(request, f"Document '{doc.title}' uploaded successfully.")
    return redirect(redirect_url, **redirect_kwargs)


@dashboard_auth_required
def customer_document_delete_view(request, id):
    """Deletes a customer document with authorization check."""
    profile = request.employee_profile
    doc = get_object_or_404(CustomerDocument, pk=id)

    # Only creator, admin, or department manager can delete
    can_delete = is_admin(profile) or (doc.uploaded_by_id == request.user.id) or (profile.role == Role.DEPARTMENT_MANAGER)
    if not can_delete:
        messages.error(request, "Permission denied to delete this document.")
        return redirect('dashboard_customers')

    doc_title = doc.title
    customer_id = doc.customer_id
    enquiry_id = doc.enquiry.enquiry_number if doc.enquiry else None
    doc.delete()

    AuditLog.objects.create(
        user=request.user,
        action='DELETE_DOCUMENT',
        target_model='CustomerDocument',
        target_id=str(id),
        description=f"Deleted customer document '{doc_title}'.",
        ip_address=request.META.get('REMOTE_ADDR')
    )

    messages.success(request, f"Document '{doc_title}' deleted successfully.")
    if enquiry_id:
        return redirect('dashboard_enquiry_detail', id=enquiry_id)
    elif customer_id:
        return redirect('dashboard_customer_detail', id=customer_id)
    return redirect('dashboard_customers')


@dashboard_auth_required
def bulk_import_customers_view(request):
    """Handles CSV bulk customer file import."""
    profile = request.employee_profile
    if not is_admin(profile) and profile.role != Role.DEPARTMENT_MANAGER:
        messages.error(request, "Permission denied. Bulk import requires Manager or Admin privileges.")
        return redirect('dashboard_customers')

    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            messages.error(request, "Please select a CSV file to upload.")
            return redirect('dashboard_customers')

        if not csv_file.name.lower().endswith('.csv'):
            messages.error(request, "Uploaded file must be a valid .csv file.")
            return redirect('dashboard_customers')

        result = import_customers_from_csv(csv_file, imported_by=request.user)
        success_msg = f"Bulk Import Completed: {result['success_count']} customer(s) created, {result['updated_count']} updated."
        if result['errors']:
            err_preview = "; ".join(result['errors'][:3])
            messages.warning(request, f"{success_msg} ({len(result['errors'])} errors: {err_preview})")
        else:
            messages.success(request, success_msg)

    return redirect('dashboard_customers')


@dashboard_auth_required
def sample_customer_csv_view(request):
    """Streams a downloadable sample CSV template for customer bulk onboarding."""
    csv_content = generate_sample_customer_csv()
    response = HttpResponse(csv_content, content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="flyway_customers_sample.csv"'
    return response


@dashboard_auth_required
def bulk_import_employees_view(request):
    """Handles CSV bulk employee file import."""
    profile = request.employee_profile
    if not is_admin(profile):
        messages.error(request, "Permission denied. Employee bulk onboarding requires Admin privileges.")
        return redirect('dashboard_employees')

    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            messages.error(request, "Please select an employee CSV file to upload.")
            return redirect('dashboard_employees')

        if not csv_file.name.lower().endswith('.csv'):
            messages.error(request, "Uploaded file must be a valid .csv file.")
            return redirect('dashboard_employees')

        result = import_employees_from_csv(csv_file, imported_by=request.user)
        success_msg = f"Bulk Onboarding Completed: {result['success_count']} employee(s) created successfully."
        if result['errors']:
            err_preview = "; ".join(result['errors'][:3])
            messages.warning(request, f"{success_msg} ({len(result['errors'])} issues: {err_preview})")
        else:
            messages.success(request, success_msg)

    return redirect('dashboard_employees')


@dashboard_auth_required
def sample_employee_csv_view(request):
    """Streams a downloadable sample CSV template for employee onboarding."""
    csv_content = generate_sample_employee_csv()
    response = HttpResponse(csv_content, content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="flyway_employees_sample.csv"'
    return response


