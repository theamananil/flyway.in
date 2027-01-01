from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from .models import (
    CustomerEnquiry,
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    Role,
    AvailabilityStatus,
    EnquiryStatus,
    EnquiryPriority,
    EnquiryType,
    AssignmentLog,
    EnquiryNote,
    AuditLog,
    Notification,
    NotificationType
)
from .notifications import notify_employee_assignment


# ==============================================================================
# Service to Organization Mapping Matrix
# ==============================================================================
SERVICE_ORGANIZATION_MAP = {
    EnquiryType.FLIGHT: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Flight Services',
        'sub_dept_code': 'OPS-FLT',
        'job_function': 'Flight Ticketing',
        'skills': ['Amadeus', 'GDS', 'Flight', 'Ticketing', 'IATA', 'Aviation', 'Sabre', 'Airfare', 'BSP'],
    },
    EnquiryType.VISA: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Visa Services',
        'sub_dept_code': 'OPS-VSA',
        'job_function': 'Visa Processing',
        'skills': ['Visa', 'Schengen', 'Embassy', 'Biometrics', 'Passport', 'Consulate', 'Documentation'],
    },
    EnquiryType.HOLIDAY: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Holiday Packages',
        'sub_dept_code': 'OPS-HOL',
        'job_function': 'Holiday Consultant',
        'skills': ['Holiday', 'Package', 'Itinerary', 'Tour', 'Resort', 'Travel', 'Custom Tour', 'Luxury'],
    },
    EnquiryType.TRAVEL: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Travel & Sales',
        'sub_dept_code': 'OPS-SLS',
        'job_function': 'Travel Sales Consultant',
        'skills': ['Travel', 'Itinerary', 'Booking', 'Sales', 'Tourism', 'Consultant'],
    },
    EnquiryType.HOTEL: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Hotel Services',
        'sub_dept_code': 'OPS-HTL',
        'job_function': 'Hotel Reservations',
        'skills': ['Hotel', 'Accommodation', 'Resort', 'Hospitality', 'Voucher', 'Booking', 'Beds'],
    },
    EnquiryType.CHARTER: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Charter Services',
        'sub_dept_code': 'OPS-CHR',
        'job_function': 'Charter Broker',
        'skills': ['Charter', 'Private Jet', 'Aircraft', 'Helicopter', 'Aviation Fleet', 'VIP', 'Slot'],
    },
    EnquiryType.CARGO: {
        'dept_code': 'MKT-BUS',
        'dept_name': 'Marketing & Business',
        'sub_dept_name': 'Cargo & Logistics',
        'sub_dept_code': 'MKT-CRG',
        'job_function': 'Cargo Logistics Specialist',
        'skills': ['Cargo', 'Freight', 'Air Waybill', 'Logistics', 'Customs', 'Shipping', 'Dangerous Goods'],
    },
    EnquiryType.PARTNERSHIP: {
        'dept_code': 'MKT-BUS',
        'dept_name': 'Marketing & Business',
        'sub_dept_name': 'Partnerships & Business',
        'sub_dept_code': 'MKT-PTN',
        'job_function': 'Business Development',
        'skills': ['Partnership', 'Corporate', 'B2B', 'Contract', 'Affiliate', 'Business Development', 'Strategic Alliance'],
    },
    EnquiryType.BUSINESS: {
        'dept_code': 'MKT-BUS',
        'dept_name': 'Marketing & Business',
        'sub_dept_name': 'Partnerships & Business',
        'sub_dept_code': 'MKT-PTN',
        'job_function': 'Corporate Accounts',
        'skills': ['Corporate', 'B2B', 'Contract', 'Business', 'Executive Travel', 'Accounts'],
    },
    EnquiryType.GENERAL_CONTACT: {
        'dept_code': 'TRV-OPS',
        'dept_name': 'Travel & Operations',
        'sub_dept_name': 'Travel Operations',
        'sub_dept_code': 'OPS-TRV',
        'job_function': 'Client Support Specialist',
        'skills': ['Support', 'Customer Service', 'Consulting', 'Enquiry', 'Client Care'],
    },
}


