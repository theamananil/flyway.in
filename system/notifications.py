import logging
import os
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Notification, NotificationType

logger = logging.getLogger(__name__)


def create_internal_notification(
    recipient,
    title,
    message,
    notification_type=NotificationType.SYSTEM_ALERT,
    sender=None,
    related_model='',
    related_id='',
    link_url=''
):
    """
    Creates an in-app Notification record in the database for the recipient.
    """
    if not recipient:
        return None

    return Notification.objects.create(
        recipient=recipient,
        sender=sender,
        title=title,
        message=message,
        notification_type=notification_type,
        related_model=related_model,
        related_id=str(related_id) if related_id else '',
        link_url=link_url or '',
        is_read=False,
    )


def send_branded_email(
    subject,
    recipient_list,
    plain_message,
    html_template=None,
    context=None,
    fail_silently=False
):
    """
    Dispatches rich HTML + fallback plain-text email using EmailService.
    Safely checks system settings and captures errors.
    """
    if not recipient_list:
        return False

    try:
        from system.models import SystemSetting
        sys_settings = SystemSetting.get_settings()
        if not sys_settings.email_notifications_enabled:
            logger.info("Email notifications are disabled in System Settings. Skipping email dispatch.")
            return False
    except Exception:
        pass

    from .email_service import EmailService
    return EmailService.send_email(
        subject=subject,
        recipient_list=recipient_list,
        plain_message=plain_message,
        html_template=html_template,
        context=context,
        fail_silently=fail_silently
    )


# ==============================================================================
# 1. Customer Enquiry Confirmation
# ==============================================================================
def notify_customer_enquiry_confirmation(enquiry):
    """
    Sends customer confirmation email with unique tracking number and creates
    internal notification for the operations team.
    """
    token_suffix = f"&token={enquiry.tracking_token}" if getattr(enquiry, 'tracking_token', None) else ""
    portal_tracking_url = f"https://flyway.in/portal/?ref={enquiry.enquiry_number}{token_suffix}"

    subject = f"Enquiry Confirmation #{enquiry.enquiry_number} | Flyway India"
    plain_text = (
        f"Dear {enquiry.full_name},\n\n"
        f"Thank you for reaching out to Flyway India.\n"
        f"We have received your enquiry for '{enquiry.related_service or enquiry.subject or enquiry.get_enquiry_type_display()}'.\n\n"
        f"Tracking Reference: {enquiry.enquiry_number}\n"
        f"Category: {enquiry.get_enquiry_type_display()}\n\n"
        f"Track your enquiry status anytime at: {portal_tracking_url}\n\n"
        f"Our dedicated aviation and travel specialists have been assigned your request and will connect with you within 4 business hours.\n\n"
        f"Warm regards,\n"
        f"Flyway Client Experience Team\n"
    )

    context = {
        'title': f"Enquiry Confirmation #{enquiry.enquiry_number}",
        'enquiry': enquiry,
        'tracking_url': portal_tracking_url,
    }

    # Send customer email (checks customer_confirmation_emails toggle in SystemSetting)
    try:
        from system.models import SystemSetting
        sys_settings = SystemSetting.get_settings()
        if not sys_settings.customer_confirmation_emails:
            logger.info("Customer confirmation emails are disabled in System Settings. Skipping customer confirmation email.")
        else:
            send_branded_email(
                subject=subject,
                recipient_list=[enquiry.email],
                plain_message=plain_text,
                html_template='emails/customer_enquiry_confirmation.html',
                context=context,
                fail_silently=True
            )
    except Exception as e:
        logger.warning(f"Error checking customer confirmation email toggle: {e}")
        send_branded_email(
            subject=subject,
            recipient_list=[enquiry.email],
            plain_message=plain_text,
            html_template='emails/customer_enquiry_confirmation.html',
            context=context,
            fail_silently=True
        )

    # In-app notification for assigned employee or managers if assigned
    if enquiry.assigned_employee and enquiry.assigned_employee.user:
        create_internal_notification(
            recipient=enquiry.assigned_employee.user,
            title=f"New Enquiry Received #{enquiry.enquiry_number}",
            message=f"Enquiry from {enquiry.full_name} ({enquiry.get_enquiry_type_display()}) requires attention.",
            notification_type=NotificationType.CUSTOMER_ENQUIRY,
            related_model='CustomerEnquiry',
            related_id=enquiry.id,
            link_url=f"/dashboard/enquiries/{enquiry.id}/"
        )


