import random
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Role(models.TextChoices):
    SUPER_ADMIN = 'super_admin', 'Super Admin'
    ADMIN = 'admin', 'Admin'
    DEPARTMENT_MANAGER = 'department_manager', 'Department Manager'
    TEAM_LEADER = 'team_leader', 'Team Leader'
    EMPLOYEE = 'employee', 'Employee'
    INTERN = 'intern', 'Intern'


class Department(models.Model):
    """Organizational department (e.g. Operations, Client Relations, Cargo, Technology, Marketing)."""
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=50, unique=True, blank=True)
    description = models.TextField(blank=True)
    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_departments'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('name',)
        verbose_name = 'Department'
        verbose_name_plural = 'Departments'

    def __str__(self):
        return self.name


class SubDepartment(models.Model):
    """Sub-unit within a department."""
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='sub_departments'
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('department', 'name')
        unique_together = ('department', 'name')
        verbose_name = 'Sub-Department'
        verbose_name_plural = 'Sub-Departments'

    def __str__(self):
        return f"{self.department.name} - {self.name}"


class Team(models.Model):
    """Operational team working within a department/sub-department."""
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='teams'
    )
    sub_department = models.ForeignKey(
        SubDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teams'
    )
    name = models.CharField(max_length=150)
    leader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_teams'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('department', 'name')
        verbose_name = 'Team'
        verbose_name_plural = 'Teams'

    def __str__(self):
        return f"{self.name} ({self.department.name})"


class EmploymentStatus(models.TextChoices):
    FULL_TIME = 'full_time', 'Full Time'
    PART_TIME = 'part_time', 'Part Time'
    CONTRACT = 'contract', 'Contract / Consultant'
    PROBATION = 'probation', 'Probationary'
    INTERN = 'internship', 'Internship'


class AvailabilityStatus(models.TextChoices):
    AVAILABLE = 'available', 'Available'
    BUSY = 'busy', 'Busy'
    AT_CAPACITY = 'at_capacity', 'At Capacity'
    ON_LEAVE = 'on_leave', 'On Leave'
    OFFLINE = 'offline', 'Offline'
    INACTIVE = 'inactive', 'Inactive'