def resolve_enquiry_routing_targets(enquiry):
    """Resolves target Department, SubDepartment, Job Function, and Required Skills based on enquiry data."""
    config = SERVICE_ORGANIZATION_MAP.get(enquiry.enquiry_type, SERVICE_ORGANIZATION_MAP[EnquiryType.GENERAL_CONTACT])

    # 1. Department
    dept = None
    if enquiry.target_department:
        dept = enquiry.target_department
    else:
        dept = Department.objects.filter(
            Q(code=config['dept_code']) | Q(name__icontains=config['dept_name']),
            is_active=True
        ).first()
        if not dept:
            dept = Department.objects.filter(is_active=True).first()

    # 2. Sub-Department
    sub_dept = None
    if enquiry.sub_department:
        sub_dept = enquiry.sub_department
    elif dept:
        sub_dept = SubDepartment.objects.filter(
            department=dept,
            name__icontains=config['sub_dept_name'].split()[0],
            is_active=True
        ).first()
        if not sub_dept:
            sub_dept = SubDepartment.objects.filter(department=dept, is_active=True).first()

    # 3. Required skills list
    req_skills = list(config['skills'])
    # Enrich skills based on destination or message
    if enquiry.destination:
        req_skills.append(enquiry.destination)
    if 'schengen' in enquiry.message.lower() or 'schengen' in enquiry.subject.lower():
        req_skills.append('Schengen')
    if 'amadeus' in enquiry.message.lower():
        req_skills.append('Amadeus')

    return {
        'department': dept,
        'sub_department': sub_dept,
        'job_function': config['job_function'],
        'required_skills': req_skills,
    }


def evaluate_employee_for_enquiry(employee, enquiry, target_sub_dept, target_job_function, required_skills):
    """Evaluates an employee candidate and computes an intelligent suitability score."""
    # 1. Eligibility Check
    assignable, reason = employee.is_assignable()
    if not assignable:
        return {
            'employee': employee,
            'eligible': False,
            'reason': reason,
            'score': -100,
        }

    # 2. Role constraints: Super Admins are executive and omitted from routine ticket queue
    if employee.role == Role.SUPER_ADMIN:
        return {
            'employee': employee,
            'eligible': False,
            'reason': 'Super Admin excluded from direct automated case queue.',
            'score': -100,
        }

    # Intern constraint: Interns cannot receive High or Urgent enquiries
    if employee.role == Role.INTERN and enquiry.priority in [EnquiryPriority.HIGH, EnquiryPriority.URGENT]:
        return {
            'employee': employee,
            'eligible': False,
            'reason': 'Intern not permitted to handle High/Urgent priority enquiries.',
            'score': -100,
        }

    # 3. Workload & Headroom calculation
    active_load = employee.get_active_assignments_count()
    max_cap = employee.max_capacity
    workload_score = employee.get_workload_score()
    headroom = employee.get_available_capacity()

    # 4. Skill Matching
    emp_skills_list = [s.lower() for s in employee.get_skills_list()]
    matched_skills = []
    for sk in required_skills:
        sk_lower = sk.lower()
        if any(sk_lower in emp_sk or emp_sk in sk_lower for emp_sk in emp_skills_list):
            matched_skills.append(sk)
        elif sk_lower in employee.skills.lower():
            matched_skills.append(sk)

    skill_match_count = len(matched_skills)

    # 5. Job Function & Hierarchy Alignment
    job_function_match = False
    if employee.job_function and target_job_function:
        if target_job_function.lower() in employee.job_function.lower() or employee.job_function.lower() in target_job_function.lower():
            job_function_match = True

    sub_dept_match = bool(target_sub_dept and employee.sub_department_id == target_sub_dept.id)

    # 6. Composite Rank Score Calculation
    # - Base: remaining headroom points (100 - workload_score)
    # - Headroom multiplier: 5 points per free slot
    # - Skill match multiplier: 20 points per matched skill
    # - Job function match bonus: 25 points
    # - Sub-department specialization bonus: 25 points
    score = (100 - workload_score) + (headroom * 5) + (skill_match_count * 20)
    if job_function_match:
        score += 25
    if sub_dept_match:
        score += 25

    # Role operational priority: Frontline operational employees & team leaders prioritized over management
    if employee.role in [Role.EMPLOYEE, Role.TEAM_LEADER]:
        score += 30
    elif employee.role in [Role.DEPARTMENT_MANAGER, Role.ADMIN]:
        score -= 40

    # Priority adjustments:
    if enquiry.priority in [EnquiryPriority.HIGH, EnquiryPriority.URGENT]:
        # Favor senior employees / team leaders with high skill match
        if employee.role in [Role.TEAM_LEADER, Role.EMPLOYEE]:
            score += 20
        score += (skill_match_count * 10)
    elif enquiry.priority == EnquiryPriority.LOW:
        # Give interns a fair learning allocation if qualified
        if employee.role == Role.INTERN:
            score += 15

    return {
        'employee': employee,
        'eligible': True,
        'reason': 'Eligible with available capacity.',
        'score': score,
        'workload_score': workload_score,
        'headroom': headroom,
        'active_load': active_load,
        'matched_skills': matched_skills,
        'job_function_match': job_function_match,
        'sub_dept_match': sub_dept_match,
    }


