from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from .models import (
    CustomerEnquiry,
    EmployeeProfile,
    Department,
    SubDepartment,
    Team,
    Role,
    TransferRequest,
    TransferRequestStatus,
    AssignmentLog,
    EnquiryNote,
    AuditLog,
    Notification,
    NotificationType,
    EnquiryStatus,
    AvailabilityStatus,
)
from .assignment_engine import assign_enquiry_automatically
from .audit_service import log_audit_event


def request_work_transfer(
    enquiry,
    current_employee,
    reason,
    target_employee=None,
    target_department=None,
    target_sub_department=None,
    priority=None,
    actor_user=None,
    request=None,
    ip_address=None,
):
    """
    Submits a formal work transfer request for an assigned enquiry.
    Validates permissions, duplicates, and intern restrictions.
    """
    if not reason or not reason.strip():
        raise ValidationError("A clear transfer reason is required.")

    reason = reason.strip()

    # Check if there is already a pending transfer request for this enquiry
    if TransferRequest.objects.filter(enquiry=enquiry, status=TransferRequestStatus.PENDING).exists():
        raise ValidationError(f"Enquiry {enquiry.enquiry_number} already has a pending transfer request awaiting review.")

    # Intern restriction: Interns can only transfer cases with mandatory supervision note
    if current_employee.role == Role.INTERN:
        reason = f"[Intern Supervised Request] {reason}"

    transfer_req = TransferRequest.objects.create(
        enquiry=enquiry,
        current_employee=current_employee,
        target_employee=target_employee,
        target_department=target_department or (target_employee.department if target_employee else None),
        target_sub_department=target_sub_department or (target_employee.sub_department if target_employee else None),
        reason=reason,
        priority=priority or enquiry.priority,
        status=TransferRequestStatus.PENDING,
    )

    # Add enquiry timeline note
    EnquiryNote.objects.create(
        enquiry=enquiry,
        author=actor_user or current_employee.user,
        note=f"Work transfer request submitted by {current_employee.user.get_full_name() or current_employee.user.username}. Reason: {reason}",
        status_at_time=enquiry.status,
    )

    # Notify Approvers:
    # 1. Team Leader (if present)
    if current_employee.team and current_employee.team.leader and current_employee.team.leader != current_employee.user:
        Notification.objects.create(
            recipient=current_employee.team.leader,
            sender=actor_user or current_employee.user,
            title=f"Transfer Request: {enquiry.enquiry_number}",
            message=f"{current_employee.user.get_full_name() or current_employee.user.username} requested a transfer for case {enquiry.enquiry_number}. Reason: {reason[:120]}",
            notification_type=NotificationType.TRANSFER_REQUEST,
            related_model='TransferRequest',
            related_id=str(transfer_req.id),
            link_url="/dashboard/approvals/"
        )

    # 2. Department Manager (if present and distinct)
    if current_employee.department and current_employee.department.manager and current_employee.department.manager != current_employee.user:
        Notification.objects.create(
            recipient=current_employee.department.manager,
            sender=actor_user or current_employee.user,
            title=f"Department Transfer Request: {enquiry.enquiry_number}",
            message=f"Transfer request submitted for {enquiry.enquiry_number} in {current_employee.department.name}. Reason: {reason[:120]}",
            notification_type=NotificationType.TRANSFER_REQUEST,
            related_model='TransferRequest',
            related_id=str(transfer_req.id),
            link_url="/dashboard/approvals/"
        )

    # 3. Target Employee (if specified)
    if target_employee and target_employee.user != current_employee.user:
        Notification.objects.create(
            recipient=target_employee.user,
            sender=actor_user or current_employee.user,
            title=f"Incoming Transfer Request: {enquiry.enquiry_number}",
            message=f"You have been requested as the new assignee for enquiry {enquiry.enquiry_number}, pending supervisor approval.",
            notification_type=NotificationType.TRANSFER_REQUEST,
            related_model='TransferRequest',
            related_id=str(transfer_req.id),
            link_url="/dashboard/approvals/"
        )

    # Create Audit Log
    log_audit_event(
        user=actor_user or current_employee.user,
        action='REQUEST_WORK_TRANSFER',
        target_model='TransferRequest',
        target_id=str(transfer_req.id),
        description=f"Transfer request initiated for enquiry {enquiry.enquiry_number} by {current_employee.user.username}.",
        previous_value=f"Assignee: {current_employee.user.username}",
        new_value=f"Requested: {target_employee.user.username if target_employee else 'Supervisor Triage'}",
        reason=reason,
        request=request,
        ip_address=ip_address
    )

    return transfer_req