class EmployeeProfile(models.Model):
    """Extended profile for all internal organization members across the 6 roles."""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee_profile'
    )
    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        help_text='System Role controlling application permissions.'
    )
    employee_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )
    sub_department = models.ForeignKey(
        SubDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members'
    )
    supervisor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='supervised_employees'
    )
    phone = models.CharField(max_length=30, blank=True)
    job_title = models.CharField(max_length=150, blank=True, help_text='Position title describing hierarchy rank.')
    job_function = models.CharField(
        max_length=150,
        blank=True,
        help_text='Operational work performed (e.g. Flight Ticketing, Visa Officer, Charter Broker).'
    )
    skills = models.TextField(
        blank=True,
        help_text='Comma-separated skills, certifications, and systems qualified for.'
    )
    bio = models.TextField(blank=True, help_text='Background summary and profile details.')
    joining_date = models.DateField(null=True, blank=True)
    employment_status = models.CharField(
        max_length=30,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.FULL_TIME
    )
    availability_status = models.CharField(
        max_length=30,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.AVAILABLE
    )
    capacity = models.PositiveIntegerField(
        default=10,
        help_text='Concurrent assigned workload capacity limit.'
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_available = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('user__first_name', 'user__last_name', 'user__username')
        verbose_name = 'Employee Profile'
        verbose_name_plural = 'Employee Profiles'

    def __init__(self, *args, **kwargs):
        # Support legacy designation kwarg during model instantiation
        if 'designation' in kwargs and 'job_title' not in kwargs:
            kwargs['job_title'] = kwargs.pop('designation')
        super().__init__(*args, **kwargs)

    @property
    def designation(self):
        """Backwards-compatible property accessor for job_title."""
        return self.job_title

    @designation.setter
    def designation(self, value):
        self.job_title = value or ''

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    def save(self, *args, **kwargs):
        # Synchronize active and available flags with status
        
        # Synchronize active and available flags with status
        if not self.is_active:
            self.availability_status = AvailabilityStatus.INACTIVE
            self.is_available = False
        elif self.availability_status in [AvailabilityStatus.ON_LEAVE, AvailabilityStatus.OFFLINE, AvailabilityStatus.INACTIVE]:
            self.is_available = False
        else:
            self.is_available = True

        super().save(*args, **kwargs)

    def get_skills_list(self):
        """Returns a clean list of trimmed skill tokens."""
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(',') if s.strip()]

    # --------------------------------------------------------------------------
    # Workload & Capacity Calculation Methods
    # --------------------------------------------------------------------------
    @property
    def max_capacity(self):
        return self.capacity or 10

    def get_active_assignments_count(self):
        """Calculates current in-flight workload (Assigned, In Progress, Waiting, Follow-up)."""
        active_statuses = ['assigned', 'in_progress', 'waiting', 'follow_up']
        return self.assigned_enquiries.filter(status__in=active_statuses).count()

    def get_pending_assignments_count(self):
        """Calculates queued/pending enquiries awaiting initial contact."""
        return self.assigned_enquiries.filter(status__in=['assigned', 'new']).count()

    def get_completed_assignments_count(self):
        """Calculates total successfully completed/closed enquiries."""
        return self.assigned_enquiries.filter(status__in=['completed', 'closed']).count()

    def get_available_capacity(self):
        """Calculates remaining available capacity headroom."""
        active = self.get_active_assignments_count()
        return max(0, self.max_capacity - active)

    def get_workload_score(self):
        """Returns workload utilization score as an integer percentage."""
        active = self.get_active_assignments_count()
        if self.max_capacity <= 0:
            return 100
        score = int(round((active / self.max_capacity) * 100))
        return score

    def is_overloaded(self):
        """Returns True if active assignments meet or exceed max capacity."""
        return self.get_active_assignments_count() >= self.max_capacity

    def is_at_capacity(self):
        """Returns True if active assignments meet or exceed max capacity."""
        return self.get_active_assignments_count() >= self.max_capacity

    def is_assignable(self, allow_manager_override=False):
        """Evaluates whether this employee can receive new automated customer enquiry assignments."""
        if allow_manager_override:
            return True, "Manager override permitted."

        if not self.is_active or self.availability_status == AvailabilityStatus.INACTIVE:
            return False, "Employee account is inactive."

        if self.availability_status == AvailabilityStatus.ON_LEAVE:
            return False, "Employee is currently on leave."

        if self.availability_status == AvailabilityStatus.OFFLINE:
            return False, "Employee is currently offline."

        if self.availability_status == AvailabilityStatus.AT_CAPACITY or self.is_overloaded():
            return False, f"Employee is at full capacity ({self.get_active_assignments_count()}/{self.max_capacity} active)."

        return True, "Employee is available for assignment."

    def get_workload_badge_class(self):
        score = self.get_workload_score()
        if score >= 100 or self.is_overloaded():
            return 'bg-rose-950/60 text-rose-400 border border-rose-800'
        elif score >= 75:
            return 'bg-amber-950/60 text-amber-400 border border-amber-800'
        elif score >= 40:
            return 'bg-blue-950/60 text-blue-400 border border-blue-800'
        else:
            return 'bg-emerald-950/60 text-emerald-400 border border-emerald-800'

    def get_availability_badge_class(self):
        return {
            AvailabilityStatus.AVAILABLE: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800',
            AvailabilityStatus.BUSY: 'bg-amber-950/60 text-amber-400 border border-amber-800',
            AvailabilityStatus.AT_CAPACITY: 'bg-rose-950/60 text-rose-400 border border-rose-800',
            AvailabilityStatus.ON_LEAVE: 'bg-indigo-950/60 text-indigo-400 border border-indigo-800',
            AvailabilityStatus.OFFLINE: 'bg-slate-800 text-slate-400 border border-slate-700',
            AvailabilityStatus.INACTIVE: 'bg-zinc-900 text-zinc-500 border border-zinc-700',
        }.get(self.availability_status, 'bg-slate-800 text-slate-300')

    def get_employment_badge_class(self):
        return {
            EmploymentStatus.FULL_TIME: 'bg-emerald-950/60 text-emerald-300 border border-emerald-800',
            EmploymentStatus.PART_TIME: 'bg-cyan-950/60 text-cyan-300 border border-cyan-800',
            EmploymentStatus.CONTRACT: 'bg-purple-950/60 text-purple-300 border border-purple-800',
            EmploymentStatus.PROBATION: 'bg-amber-950/60 text-amber-300 border border-amber-800',
            EmploymentStatus.INTERN: 'bg-blue-950/60 text-blue-300 border border-blue-800',
        }.get(self.employment_status, 'bg-slate-800 text-slate-300')

    @property
    def is_super_admin(self):
        return self.role == Role.SUPER_ADMIN or self.user.is_superuser

    @property
    def is_admin(self):
        return self.role in [Role.SUPER_ADMIN, Role.ADMIN] or self.user.is_superuser

    @property
    def is_department_manager(self):
        return self.role == Role.DEPARTMENT_MANAGER

    @property
    def is_team_leader(self):
        return self.role == Role.TEAM_LEADER

    @property
    def is_employee(self):
        return self.role == Role.EMPLOYEE

    @property
    def is_intern(self):
        return self.role == Role.INTERN

    def get_role_badge_class(self):
        """Tailwind badge color class helper."""
        classes = {
            Role.SUPER_ADMIN: 'bg-purple-900/30 text-purple-400 border border-purple-800',
            Role.ADMIN: 'bg-red-900/30 text-red-400 border border-red-800',
            Role.DEPARTMENT_MANAGER: 'bg-blue-900/30 text-blue-400 border border-blue-800',
            Role.TEAM_LEADER: 'bg-amber-900/30 text-amber-400 border border-amber-800',
            Role.EMPLOYEE: 'bg-emerald-900/30 text-emerald-400 border border-emerald-800',
            Role.INTERN: 'bg-slate-800 text-slate-300 border border-slate-700',
        }
        return classes.get(self.role, 'bg-slate-800 text-slate-300')