def assign_enquiry_automatically(enquiry, actor_user=None, dry_run=False, allow_reassignment=False):
    """
    Executes the comprehensive 12-step automated assignment engine for a customer enquiry.
    Returns: dict with 'success', 'employee', 'log', and 'reason'.
    """
    # 0. Check system-wide auto-assignment toggle
    from .models import SystemSetting
    sys_settings = SystemSetting.get_settings()
    if not sys_settings.auto_assignment_enabled:
        failure_msg = "Automated case allocation is currently disabled in System Settings."
        return _handle_assignment_failure(enquiry, failure_msg, resolve_enquiry_routing_targets(enquiry), actor_user, dry_run)

    # 1-6. Identify Service, Hierarchy and Skills
    targets = resolve_enquiry_routing_targets(enquiry)
    target_dept = targets['department']
    target_sub_dept = targets['sub_department']
    target_job_function = targets['job_function']
    required_skills = targets['required_skills']

    if not target_dept:
        failure_msg = "No operational department configured for automated assignment."
        return _handle_assignment_failure(enquiry, failure_msg, targets, actor_user, dry_run)

    # 7. Candidate Pool: Active personnel in target department only.
    # We do NOT fall back to other departments — that would route enquiries to
    # unrelated specialists. Instead we escalate for manual allocation.
    candidate_qs = EmployeeProfile.objects.filter(
        department=target_dept,
        is_active=True,
        user__is_active=True
    ).select_related('user', 'department', 'sub_department', 'team')

    if not candidate_qs.exists():
        failure_msg = f"No active staff members found in department '{target_dept.name}'. Manual assignment required."
        return _handle_assignment_failure(enquiry, failure_msg, targets, actor_user, dry_run)

    # 8-12. Evaluate all candidates
    evaluated_candidates = []
    ineligible_reasons = []

    for candidate in candidate_qs:
        eval_result = evaluate_employee_for_enquiry(
            candidate, enquiry, target_sub_dept, target_job_function, required_skills
        )
        if eval_result['eligible']:
            evaluated_candidates.append(eval_result)
        else:
            ineligible_reasons.append(f"{candidate.user.get_full_name() or candidate.user.username}: {eval_result['reason']}")

    # Check if we have eligible candidates
    if not evaluated_candidates:
        reasons_summary = "; ".join(ineligible_reasons[:3])
        failure_msg = f"No eligible staff available in '{target_dept.name}'. Constraints: {reasons_summary}"
        return _handle_assignment_failure(enquiry, failure_msg, targets, actor_user, dry_run)

    # Sort eligible candidates by:
    # 1. Composite score (highest first)
    # 2. Active load (lowest first)
    # 3. Available capacity (highest first)
    evaluated_candidates.sort(
        key=lambda x: (x['score'], -x['active_load'], x['headroom']),
        reverse=True
    )

    best_match = evaluated_candidates[0]
    best_employee = best_match['employee']

    if dry_run:
        return {
            'success': True,
            'employee': best_employee,
            'evaluated_candidates': evaluated_candidates,
            'reason': f"Selected {best_employee.user.username} with rank score {best_match['score']} ({best_match['workload_score']}% load).",
            'targets': targets,
        }

    # 13. Execute Assignment Mutation — wrapped in atomic transaction with
    # row-level locking so two concurrent requests cannot select the same
    # employee based on stale workload counts.
    with transaction.atomic():
        # Re-fetch the enquiry and lock it to prevent duplicate assignment
        try:
            locked_enquiry = CustomerEnquiry.objects.select_for_update(nowait=True).get(pk=enquiry.pk)
        except Exception:
            # Another process already locked this enquiry — bail out safely
            return {
                'success': False,
                'employee': None,
                'reason': 'Assignment skipped: enquiry is being processed by another request.',
                'targets': targets,
            }

        # Verify the enquiry has not already been assigned while we were scoring.
        # Skip this guard when allow_reassignment is True (e.g., manager-assisted redistribution).
        if not allow_reassignment and locked_enquiry.assigned_employee_id and locked_enquiry.status != EnquiryStatus.NEW:
            return {
                'success': False,
                'employee': None,
                'reason': 'Enquiry was already assigned by a concurrent process.',
                'targets': targets,
            }

        locked_enquiry.assigned_employee = best_employee
        locked_enquiry.target_department = target_dept
        if target_sub_dept:
            locked_enquiry.sub_department = target_sub_dept
        if best_employee.team:
            locked_enquiry.assigned_team = best_employee.team
        locked_enquiry.status = EnquiryStatus.ASSIGNED
        locked_enquiry.auto_assigned = True
        locked_enquiry.auto_assignment_failed = False
        locked_enquiry.assignment_failure_reason = ""
        locked_enquiry.save()

        # Keep reference in sync for the return value
        enquiry.pk  # ensure pk is still available

        # Create Assignment Audit Log
        matched_skills_str = ", ".join(best_match['matched_skills']) if best_match['matched_skills'] else "General Qualification"
        log = AssignmentLog.objects.create(
            enquiry=locked_enquiry,
            employee=best_employee,
            assigned_by=actor_user,
            assignment_method='automatic',
            matched_department=target_dept,
            matched_sub_department=target_sub_dept,
            matched_team=best_employee.team,
            matched_job_function=target_job_function,
            matched_skills=matched_skills_str,
            employee_capacity_at_time=best_employee.max_capacity,
            employee_active_load_at_time=best_match['active_load'],
            employee_workload_score_at_time=best_match['workload_score'],
            status='assigned',
            notes=(
                f"Automated assignment match (Rank score: {best_match['score']}, "
                f"Headroom: {best_match['headroom']} slots, Skills: {matched_skills_str})."
            )
        )

        # Timeline note
        EnquiryNote.objects.create(
            enquiry=locked_enquiry,
            author=actor_user or best_employee.user,
            note=(
                f"Automated assignment to "
                f"{best_employee.user.get_full_name() or best_employee.user.username} "
                f"({best_employee.get_role_display()}) based on "
                f"{target_sub_dept.name if target_sub_dept else target_dept.name} "
                f"skill matching and capacity "
                f"({best_match['active_load'] + 1}/{best_employee.max_capacity} active)."
            ),
            status_at_time=locked_enquiry.status
        )

        # Audit log (inside transaction so it rolls back if assignment fails)
        from .audit_service import log_audit_event
        log_audit_event(
            user=actor_user,
            action='AUTO_ASSIGN_ENQUIRY',
            target_model='CustomerEnquiry',
            target_id=str(locked_enquiry.id),
            description=(
                f"Automated engine assigned enquiry "
                f"{locked_enquiry.enquiry_number} to {best_employee.user.username}."
            )
        )

    # Dispatch notification OUTSIDE the transaction so a slow email
    # service cannot hold the database lock open.
    # NOTE: keyword argument is 'assigned_by' matching notify_employee_assignment signature.
    notify_employee_assignment(locked_enquiry, best_employee, assigned_by=actor_user)

    return {
        'success': True,
        'employee': best_employee,
        'log': log,
        'reason': f"Assigned to {best_employee.user.get_full_name() or best_employee.user.username}.",
        'targets': targets,
    }