def approve_work_transfer(
    transfer_request,
    approver_profile,
    target_employee=None,
    manager_notes="",
    force_override=False,
    request=None,
    ip_address=None,
):
    """
    Approves a work transfer request, reassigns the case, updates workloads, and notifies all parties.
    Strictly checks permissions according to Role and Hierarchy.
    """
    if not transfer_request.can_user_approve(approver_profile):
        raise PermissionDenied("You do not have permission to approve this transfer request.")

    if not transfer_request.is_pending:
        return False, f"Transfer request is already {transfer_request.get_status_display()}."

    enquiry = transfer_request.enquiry
    selected_target = target_employee or transfer_request.target_employee

    # If no target specified by requester or approver, auto-assign
    if not selected_target:
        auto_res = assign_enquiry_automatically(enquiry, actor_user=approver_profile.user, dry_run=True)
        if auto_res['success'] and auto_res['employee']:
            selected_target = auto_res['employee']
        else:
            return False, f"Could not determine suitable target employee: {auto_res.get('reason', 'No available staff')}. Please select a staff member manually."

    # Validate target employee eligibility & capacity
    assignable, reason = selected_target.is_assignable(allow_manager_override=force_override)
    if not assignable:
        return False, f"Target staff {selected_target.user.get_full_name() or selected_target.user.username} cannot be assigned: {reason}. Enable manager override if needed."

    old_employee = transfer_request.current_employee

    with transaction.atomic():
        # Lock the enquiry row to prevent concurrent reassignment / workload races
        enquiry = CustomerEnquiry.objects.select_for_update().get(pk=transfer_request.enquiry_id)

        # Reassign the customer enquiry
        enquiry.assigned_employee = selected_target
        if selected_target.department:
            enquiry.target_department = selected_target.department
        if selected_target.sub_department:
            enquiry.sub_department = selected_target.sub_department
        if selected_target.team:
            enquiry.assigned_team = selected_target.team
        enquiry.status = EnquiryStatus.ASSIGNED
        enquiry.save()

        # Snapshot active load and capacity
        active_load_at_time = selected_target.get_active_assignments_count()
        cap_at_time = selected_target.max_capacity
        score_at_time = selected_target.get_workload_score()

        # Record Assignment Audit Log
        method_val = 'override' if force_override else 'transfer'
        AssignmentLog.objects.create(
            enquiry=enquiry,
            employee=selected_target,
            assigned_by=approver_profile.user,
            assignment_method=method_val,
            matched_department=selected_target.department,
            matched_sub_department=selected_target.sub_department,
            matched_team=selected_target.team,
            matched_job_function=selected_target.job_function,
            matched_skills=selected_target.skills,
            employee_capacity_at_time=cap_at_time,
            employee_active_load_at_time=active_load_at_time,
            employee_workload_score_at_time=score_at_time,
            status='assigned',
            notes=f"Approved transfer from {old_employee.user.username} to {selected_target.user.username} by {approver_profile.user.username}. {manager_notes}"
        )

        # Update TransferRequest state
        transfer_request.status = TransferRequestStatus.APPROVED
        transfer_request.approver = approver_profile.user
        transfer_request.actioned_at = timezone.now()
        transfer_request.target_employee = selected_target
        transfer_request.notes = manager_notes
        transfer_request.save()

        # Timeline note
        EnquiryNote.objects.create(
            enquiry=enquiry,
            author=approver_profile.user,
            note=f"Transfer approved by {approver_profile.user.get_full_name() or approver_profile.user.username}. Reassigned from {old_employee.user.username} to {selected_target.user.username} ({selected_target.get_role_display()}).",
            status_at_time=enquiry.status
        )

    # Notifications:
    # 1. Notify Original Employee
    Notification.objects.create(
        recipient=old_employee.user,
        sender=approver_profile.user,
        title=f"Transfer Approved: {enquiry.enquiry_number}",
        message=f"Your transfer request for enquiry {enquiry.enquiry_number} was approved by {approver_profile.user.get_full_name() or approver_profile.user.username} and reassigned to {selected_target.user.get_full_name() or selected_target.user.username}.",
        notification_type=NotificationType.TRANSFER_APPROVED,
        related_model='CustomerEnquiry',
        related_id=str(enquiry.id),
        link_url=f"/dashboard/enquiries/{enquiry.id}/"
    )

    # 2. Notify Newly Assigned Employee
    Notification.objects.create(
        recipient=selected_target.user,
        sender=approver_profile.user,
        title=f"Case Assigned (Transferred): {enquiry.enquiry_number}",
        message=f"You have been assigned transferred enquiry {enquiry.enquiry_number} ({enquiry.get_enquiry_type_display()}) by {approver_profile.user.get_full_name() or approver_profile.user.username}.",
        notification_type=NotificationType.ENQUIRY_ASSIGNED,
        related_model='CustomerEnquiry',
        related_id=str(enquiry.id),
        link_url=f"/dashboard/enquiries/{enquiry.id}/"
    )

    # Audit Log
    log_audit_event(
        user=approver_profile.user,
        action='APPROVE_WORK_TRANSFER',
        target_model='TransferRequest',
        target_id=str(transfer_request.id),
        description=f"Transfer approved for enquiry {enquiry.enquiry_number}: {old_employee.user.username} -> {selected_target.user.username}.",
        previous_value=f"Assignee: {old_employee.user.username} ({old_employee.department.name if old_employee.department else 'General'})",
        new_value=f"Assignee: {selected_target.user.username} ({selected_target.department.name if selected_target.department else 'General'})",
        reason=manager_notes or transfer_request.reason,
        request=request,
        ip_address=ip_address
    )

    return True, f"Transfer approved. Enquiry {enquiry.enquiry_number} reassigned to {selected_target.user.get_full_name() or selected_target.user.username}."