class EnquiryType(models.TextChoices):
    GENERAL_CONTACT = 'general_contact', 'General Contact'
    TRAVEL = 'travel', 'Travel Enquiry'
    HOLIDAY = 'holiday', 'Holiday Package'
    FLIGHT = 'flight', 'Flight Booking'
    HOTEL = 'hotel', 'Hotel Reservation'
    VISA = 'visa', 'Visa Assistance'
    CHARTER = 'charter', 'Charter Service'
    CARGO = 'cargo', 'Cargo & Logistics'
    BUSINESS = 'business', 'Business Enquiry'
    PARTNERSHIP = 'partnership', 'Partnership Proposal'


class EnquiryPriority(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    URGENT = 'urgent', 'Urgent'


class EnquiryStatus(models.TextChoices):
    NEW = 'new', 'New'
    ASSIGNED = 'assigned', 'Assigned'
    IN_PROGRESS = 'in_progress', 'In Progress'
    WAITING = 'waiting', 'Waiting'
    FOLLOW_UP = 'follow_up', 'Follow-up'
    COMPLETED = 'completed', 'Completed'
    CLOSED = 'closed', 'Closed'
    CANCELLED = 'cancelled', 'Cancelled'


class VIPTier(models.TextChoices):
    STANDARD = 'standard', 'Standard Client'
    SILVER = 'silver', 'Silver Member'
    GOLD = 'gold', 'Gold Corporate'
    PLATINUM_VIP = 'platinum_vip', 'Platinum VIP'


class Customer(models.Model):
    """Customer account, contact ledger, and CRM profile."""
    customer_number = models.CharField(max_length=64, unique=True, editable=False, db_index=True)
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customer_profile'
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=40, blank=True)
    company_name = models.CharField(max_length=150, blank=True)
    city_country = models.CharField(max_length=120, blank=True)
    address = models.TextField(blank=True)
    passport_number = models.CharField(max_length=50, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    nationality = models.CharField(max_length=100, blank=True)
    preferred_currency = models.CharField(max_length=10, default='INR')
    vip_tier = models.CharField(
        max_length=30,
        choices=VIPTier.choices,
        default=VIPTier.STANDARD,
        db_index=True
    )
    notes = models.TextField(blank=True, help_text='Internal client preferences and account notes.')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'

    def __str__(self):
        return f"[{self.customer_number}] {self.full_name} ({self.get_vip_tier_display()})"

    def save(self, *args, **kwargs):
        if not self.customer_number:
            year_month = timezone.now().strftime('%Y%m')
            candidate = f"CUST-{year_month}-{random.randint(1000, 9999)}"
            while Customer.objects.filter(customer_number=candidate).exists():
                candidate = f"CUST-{year_month}-{random.randint(1000, 9999)}"
            self.customer_number = candidate
        super().save(*args, **kwargs)

    def get_total_enquiries(self):
        return self.enquiries.count()

    def get_active_enquiries(self):
        return self.enquiries.exclude(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED, EnquiryStatus.CANCELLED]).count()

    def get_completed_enquiries(self):
        return self.enquiries.filter(status__in=[EnquiryStatus.COMPLETED, EnquiryStatus.CLOSED]).count()

    def get_vip_badge_class(self):
        classes = {
            VIPTier.STANDARD: 'bg-slate-800 text-slate-300 border border-slate-700',
            VIPTier.SILVER: 'bg-slate-700/60 text-slate-200 border border-slate-500',
            VIPTier.GOLD: 'bg-amber-950/60 text-amber-300 border border-amber-700',
            VIPTier.PLATINUM_VIP: 'bg-purple-950/70 text-purple-300 border border-purple-700 font-bold',
        }
        return classes.get(self.vip_tier, 'bg-slate-800 text-slate-300')


