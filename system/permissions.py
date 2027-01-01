from functools import wraps
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.shortcuts import redirect
from .models import Role, EmployeeProfile, Department, SubDepartment, Team, CustomerEnquiry


# ==============================================================================
# Role Check Helpers
# ==============================================================================
def is_super_admin(profile):
    return bool(profile and (profile.role == Role.SUPER_ADMIN or profile.user.is_superuser))


def is_admin(profile):
    return bool(profile and (profile.role in [Role.SUPER_ADMIN, Role.ADMIN] or profile.user.is_superuser))


def is_department_manager(profile, department=None):
    if not profile:
        return False
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER:
        if department is None:
            return True
        dept_id = department.id if isinstance(department, Department) else department
        return profile.department_id == dept_id
    return False


def is_team_leader(profile, team=None):
    if not profile:
        return False
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER and team:
        team_dept_id = team.department_id if isinstance(team, Team) else None
        if team_dept_id and profile.department_id == team_dept_id:
            return True
    if profile.role == Role.TEAM_LEADER:
        if team is None:
            return True
        if isinstance(team, Team):
            return team.leader_id == profile.user_id or profile.team_id == team.id
        return profile.team_id == team
    return False


# ==============================================================================
# Granular Action Permissions
# ==============================================================================

# 1. Department Permissions
def can_manage_departments(profile):
    """Super Admin & Admin can manage top-level department structures."""
    return is_admin(profile)


def can_view_department(profile, department):
    return bool(profile and profile.is_active)


def can_edit_department(profile, department):
    if is_admin(profile):
        return True
    if profile and profile.role == Role.DEPARTMENT_MANAGER:
        dept_id = department.id if isinstance(department, Department) else department
        return profile.department_id == dept_id
    return False


def can_delete_department(profile, department):
    """Only Super Admin can permanently delete a department."""
    return is_super_admin(profile)


# 2. Sub-Department Permissions
def can_create_sub_department(profile, department):
    return is_admin(profile) or is_department_manager(profile, department)


def can_edit_sub_department(profile, sub_dept):
    if is_admin(profile):
        return True
    if profile and profile.role == Role.DEPARTMENT_MANAGER:
        return profile.department_id == sub_dept.department_id
    return False


def can_delete_sub_department(profile, sub_dept):
    return is_admin(profile)


# 3. Team Permissions
def can_create_team(profile, department):
    return is_admin(profile) or is_department_manager(profile, department)


def can_edit_team(profile, team):
    if is_admin(profile):
        return True
    if profile and profile.role == Role.DEPARTMENT_MANAGER:
        return profile.department_id == team.department_id
    if profile and profile.role == Role.TEAM_LEADER:
        return team.leader_id == profile.user_id or profile.team_id == team.id
    return False


def can_delete_team(profile, team):
    if is_admin(profile):
        return True
    if profile and profile.role == Role.DEPARTMENT_MANAGER:
        return profile.department_id == team.department_id
    return False


# 4. Employee Permissions
def can_create_employee(profile):
    """Only Admins and Super Admins can onboard new employees."""
    return is_admin(profile)


def can_view_employee(profile, target_employee):
    if not profile or not profile.is_active:
        return False
    if is_admin(profile):
        return True
    if profile.id == target_employee.id:
        return True
    if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == target_employee.department_id:
        return True
    if profile.role == Role.TEAM_LEADER and profile.team_id and profile.team_id == target_employee.team_id:
        return True
    # Employees in the same team can see basic info
    if profile.role in [Role.EMPLOYEE, Role.INTERN] and profile.team_id and profile.team_id == target_employee.team_id:
        return True
    return False


def can_edit_employee(profile, target_employee):
    if is_admin(profile):
        return True
    # Employees can edit their own profile bio/phone
    if profile.id == target_employee.id:
        return True
    # Dept manager can edit personnel in their department (except role/dept changes)
    if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == target_employee.department_id:
        return True
    return False


def can_change_employee_role(profile):
    """Only Super Admin & Admin can elevate or modify system roles."""
    return is_admin(profile)