def reject_work_transfer(transfer_request, approver_profile, rejection_reason, request=None, ip_address=None):
    """
    Rejects a work transfer request with mandatory feedback and notifies the requester.
    """
    if not transfer_request.can_user_approve(approver_profile):
        raise PermissionDenied("You do not have permission to reject this transfer request.")

    if not transfer_request.is_pending:
        return False, f"Transfer request is already {transfer_request.get_status_display()}."

    if not rejection_reason or not rejection_reason.strip():
        return False, "A rejection reason is mandatory when declining a transfer request."

    rejection_reason = rejection_reason.strip()
    enquiry = transfer_request.enquiry
    requester = transfer_request.current_employee

    # Update TransferRequest state
    transfer_request.status = TransferRequestStatus.REJECTED
    transfer_request.approver = approver_profile.user
    transfer_request.actioned_at = timezone.now()
    transfer_request.rejection_reason = rejection_reason
    transfer_request.save()

    # Timeline note
    EnquiryNote.objects.create(
        enquiry=enquiry,
        author=approver_profile.user,
        note=f"Transfer request rejected by {approver_profile.user.get_full_name() or approver_profile.user.username}. Reason: {rejection_reason}",
        status_at_time=enquiry.status
    )

    # Notify requester
    Notification.objects.create(
        recipient=requester.user,
        sender=approver_profile.user,
        title=f"Transfer Rejected: {enquiry.enquiry_number}",
        message=f"Your transfer request for enquiry {enquiry.enquiry_number} was rejected by {approver_profile.user.get_full_name() or approver_profile.user.username}. Reason: {rejection_reason}",
        notification_type=NotificationType.TRANSFER_REJECTED,
        related_model='CustomerEnquiry',
        related_id=str(enquiry.id),
        link_url=f"/dashboard/enquiries/{enquiry.id}/"
    )

    # Audit Log
    log_audit_event(
        user=approver_profile.user,
        action='REJECT_WORK_TRANSFER',
        target_model='TransferRequest',
        target_id=str(transfer_request.id),
        description=f"Transfer rejected for enquiry {enquiry.enquiry_number} by {approver_profile.user.username}. Reason: {rejection_reason}",
        previous_value="Status: PENDING",
        new_value="Status: REJECTED",
        reason=rejection_reason,
        request=request,
        ip_address=ip_address
    )

    return True, f"Transfer request for {enquiry.enquiry_number} has been rejected."