class CustomerEnquiry(models.Model):
    """Central unified customer enquiry system across all public touchpoints."""
    enquiry_number = models.CharField(max_length=64, unique=True, editable=False, db_index=True)
    tracking_token = models.CharField(max_length=64, blank=True, db_index=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries'
    )

    # Customer & Contact Information
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    company_name = models.CharField(max_length=150, blank=True)
    city_country = models.CharField(max_length=120, blank=True)

    # Enquiry Classification
    enquiry_type = models.CharField(
        max_length=50,
        choices=EnquiryType.choices,
        default=EnquiryType.GENERAL_CONTACT,
        db_index=True
    )
    related_service = models.CharField(max_length=150, blank=True)
    subject = models.CharField(max_length=200, blank=True)

    # Booking & Travel Details
    travel_date = models.DateField(null=True, blank=True)
    num_travelers = models.CharField(max_length=20, blank=True)
    room_or_cabin_type = models.CharField(max_length=50, blank=True)
    destination = models.CharField(max_length=150, blank=True)

    # Enquiry Message & Content
    message = models.TextField()
    internal_notes = models.TextField(blank=True, help_text='Internal staff notes on this customer enquiry')

    # Operational Management & Assignment
    priority = models.CharField(
        max_length=20,
        choices=EnquiryPriority.choices,
        default=EnquiryPriority.MEDIUM,
        db_index=True
    )
    status = models.CharField(
        max_length=30,
        choices=EnquiryStatus.choices,
        default=EnquiryStatus.NEW,
        db_index=True
    )
    target_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries'
    )
    sub_department = models.ForeignKey(
        SubDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries'
    )
    assigned_team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries'
    )
    assigned_employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_enquiries'
    )

    # Automated Assignment Metadata
    auto_assigned = models.BooleanField(default=False)
    auto_assignment_failed = models.BooleanField(default=False)
    assignment_failure_reason = models.TextField(blank=True)

    # Follow-Up Scheduling
    follow_up_date = models.DateField(null=True, blank=True)
    follow_up_notes = models.TextField(blank=True)

    # Metadata & Tracking
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    source_url = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Customer Enquiry'
        verbose_name_plural = 'Customer Enquiries'

    def __str__(self):
        return f"[{self.enquiry_number}] {self.full_name} — {self.get_enquiry_type_display()} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        import secrets
        if not self.enquiry_number:
            year_month = timezone.now().strftime('%Y%m')
            candidate = f"FLY-{year_month}-{random.randint(1000, 9999)}"
            while CustomerEnquiry.objects.filter(enquiry_number=candidate).exists():
                candidate = f"FLY-{year_month}-{random.randint(1000, 9999)}"
            self.enquiry_number = candidate
        if not self.tracking_token:
            self.tracking_token = secrets.token_urlsafe(24)
        super().save(*args, **kwargs)

    def get_status_badge_class(self):
        """Tailwind badge color helper for enquiry status."""
        classes = {
            EnquiryStatus.NEW: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/80',
            EnquiryStatus.ASSIGNED: 'bg-blue-950/60 text-blue-400 border border-blue-800/80',
            EnquiryStatus.IN_PROGRESS: 'bg-amber-950/60 text-amber-400 border border-amber-800/80',
            EnquiryStatus.WAITING: 'bg-purple-950/60 text-purple-400 border border-purple-800/80',
            EnquiryStatus.FOLLOW_UP: 'bg-cyan-950/60 text-cyan-400 border border-cyan-800/80',
            EnquiryStatus.COMPLETED: 'bg-emerald-900/40 text-emerald-300 border border-emerald-700/60',
            EnquiryStatus.CLOSED: 'bg-slate-900/60 text-slate-400 border border-slate-700/80',
            EnquiryStatus.CANCELLED: 'bg-rose-950/60 text-rose-400 border border-rose-800/80',
        }
        return classes.get(self.status, 'bg-slate-800 text-slate-300 border border-slate-700')

    def get_priority_badge_class(self):
        """Tailwind badge color helper for enquiry priority."""
        classes = {
            EnquiryPriority.LOW: 'text-slate-400 bg-slate-900 border border-slate-800',
            EnquiryPriority.MEDIUM: 'text-blue-400 bg-blue-950/40 border border-blue-800/60',
            EnquiryPriority.HIGH: 'text-amber-400 bg-amber-950/40 border border-amber-800/60',
            EnquiryPriority.URGENT: 'text-rose-400 bg-rose-950/50 border border-rose-800 font-bold animate-pulse',
        }
        return classes.get(self.priority, 'text-slate-300')

    @property
    def notes(self):
        return self.timeline_notes