def can_toggle_employee_active(profile, target_employee):
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == target_employee.department_id:
        return target_employee.role not in [Role.SUPER_ADMIN, Role.ADMIN]
    return False


# 5. Enquiry & Case Permissions
def can_view_enquiry(profile, enquiry):
    if not profile or not profile.is_active:
        return False
    if is_admin(profile):
        return True
    # Case assigned to current employee
    if enquiry.assigned_employee_id == profile.id:
        return True
    # Case in employee's department
    if profile.role == Role.DEPARTMENT_MANAGER:
        if enquiry.target_department_id == profile.department_id:
            return True
        if enquiry.assigned_employee and enquiry.assigned_employee.department_id == profile.department_id:
            return True
    # Case in team leader's team
    if profile.role == Role.TEAM_LEADER and profile.team_id:
        if enquiry.assigned_employee and enquiry.assigned_employee.team_id == profile.team_id:
            return True
    # New unassigned enquiries in user's department
    if enquiry.assigned_employee is None and enquiry.target_department_id == profile.department_id:
        return True
    return False


def can_edit_enquiry(profile, enquiry):
    if not profile or not profile.is_active:
        return False
    if is_admin(profile):
        return True
    if profile.role == Role.INTERN:
        # Intern can view & add notes, but cannot change primary status/assignment
        return False
    if enquiry.assigned_employee_id == profile.id:
        return True
    if profile.role == Role.DEPARTMENT_MANAGER and profile.department_id == enquiry.target_department_id:
        return True
    if profile.role == Role.TEAM_LEADER and profile.team_id and enquiry.assigned_employee and enquiry.assigned_employee.team_id == profile.team_id:
        return True
    return False


def can_assign_enquiry(profile, enquiry=None):
    if not profile or not profile.is_active:
        return False
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER:
        if enquiry is None:
            return True
        return enquiry.target_department_id == profile.department_id or (enquiry.assigned_employee and enquiry.assigned_employee.department_id == profile.department_id)
    if profile.role == Role.TEAM_LEADER:
        if enquiry is None:
            return True
        if enquiry.assigned_employee and enquiry.assigned_employee.team_id == profile.team_id:
            return True
    return False


def can_delete_enquiry(profile, enquiry=None):
    """Only Super Admin & Admin can delete enquiries."""
    return is_admin(profile)


# 6. Approvals & System Operations
def can_approve_transfers(profile, target_department=None):
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER:
        if target_department is None:
            return True
        dept_id = target_department.id if isinstance(target_department, Department) else target_department
        return profile.department_id == dept_id
    return False


def can_view_audit_logs(profile):
    """Audit logs are restricted to Super Admin and Admin."""
    return is_admin(profile)


def can_export_data(profile, scope=None):
    if is_admin(profile):
        return True
    if profile.role == Role.DEPARTMENT_MANAGER:
        return True
    return False


def can_manage_system_settings(profile):
    """System configuration is restricted to Super Admin & Admin."""
    return is_admin(profile)


# ==============================================================================
# View Decorators
# ==============================================================================
def require_roles(*allowed_roles):
    """Decorator requiring the logged-in employee to possess one of the allowed roles."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            profile = getattr(request, 'employee_profile', None)
            if not profile:
                messages.error(request, "Authentication required.")
                return redirect('dashboard_login')

            if profile.role in allowed_roles or profile.user.is_superuser:
                return view_func(request, *args, **kwargs)

            messages.error(request, "Permission denied. Your system role does not have access to this resource.")
            return redirect('dashboard_home')
        return _wrapped_view
    return decorator


def require_admin_access(view_func):
    """Requires Super Admin or Admin role."""
    return require_roles(Role.SUPER_ADMIN, Role.ADMIN)(view_func)


def require_manager_access(view_func):
    """Requires Super Admin, Admin, or Department Manager role."""
    return require_roles(Role.SUPER_ADMIN, Role.ADMIN, Role.DEPARTMENT_MANAGER)(view_func)