# ==============================================================================
# 2. Employee Assignment Notification
# ==============================================================================
def notify_employee_assignment(enquiry, assigned_employee, assigned_by=None):
    """
    Notifies an employee that an enquiry or client case has been assigned to them.
    """
    if not assigned_employee or not assigned_employee.user:
        return

    subject = f"[Assignment] New Case Assigned: #{enquiry.enquiry_number} - {enquiry.full_name}"
    plain_text = (
        f"Hello {assigned_employee.user.get_full_name() or assigned_employee.user.username},\n\n"
        f"A customer enquiry has been assigned to you by {assigned_by.get_full_name() if assigned_by else 'the system'}.\n\n"
        f"Enquiry Ref: {enquiry.enquiry_number}\n"
        f"Customer: {enquiry.full_name} ({enquiry.email}, {enquiry.phone})\n"
        f"Type: {enquiry.get_enquiry_type_display()}\n"
        f"Priority: {enquiry.get_priority_display()}\n"
        f"Details:\n{enquiry.message}\n\n"
        f"Please view and manage this case in the workspace: /dashboard/enquiries/{enquiry.id}/\n"
    )

    context = {
        'title': f"New Case Assigned: #{enquiry.enquiry_number}",
        'enquiry': enquiry,
        'assigned_employee': assigned_employee,
        'assigned_by': assigned_by,
        'action_url': f"https://flyway.in/dashboard/enquiries/{enquiry.id}/"
    }

    if assigned_employee.user.email:
        send_branded_email(
            subject=subject,
            recipient_list=[assigned_employee.user.email],
            plain_message=plain_text,
            html_template='emails/employee_assignment.html',
            context=context,
            fail_silently=True
        )

    create_internal_notification(
        recipient=assigned_employee.user,
        sender=assigned_by,
        title=f"New Case Assigned: {enquiry.enquiry_number}",
        message=f"{enquiry.full_name} ({enquiry.get_enquiry_type_display()}) assigned to you.",
        notification_type=NotificationType.ENQUIRY_ASSIGNED,
        related_model='CustomerEnquiry',
        related_id=enquiry.id,
        link_url=f"/dashboard/enquiries/{enquiry.id}/"
    )


# ==============================================================================
# 3. New Task Notification
# ==============================================================================
def notify_new_task(task_title, task_description, assigned_to_user, assigned_by_user=None, due_date=None, priority='medium'):
    """
    Notifies a user that a new task has been created and assigned to them.
    """
    if not assigned_to_user:
        return

    subject = f"[New Task] {task_title} (Priority: {priority.upper()})"
    plain_text = (
        f"Hello {assigned_to_user.get_full_name() or assigned_to_user.username},\n\n"
        f"You have been assigned a new task: '{task_title}' by {assigned_by_user.get_full_name() if assigned_by_user else 'Supervisor'}.\n\n"
        f"Priority: {priority.upper()}\n"
        f"Due Date: {due_date or 'Immediate'}\n"
        f"Description:\n{task_description}\n\n"
        f"Open tasks dashboard: /dashboard/tasks/\n"
    )

    context = {
        'title': f"New Task Assigned: {task_title}",
        'task_title': task_title,
        'task_description': task_description,
        'assigned_to': assigned_to_user,
        'assigned_by': assigned_by_user,
        'due_date': due_date,
        'priority': priority,
        'action_url': 'https://flyway.in/dashboard/tasks/'
    }

    if assigned_to_user.email:
        send_branded_email(
            subject=subject,
            recipient_list=[assigned_to_user.email],
            plain_message=plain_text,
            html_template='emails/new_task.html',
            context=context,
            fail_silently=True
        )

    create_internal_notification(
        recipient=assigned_to_user,
        sender=assigned_by_user,
        title=f"New Task: {task_title}",
        message=f"Priority {priority.upper()}. {task_description[:120]}",
        notification_type=NotificationType.TASK_NEW,
        related_model='Task',
        link_url="/dashboard/tasks/"
    )