class EnquiryNote(models.Model):
    """Chronological staff activity and communication notes on a customer enquiry."""
    enquiry = models.ForeignKey(
        CustomerEnquiry,
        on_delete=models.CASCADE,
        related_name='timeline_notes'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    note = models.TextField()
    status_at_time = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Enquiry Note'
        verbose_name_plural = 'Enquiry Notes'

    def __str__(self):
        return f"Note by {self.author} on {self.enquiry.enquiry_number} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class AuditLog(models.Model):
    """System-wide audit trail for compliance, traceability, data lineage and security."""
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=100, db_index=True)
    target_model = models.CharField(max_length=100, blank=True, db_index=True)
    target_id = models.CharField(max_length=50, blank=True, db_index=True)
    description = models.TextField(blank=True)
    previous_value = models.TextField(blank=True, help_text="State or value before the change.")
    new_value = models.TextField(blank=True, help_text="State or value after the change.")
    reason = models.TextField(blank=True, help_text="Operational justification or rationale.")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'

    def __str__(self):
        return f"[{self.created_at.strftime('%Y-%m-%d %H:%M')}] {self.user} - {self.action}"



class NotificationType(models.TextChoices):
    CUSTOMER_ENQUIRY = 'customer_enquiry', 'Customer Enquiry'
    ENQUIRY_ASSIGNED = 'enquiry_assigned', 'Enquiry Assigned'
    TASK_NEW = 'task_new', 'New Task'
    TRANSFER_REQUEST = 'transfer_request', 'Transfer Request'
    TRANSFER_APPROVED = 'transfer_approved', 'Transfer Approved'
    TRANSFER_REJECTED = 'transfer_rejected', 'Transfer Rejected'
    URGENT_ENQUIRY = 'urgent_enquiry', 'Urgent / VIP Enquiry'
    ESCALATION = 'escalation', 'Escalation Alert'
    SYSTEM_ALERT = 'system_alert', 'System Alert'


class Notification(models.Model):
    """Internal user notifications across tasks, enquiries, transfers, and escalations."""
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications'
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM_ALERT,
        db_index=True
    )
    related_model = models.CharField(max_length=100, blank=True)
    related_id = models.CharField(max_length=100, blank=True)
    link_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Internal Notification'
        verbose_name_plural = 'Internal Notifications'

    def __str__(self):
        return f"[{self.get_notification_type_display()}] To: {self.recipient.username} - {self.title}"

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])

    def get_badge_class(self):
        classes = {
            NotificationType.CUSTOMER_ENQUIRY: 'bg-blue-900/30 text-blue-400 border border-blue-800',
            NotificationType.ENQUIRY_ASSIGNED: 'bg-emerald-900/30 text-emerald-400 border border-emerald-800',
            NotificationType.TASK_NEW: 'bg-amber-900/30 text-amber-400 border border-amber-800',
            NotificationType.TRANSFER_REQUEST: 'bg-purple-900/30 text-purple-400 border border-purple-800',
            NotificationType.TRANSFER_APPROVED: 'bg-teal-900/30 text-teal-400 border border-teal-800',
            NotificationType.TRANSFER_REJECTED: 'bg-rose-900/30 text-rose-400 border border-rose-800',
            NotificationType.URGENT_ENQUIRY: 'bg-red-950/60 text-red-400 border border-red-800 font-bold',
            NotificationType.ESCALATION: 'bg-orange-950/60 text-orange-400 border border-orange-800 font-bold',
            NotificationType.SYSTEM_ALERT: 'bg-slate-800 text-slate-300 border border-slate-700',
        }
        return classes.get(self.notification_type, 'bg-slate-800 text-slate-300')

    def get_icon_class(self):
        icons = {
            NotificationType.CUSTOMER_ENQUIRY: 'fas fa-inbox text-blue-400',
            NotificationType.ENQUIRY_ASSIGNED: 'fas fa-user-check text-emerald-400',
            NotificationType.TASK_NEW: 'fas fa-list-check text-amber-400',
            NotificationType.TRANSFER_REQUEST: 'fas fa-right-left text-purple-400',
            NotificationType.TRANSFER_APPROVED: 'fas fa-circle-check text-teal-400',
            NotificationType.TRANSFER_REJECTED: 'fas fa-circle-xmark text-rose-400',
            NotificationType.URGENT_ENQUIRY: 'fas fa-triangle-exclamation text-red-400',
            NotificationType.ESCALATION: 'fas fa-arrow-trend-up text-orange-400',
            NotificationType.SYSTEM_ALERT: 'fas fa-bell text-slate-400',
        }
        return icons.get(self.notification_type, 'fas fa-bell text-slate-400')


