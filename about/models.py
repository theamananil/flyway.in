from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class TeamMember(models.Model):
    DEPARTMENT_CHOICES = [
        ('Operations', 'Operations'),
        ('Client Relations', 'Client Relations'),
        ('Cargo & Logistics', 'Cargo & Logistics'),
        ('Technology', 'Technology'),
        ('Marketing', 'Marketing'),
    ]
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=150)
    department = models.CharField(max_length=100, choices=DEPARTMENT_CHOICES, default='Operations')
    bio = models.TextField(blank=True)
    image = models.FileField(upload_to='team_members/', blank=True)
    linkedin_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    email = models.EmailField(blank=True, help_text='Company email address')
    is_leadership = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name = 'Team Member'
        verbose_name_plural = 'Team Members'

    def __str__(self):
        return self.name

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''


class EmploymentType(models.TextChoices):
    FULL_TIME = 'full_time', 'Full Time'
    PART_TIME = 'part_time', 'Part Time'
    CONTRACT = 'contract', 'Contract'
    INTERNSHIP = 'internship', 'Internship'
    REMOTE = 'remote', 'Remote'


class Career(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, blank=True, default='')
    department = models.CharField(max_length=100)
    sub_department = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, default='Bengaluru, India (Hybrid)')
    experience = models.CharField(max_length=100, blank=True, default='2-4 years')
    employment_type = models.CharField(
        max_length=30,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME
    )
    description = models.TextField()
    requirements = models.TextField(
        blank=True,
        help_text='Key candidate requirements and qualifications (newline separated).'
    )
    skills = models.CharField(max_length=300, blank=True, help_text='Comma-separated skills')
    salary_range = models.CharField(max_length=100, blank=True, default='Competitive / Best in Industry')
    application_deadline = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('sort_order', 'title')
        verbose_name = 'Career Position'
        verbose_name_plural = 'Career Positions'

    def __str__(self):
        return f"{self.title} ({self.department})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            candidate = base_slug
            counter = 1
            while Career.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    @property
    def skill_list(self):
        return [skill.strip() for skill in self.skills.split(',') if skill.strip()]

    @property
    def requirement_list(self):
        if self.requirements:
            return [r.strip() for r in self.requirements.splitlines() if r.strip()]
        return [
            f"Proven experience in {self.department} or aviation operations.",
            "Strong problem-solving, communication, and team collaboration skills.",
            "Relevant industry certifications or professional qualifications.",
        ]


class ApplicationStatus(models.TextChoices):
    NEW = 'new', 'New Application'
    REVIEWING = 'reviewing', 'Under Review'
    SHORTLISTED = 'shortlisted', 'Shortlisted'
    INTERVIEW_SCHEDULED = 'interview_scheduled', 'Interview Scheduled'
    OFFERED = 'offered', 'Offered'
    REJECTED = 'rejected', 'Rejected'
    HIRED = 'hired', 'Hired'


class JobApplication(models.Model):
    career = models.ForeignKey(
        Career,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='applications'
    )
    job_title = models.CharField(max_length=180)
    department = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=120, blank=True)
    
    # Candidate details
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    current_role = models.CharField(max_length=150, blank=True)
    website = models.URLField(blank=True)
    experience = models.CharField(max_length=50, blank=True)
    linkedin = models.URLField(blank=True)
    twitter = models.CharField(max_length=200, blank=True)
    message = models.TextField(blank=True)
    resume = models.FileField(upload_to='resumes/', blank=True)
    resume_url = models.URLField(blank=True)

    # Workflow & Internal Review
    status = models.CharField(
        max_length=30,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.NEW
    )
    candidate_rating = models.PositiveSmallIntegerField(default=0, help_text='Rating from 1 to 5')
    internal_notes = models.TextField(blank=True, help_text='Internal HR interview/evaluation notes')
    reviewed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_applications'
    )
    interview_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Job Application'
        verbose_name_plural = 'Job Applications'

    def __str__(self):
        return f'{self.full_name} — {self.job_title} ({self.get_status_display()})'


class PartnerStatus(models.TextChoices):
    NEW = 'new', 'New Proposal'
    UNDER_REVIEW = 'under_review', 'Under Review'
    MEETING_SCHEDULED = 'meeting_scheduled', 'Meeting Scheduled'
    AGREEMENT_SENT = 'agreement_sent', 'Agreement Sent'
    ACTIVE_PARTNER = 'active_partner', 'Active Partner'
    DECLINED = 'declined', 'Declined'


class PartnerEnquiry(models.Model):
    # Company & Contact Information
    company_name = models.CharField(max_length=180)
    company_website = models.URLField(blank=True)
    industry = models.CharField(max_length=100, blank=True, default='Aviation / Travel')
    country_city = models.CharField(max_length=120, blank=True)
    contact_name = models.CharField(max_length=150)
    designation = models.CharField(max_length=120, blank=True)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    partnership_type = models.CharField(max_length=120, blank=True)
    message = models.TextField()

    # Workflow & Internal Handling
    status = models.CharField(
        max_length=30,
        choices=PartnerStatus.choices,
        default=PartnerStatus.NEW
    )
    priority = models.CharField(max_length=20, default='high')
    internal_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Partner Enquiry'
        verbose_name_plural = 'Partner Enquiries'

    def __str__(self):
        return f"{self.company_name} ({self.contact_name}) — {self.get_status_display()}"