# ==============================================================================
# 4. Transfer Request Notification
# ==============================================================================
def notify_transfer_request(employee_profile, target_department, requested_by_user, manager_user=None, reason=''):
    """
    Notifies the department manager and HR that an employee transfer request has been lodged.
    """
    recipients = [manager_user] if manager_user else []

    subject = f"[Transfer Request] Employee Transfer: {employee_profile.user.get_full_name() or employee_profile.user.username} to {target_department.name}"
    plain_text = (
        f"A departmental transfer request has been submitted:\n\n"
        f"Employee: {employee_profile.user.get_full_name()} ({employee_profile.employee_id})\n"
        f"Current Department: {employee_profile.department.name if employee_profile.department else 'Unassigned'}\n"
        f"Target Department: {target_department.name}\n"
        f"Requested By: {requested_by_user.get_full_name() if requested_by_user else 'Self'}\n"
        f"Reason: {reason or 'Career progression and operational requirement'}\n\n"
        f"Review and approve at: /dashboard/approvals/\n"
    )

    context = {
        'title': "Employee Transfer Request",
        'employee_profile': employee_profile,
        'target_department': target_department,
        'requested_by': requested_by_user,
        'reason': reason,
        'action_url': 'https://flyway.in/dashboard/approvals/'
    }

    for mgr in recipients:
        if mgr and mgr.email:
            send_branded_email(
                subject=subject,
                recipient_list=[mgr.email],
                plain_message=plain_text,
                html_template='emails/transfer_request.html',
                context=context,
                fail_silently=True
            )
        if mgr:
            create_internal_notification(
                recipient=mgr,
                sender=requested_by_user,
                title=f"Transfer Request: {employee_profile.user.username} &rarr; {target_department.name}",
                message=f"Reason: {reason[:120] if reason else 'Department relocation'}",
                notification_type=NotificationType.TRANSFER_REQUEST,
                related_model='EmployeeProfile',
                related_id=employee_profile.id,
                link_url="/dashboard/approvals/"
            )


# ==============================================================================
# 5. Transfer Approval Notification
# ==============================================================================
def notify_transfer_approval(employee_profile, target_department, approved_by_user):
    """
    Notifies an employee that their department transfer has been approved.
    """
    user = employee_profile.user
    subject = f"[Approved] Department Transfer to {target_department.name}"
    plain_text = (
        f"Dear {user.get_full_name() or user.username},\n\n"
        f"Congratulations! Your department transfer to '{target_department.name}' has been formally approved by {approved_by_user.get_full_name()}.\n\n"
        f"Your updated designation and team access are now live on the workspace: /dashboard/profile/\n\n"
        f"Warm regards,\n"
        f"Flyway Human Resources\n"
    )

    context = {
        'title': "Transfer Approved",
        'employee_profile': employee_profile,
        'target_department': target_department,
        'approved_by': approved_by_user,
        'action_url': 'https://flyway.in/dashboard/profile/'
    }

    if user.email:
        send_branded_email(
            subject=subject,
            recipient_list=[user.email],
            plain_message=plain_text,
            html_template='emails/transfer_approval.html',
            context=context,
            fail_silently=True
        )

    create_internal_notification(
        recipient=user,
        sender=approved_by_user,
        title=f"Transfer Approved: {target_department.name}",
        message=f"Your transfer to {target_department.name} was approved by {approved_by_user.get_full_name() or approved_by_user.username}.",
        notification_type=NotificationType.TRANSFER_APPROVED,
        related_model='Department',
        related_id=target_department.id,
        link_url="/dashboard/profile/"
    )


# ==============================================================================
# 6. Transfer Rejection Notification
# ==============================================================================
def notify_transfer_rejection(employee_profile, target_department, rejected_by_user, reason=''):
    """
    Notifies an employee that their department transfer request was rejected with reason.
    """
    user = employee_profile.user
    subject = f"[Update] Department Transfer Request - {target_department.name}"
    plain_text = (
        f"Dear {user.get_full_name() or user.username},\n\n"
        f"Your transfer request to '{target_department.name}' could not be approved at this time by {rejected_by_user.get_full_name()}.\n\n"
        f"Feedback / Reason:\n{reason or 'Current operational capacity requirements.'}\n\n"
        f"If you have questions, please speak directly with your department head.\n"
    )

    context = {
        'title': "Transfer Request Status",
        'employee_profile': employee_profile,
        'target_department': target_department,
        'rejected_by': rejected_by_user,
        'reason': reason,
        'action_url': 'https://flyway.in/dashboard/profile/'
    }

    if user.email:
        send_branded_email(
            subject=subject,
            recipient_list=[user.email],
            plain_message=plain_text,
            html_template='emails/transfer_rejection.html',
            context=context,
            fail_silently=True
        )

    create_internal_notification(
        recipient=user,
        sender=rejected_by_user,
        title=f"Transfer Request Declined: {target_department.name}",
        message=f"Reason: {reason or 'Operational requirements'}",
        notification_type=NotificationType.TRANSFER_REJECTED,
        related_model='Department',
        related_id=target_department.id,
        link_url="/dashboard/profile/"
    )