class AssignmentLog(models.Model):
    """Complete audit record and decision log for every automated or manual enquiry assignment."""
    enquiry = models.ForeignKey(
        CustomerEnquiry,
        on_delete=models.CASCADE,
        related_name='assignment_logs'
    )
    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assignment_logs'
    )
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_workload_logs'
    )
    assigned_at = models.DateTimeField(default=timezone.now, db_index=True)
    assignment_method = models.CharField(
        max_length=30,
        choices=[
            ('automatic', 'Automatic Engine'),
            ('manual', 'Manual Allocation'),
            ('override', 'Manager Override'),
            ('transfer', 'Department Transfer'),
            ('escalation', 'Escalation Fallback'),
        ],
        default='automatic'
    )
    matched_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    matched_sub_department = models.ForeignKey(
        SubDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    matched_team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    matched_job_function = models.CharField(max_length=150, blank=True)
    matched_skills = models.TextField(blank=True)
    employee_capacity_at_time = models.PositiveIntegerField(default=10)
    employee_active_load_at_time = models.PositiveIntegerField(default=0)
    employee_workload_score_at_time = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=30,
        choices=[
            ('assigned', 'Assigned'),
            ('active', 'In Progress'),
            ('completed', 'Completed'),
            ('reassigned', 'Reassigned'),
            ('failed', 'Assignment Failed'),
        ],
        default='assigned'
    )
    notes = models.TextField(blank=True, help_text='Decision breakdown or failure reason.')

    class Meta:
        ordering = ('-assigned_at',)
        verbose_name = 'Assignment Log'
        verbose_name_plural = 'Assignment Logs'

    def __str__(self):
        emp_name = self.employee.user.username if self.employee else "Unassigned"
        return f"[{self.enquiry.enquiry_number}] -> {emp_name} ({self.get_assignment_method_display()}) at {self.assigned_at.strftime('%Y-%m-%d %H:%M')}"


class TransferRequestStatus(models.TextChoices):
    PENDING = 'pending', 'Pending Approval'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'
    CANCELLED = 'cancelled', 'Cancelled'


class TransferRequest(models.Model):
    """Formal work transfer and escalation request with supervisory approval workflow."""
    enquiry = models.ForeignKey(
        CustomerEnquiry,
        on_delete=models.CASCADE,
        related_name='transfer_requests'
    )
    current_employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name='initiated_transfers'
    )
    target_employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='incoming_transfers'
    )
    target_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='target_transfers'
    )
    target_sub_department = models.ForeignKey(
        SubDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='target_transfers'
    )
    reason = models.TextField(help_text="Reason for transfer request (e.g. domain expertise, overload, leave, language)")
    priority = models.CharField(
        max_length=20,
        choices=EnquiryPriority.choices,
        default=EnquiryPriority.MEDIUM
    )
    status = models.CharField(
        max_length=20,
        choices=TransferRequestStatus.choices,
        default=TransferRequestStatus.PENDING,
        db_index=True
    )
    approver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='actioned_transfers'
    )
    rejection_reason = models.TextField(blank=True, help_text="Mandatory feedback if transfer is rejected")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    actioned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Transfer Request'
        verbose_name_plural = 'Transfer Requests'

    def __str__(self):
        return f"Transfer [{self.enquiry.enquiry_number}] from {self.current_employee.user.username} ({self.get_status_display()})"

    @property
    def is_pending(self):
        return self.status == TransferRequestStatus.PENDING

    def get_status_badge_class(self):
        classes = {
            TransferRequestStatus.PENDING: 'bg-amber-950/60 text-amber-400 border border-amber-800',
            TransferRequestStatus.APPROVED: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800',
            TransferRequestStatus.REJECTED: 'bg-rose-950/60 text-rose-400 border border-rose-800',
            TransferRequestStatus.CANCELLED: 'bg-slate-800 text-slate-400 border border-slate-700',
        }
        return classes.get(self.status, 'bg-slate-800 text-slate-300')

    def can_user_approve(self, profile):
        """Validates if the reviewing employee profile has authority to approve/reject this transfer."""
        if not profile or not profile.is_active:
            return False
        if profile.is_super_admin or profile.is_admin:
            return True
        if profile.is_department_manager:
            dept_id = profile.department_id
            if not dept_id:
                return False
            # Can approve if request originates in their dept or is targeted to their dept or enquiry is in their dept
            return (
                self.current_employee.department_id == dept_id or
                (self.target_department_id and self.target_department_id == dept_id) or
                (self.enquiry.target_department_id == dept_id)
            )
        if profile.is_team_leader:
            team_id = profile.team_id
            if not team_id:
                return False
            # Can approve within team
            return (
                self.current_employee.team_id == team_id or
                (self.target_employee and self.target_employee.team_id == team_id)
            )
        return False