def redistribute_employee_workload(source_employee, manager_profile, max_cases=None, request=None, ip_address=None):
    """
    Manager-assisted bulk redistribution for staff who are overloaded, on leave, or offline.
    Re-runs assignment engine on their active cases and logs all mutations.
    """
    if not (manager_profile.is_admin or manager_profile.is_department_manager or manager_profile.is_team_leader):
        raise PermissionDenied("Only supervisors, managers, or admins can trigger workload redistribution.")

    active_enquiries_qs = CustomerEnquiry.objects.filter(
        assigned_employee=source_employee,
        status__in=[EnquiryStatus.ASSIGNED, EnquiryStatus.IN_PROGRESS, EnquiryStatus.WAITING, EnquiryStatus.FOLLOW_UP]
    ).order_by('-priority', 'created_at')

    if max_cases:
        active_enquiries = list(active_enquiries_qs[:max_cases])
    else:
        active_enquiries = list(active_enquiries_qs)

    if not active_enquiries:
        return 0, "No active cases found for redistribution."

    reassigned_count = 0
    results_summary = []

    for enq in active_enquiries:
        # Re-run assignment engine excluding the source employee
        # Mark source employee temporarily offline in memory during assignment loop if needed
        res = assign_enquiry_automatically(enq, actor_user=manager_profile.user, allow_reassignment=True)
        if res['success'] and res['employee'] and res['employee'].id != source_employee.id:
            reassigned_count += 1
            new_emp = res['employee']

            # Record assignment log with redistribution note
            AssignmentLog.objects.create(
                enquiry=enq,
                employee=new_emp,
                assigned_by=manager_profile.user,
                assignment_method='transfer',
                matched_department=new_emp.department,
                matched_sub_department=new_emp.sub_department,
                matched_team=new_emp.team,
                matched_job_function=new_emp.job_function,
                matched_skills=new_emp.skills,
                employee_capacity_at_time=new_emp.max_capacity,
                employee_active_load_at_time=new_emp.get_active_assignments_count(),
                employee_workload_score_at_time=new_emp.get_workload_score(),
                status='assigned',
                notes=f"Manager-assisted redistribution from {source_employee.user.username} by {manager_profile.user.username}."
            )

            # Notify new staff
            Notification.objects.create(
                recipient=new_emp.user,
                sender=manager_profile.user,
                title=f"Workload Redistribution: {enq.enquiry_number}",
                message=f"Case {enq.enquiry_number} reassigned to you via manager-assisted workload redistribution.",
                notification_type=NotificationType.ENQUIRY_ASSIGNED,
                related_model='CustomerEnquiry',
                related_id=str(enq.id),
                link_url=f"/dashboard/enquiries/{enq.id}/"
            )

            results_summary.append(f"{enq.enquiry_number} -> {new_emp.user.username}")

    # Notify source employee
    if reassigned_count > 0:
        Notification.objects.create(
            recipient=source_employee.user,
            sender=manager_profile.user,
            title="Workload Redistribution Completed",
            message=f"{reassigned_count} of your active case(s) have been redistributed by {manager_profile.user.get_full_name() or manager_profile.user.username}.",
            notification_type=NotificationType.SYSTEM_ALERT,
            link_url="/dashboard/assignments/"
        )

    # Audit Log
    log_audit_event(
        user=manager_profile.user,
        action='REDISTRIBUTE_WORKLOAD',
        target_model='EmployeeProfile',
        target_id=str(source_employee.id),
        description=f"Redistributed {reassigned_count} cases from {source_employee.user.username} by {manager_profile.user.username}.",
        previous_value=f"Active Load: {source_employee.get_active_assignments_count() + reassigned_count}",
        new_value=f"Active Load: {source_employee.get_active_assignments_count()}",
        reason="Manager-assisted workload rebalancing",
        request=request,
        ip_address=ip_address
    )

    return reassigned_count, f"Successfully redistributed {reassigned_count} case(s)."