# ==============================================================================
# 7. Important / Urgent Enquiry Notification
# ==============================================================================
def notify_urgent_enquiry(enquiry, recipient_users):
    """
    Dispatches high-priority alert email and urgent dashboard notification for VIP or urgent enquiries.
    """
    subject = f"URGENT / VIP ALERT: Enquiry #{enquiry.enquiry_number} - {enquiry.full_name}"
    plain_text = (
        f"HIGH PRIORITY INBOUND ENQUIRY:\n\n"
        f"Enquiry Number: {enquiry.enquiry_number}\n"
        f"Client: {enquiry.full_name} ({enquiry.phone}, {enquiry.email})\n"
        f"Company: {enquiry.company_name or 'VIP Individual'}\n"
        f"Category: {enquiry.get_enquiry_type_display()}\n"
        f"Priority: {enquiry.get_priority_display().upper()}\n"
        f"Message Details:\n{enquiry.message}\n\n"
        f"Immediate response requested at: /dashboard/enquiries/{enquiry.id}/\n"
    )

    context = {
        'title': f"Urgent Enquiry Alert #{enquiry.enquiry_number}",
        'enquiry': enquiry,
        'action_url': f"https://flyway.in/dashboard/enquiries/{enquiry.id}/"
    }

    # Check urgent alerts toggle in SystemSetting
    send_emails = True
    try:
        from system.models import SystemSetting
        sys_settings = SystemSetting.get_settings()
        if not sys_settings.urgent_alerts_enabled:
            logger.info("Urgent alert emails are disabled in System Settings. Skipping email dispatch.")
            send_emails = False
    except Exception:
        pass

    for user in recipient_users:
        if send_emails and user and user.email:
            send_branded_email(
                subject=subject,
                recipient_list=[user.email],
                plain_message=plain_text,
                html_template='emails/urgent_enquiry_alert.html',
                context=context,
                fail_silently=True
            )
        if user:
            create_internal_notification(
                recipient=user,
                title=f"URGENT ENQUIRY: {enquiry.enquiry_number}",
                message=f"VIP client {enquiry.full_name} ({enquiry.get_enquiry_type_display()}) requires urgent handling.",
                notification_type=NotificationType.URGENT_ENQUIRY,
                related_model='CustomerEnquiry',
                related_id=enquiry.id,
                link_url=f"/dashboard/enquiries/{enquiry.id}/"
            )


# ==============================================================================
# 8. Escalation Notification
# ==============================================================================
def notify_escalation(target_object_label, escalated_to_users, escalated_by_user, reason='', link_url=''):
    """
    Dispatches escalation alerts to senior management / super-admins.
    """
    subject = f"[ESCALATION ALERT] {target_object_label}"
    plain_text = (
        f"OPERATIONAL ESCALATION NOTICE:\n\n"
        f"Item: {target_object_label}\n"
        f"Escalated By: {escalated_by_user.get_full_name() if escalated_by_user else 'System'}\n"
        f"Escalation Reason:\n{reason or 'SLA breach or urgent client escalation.'}\n\n"
        f"Direct link: {link_url or '/dashboard/'}\n"
    )

    context = {
        'title': f"Escalation Alert: {target_object_label}",
        'target_label': target_object_label,
        'escalated_by': escalated_by_user,
        'reason': reason,
        'action_url': link_url or 'https://flyway.in/dashboard/'
    }

    for user in escalated_to_users:
        if user and user.email:
            send_branded_email(
                subject=subject,
                recipient_list=[user.email],
                plain_message=plain_text,
                html_template='emails/escalation_alert.html',
                context=context,
                fail_silently=True
            )
        if user:
            create_internal_notification(
                recipient=user,
                sender=escalated_by_user,
                title=f"Escalation: {target_object_label}",
                message=f"Escalation by {escalated_by_user.username if escalated_by_user else 'System'}: {reason[:120]}",
                notification_type=NotificationType.ESCALATION,
                link_url=link_url or "/dashboard/"
            )