class TaskStatus(models.TextChoices):
    TODO = 'todo', 'To Do'
    IN_PROGRESS = 'in_progress', 'In Progress'
    REVIEW = 'review', 'In Review'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class Task(models.Model):
    """Internal operational tasks, delegated duties, action items, and project checklists."""
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks'
    )
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_tasks'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )
    related_enquiry = models.ForeignKey(
        CustomerEnquiry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='linked_tasks'
    )
    priority = models.CharField(
        max_length=20,
        choices=EnquiryPriority.choices,
        default=EnquiryPriority.MEDIUM
    )
    status = models.CharField(
        max_length=20,
        choices=TaskStatus.choices,
        default=TaskStatus.TODO,
        db_index=True
    )
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Internal Task'
        verbose_name_plural = 'Internal Tasks'

    def __str__(self):
        assignee = self.assigned_to.user.username if self.assigned_to else "Unassigned"
        return f"[{self.get_status_display()}] {self.title} -> {assignee}"

    def get_status_badge_class(self):
        classes = {
            TaskStatus.TODO: 'bg-slate-800 text-slate-300 border border-slate-700',
            TaskStatus.IN_PROGRESS: 'bg-amber-950/60 text-amber-400 border border-amber-800',
            TaskStatus.REVIEW: 'bg-blue-950/60 text-blue-400 border border-blue-800',
            TaskStatus.COMPLETED: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800',
            TaskStatus.CANCELLED: 'bg-rose-950/60 text-rose-400 border border-rose-800',
        }
        return classes.get(self.status, 'bg-slate-800 text-slate-300')

    def get_priority_badge_class(self):
        classes = {
            EnquiryPriority.LOW: 'text-slate-400 bg-slate-900 border border-slate-800',
            EnquiryPriority.MEDIUM: 'text-blue-400 bg-blue-950/40 border border-blue-800/60',
            EnquiryPriority.HIGH: 'text-amber-400 bg-amber-950/40 border border-amber-800/60',
            EnquiryPriority.URGENT: 'text-rose-400 bg-rose-950/50 border border-rose-800 font-bold',
        }
        return classes.get(self.priority, 'text-slate-300')


class SystemSetting(models.Model):
    """
    Persistent application and operational platform settings.
    Secrets and private API keys remain strictly in environment variables.
    """
    EMAIL_PROVIDER_CHOICES = [
        ('console', 'Development Console (Safe Mock)'),
        ('resend', 'Resend API'),
        ('smtp', 'Standard SMTP'),
    ]

    # Organization Profile
    organization_name = models.CharField(max_length=150, default="Flyway India Pvt Ltd")
    support_email = models.EmailField(default="info@flyway.in")
    contact_phone = models.CharField(max_length=50, default="+91 80 4000 5000")

    # Email & Notifications Configuration
    email_provider = models.CharField(
        max_length=30,
        choices=EMAIL_PROVIDER_CHOICES,
        default='console',
        help_text="Active email delivery provider (Resend, SMTP, or Dev Console)"
    )
    default_from_email = models.CharField(
        max_length=150,
        default="Flyway India <no-reply@flyway.in>",
        help_text="Default sender address in RFC 5322 format"
    )
    contact_notification_email = models.EmailField(default="info@flyway.in")
    careers_notification_email = models.EmailField(default="careers@flyway.in")
    partners_notification_email = models.EmailField(default="partners@flyway.in")

    # Notification Toggles
    email_notifications_enabled = models.BooleanField(
        default=True,
        help_text="Master toggle to enable/disable staff and system email dispatches"
    )
    urgent_alerts_enabled = models.BooleanField(
        default=True,
        help_text="Send immediate email alerts for VIP and urgent enquiries"
    )
    customer_confirmation_emails = models.BooleanField(
        default=True,
        help_text="Send automated confirmation and receipt emails to customers"
    )

    # Intelligent Assignment Engine Configuration
    auto_assignment_enabled = models.BooleanField(
        default=True,
        help_text="Enable automatic skill- and capacity-based case allocation"
    )
    default_capacity_ceiling = models.PositiveIntegerField(
        default=10,
        help_text="Default maximum concurrent cases per employee"
    )
    urgent_priority_weight = models.PositiveIntegerField(
        default=2,
        help_text="Workload weight multiplier for urgent/VIP inquiries"
    )
    max_overload_threshold = models.PositiveIntegerField(
        default=80,
        help_text="Percentage workload ratio (active/capacity) to trigger overload status"
    )

    # General System Parameters
    maintenance_mode = models.BooleanField(
        default=False,
        help_text="Flag indicating scheduled system maintenance"
    )
    allow_public_tracking = models.BooleanField(
        default=True,
        help_text="Allow customers to track enquiry status via public portal"
    )

    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='system_settings_updates'
    )

    class Meta:
        verbose_name = 'System Setting'
        verbose_name_plural = 'System Settings'

    def __str__(self):
        return f"{self.organization_name} Settings (Provider: {self.get_email_provider_display()})"

    @classmethod
    def get_settings(cls):
        """Returns the singleton instance of SystemSetting, creating it if needed."""
        setting, _ = cls.objects.get_or_create(
            id=1,
            defaults={
                'organization_name': 'Flyway India Pvt Ltd',
                'support_email': 'info@flyway.in',
                'contact_phone': '+91 80 4000 5000',
                'email_provider': 'console',
                'default_from_email': 'Flyway India <no-reply@flyway.in>',
                'contact_notification_email': 'info@flyway.in',
                'careers_notification_email': 'careers@flyway.in',
                'partners_notification_email': 'partners@flyway.in',
                'email_notifications_enabled': True,
                'urgent_alerts_enabled': True,
                'customer_confirmation_emails': True,
                'auto_assignment_enabled': True,
                'default_capacity_ceiling': 10,
                'urgent_priority_weight': 2,
                'max_overload_threshold': 80,
                'maintenance_mode': False,
                'allow_public_tracking': True,
            }
        )