def _handle_assignment_failure(enquiry, failure_reason, targets, actor_user, dry_run):
    """Handles assignment failure: marks escalation, logs decision, and notifies managers."""
    if dry_run:
        return {
            'success': False,
            'employee': None,
            'reason': failure_reason,
            'targets': targets,
        }

    target_dept = targets.get('department')
    target_sub_dept = targets.get('sub_department')

    enquiry.status = EnquiryStatus.NEW
    enquiry.auto_assigned = False
    enquiry.auto_assignment_failed = True
    enquiry.assignment_failure_reason = failure_reason
    if target_dept:
        enquiry.target_department = target_dept
    if target_sub_dept:
        enquiry.sub_department = target_sub_dept
    enquiry.save()

    # Record Failed Assignment Log
    log = AssignmentLog.objects.create(
        enquiry=enquiry,
        employee=None,
        assigned_by=actor_user,
        assignment_method='escalation',
        matched_department=target_dept,
        matched_sub_department=target_sub_dept,
        status='failed',
        notes=f"Automated assignment failed: {failure_reason}"
    )

    # Add Timeline Note
    EnquiryNote.objects.create(
        enquiry=enquiry,
        author=actor_user,
        note=f"Automatic assignment failed: {failure_reason}. Escalated to department supervisor for manual allocation.",
        status_at_time=enquiry.status
    )

    # Notify Manager or Super Admins
    recipients = []
    if target_dept and target_dept.manager:
        recipients.append(target_dept.manager)
    if not recipients:
        recipients = list(EmployeeProfile.objects.filter(role__in=[Role.SUPER_ADMIN, Role.ADMIN], is_active=True).values_list('user', flat=True))

    for recip_user in recipients:
        user_obj = recip_user if hasattr(recip_user, 'username') else EmployeeProfile.objects.get(user_id=recip_user).user
        Notification.objects.create(
            recipient=user_obj,
            title=f"Escalation: Manual Assignment Required ({enquiry.enquiry_number})",
            message=f"Enquiry {enquiry.enquiry_number} ({enquiry.get_enquiry_type_display()}) could not be assigned automatically: {failure_reason}",
            notification_type=NotificationType.ESCALATION,
            related_model='CustomerEnquiry',
            related_id=str(enquiry.id),
            link_url=f"/dashboard/enquiries/{enquiry.id}/"
        )

    return {
        'success': False,
        'employee': None,
        'log': log,
        'reason': failure_reason,
        'targets': targets,
    }