class DocumentType(models.TextChoices):
    PASSPORT = 'passport', 'Passport'
    VISA = 'visa', 'Visa / Entry Permit'
    FLIGHT_TICKET = 'flight_ticket', 'Flight Ticket / Boarding Pass'
    HOTEL_VOUCHER = 'hotel_voucher', 'Hotel / Resort Voucher'
    NATIONAL_ID = 'national_id', 'National ID / Aadhaar / DL'
    INVOICE = 'invoice', 'Tax Invoice / Receipt'
    OTHER = 'other', 'Other Document'


class CustomerDocument(models.Model):
    """Secure customer passport, visa, flight voucher, and document repository."""
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents'
    )
    enquiry = models.ForeignKey(
        CustomerEnquiry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )
    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices,
        default=DocumentType.PASSPORT,
        db_index=True
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='customer_documents/%Y/%m/')
    file_size = models.PositiveIntegerField(default=0, help_text="File size in bytes")
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_documents'
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Customer Document'
        verbose_name_plural = 'Customer Documents'

    def __str__(self):
        owner = self.customer.full_name if self.customer else (self.enquiry.full_name if self.enquiry else "General")
        return f"[{self.get_document_type_display()}] {self.title} ({owner})"

    def save(self, *args, **kwargs):
        if self.file and hasattr(self.file, 'size') and self.file.size:
            self.file_size = self.file.size
        super().save(*args, **kwargs)

    @property
    def file_size_display(self):
        if not self.file_size:
            return "0 KB"
        kb = self.file_size / 1024
        if kb < 1024:
            return f"{kb:.1f} KB"
        mb = kb / 1024
        return f"{mb:.2f} MB"

    def get_badge_class(self):
        classes = {
            DocumentType.PASSPORT: 'bg-indigo-950/60 text-indigo-400 border border-indigo-800',
            DocumentType.VISA: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800',
            DocumentType.FLIGHT_TICKET: 'bg-blue-950/60 text-blue-400 border border-blue-800',
            DocumentType.HOTEL_VOUCHER: 'bg-amber-950/60 text-amber-400 border border-amber-800',
            DocumentType.NATIONAL_ID: 'bg-purple-950/60 text-purple-400 border border-purple-800',
            DocumentType.INVOICE: 'bg-cyan-950/60 text-cyan-400 border border-cyan-800',
            DocumentType.OTHER: 'bg-slate-800 text-slate-400 border border-slate-700',
        }
        return classes.get(self.document_type, 'bg-slate-800 text-slate-300')

    def get_icon_class(self):
        icons = {
            DocumentType.PASSPORT: 'fa-passport text-indigo-400',
            DocumentType.VISA: 'fa-stamp text-emerald-400',
            DocumentType.FLIGHT_TICKET: 'fa-ticket-alt text-blue-400',
            DocumentType.HOTEL_VOUCHER: 'fa-hotel text-amber-400',
            DocumentType.NATIONAL_ID: 'fa-id-card text-purple-400',
            DocumentType.INVOICE: 'fa-file-invoice-dollar text-cyan-400',
            DocumentType.OTHER: 'fa-file-lines text-slate-400',
        }
        return icons.get(self.document_type, 'fa-file text-slate-400')






