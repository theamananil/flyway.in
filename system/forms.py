import random
import secrets
import string
from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from .models import (
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    Role,
    EmploymentStatus,
    AvailabilityStatus,
    SystemSetting
)


class EmployeeCreateForm(forms.Form):
    first_name = forms.CharField(max_length=100, required=True, label='First Name')
    last_name = forms.CharField(max_length=100, required=False, label='Last Name')
    email = forms.EmailField(required=True, label='Corporate Email')
    username = forms.CharField(max_length=100, required=False, label='Username')
    password = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.PasswordInput,
        label='Password (leave blank to auto-generate a secure temporary password)'
    )
    employee_id = forms.CharField(max_length=50, required=False, label='Employee ID')
    role = forms.ChoiceField(choices=Role.choices, initial=Role.EMPLOYEE, label='System Role')
    job_title = forms.CharField(max_length=150, required=False, label='Job Title')
    job_function = forms.CharField(max_length=150, required=False, label='Job Function')
    skills = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        label='Skills & Capabilities (comma-separated)'
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True),
        required=False,
        label='Department'
    )
    sub_department = forms.ModelChoiceField(
        queryset=SubDepartment.objects.filter(is_active=True),
        required=False,
        label='Sub-Department'
    )
    team = forms.ModelChoiceField(
        queryset=Team.objects.filter(is_active=True),
        required=False,
        label='Team'
    )
    supervisor = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True).order_by('first_name', 'username'),
        required=False,
        label='Direct Supervisor'
    )
    phone = forms.CharField(max_length=30, required=False, label='Phone')
    employment_status = forms.ChoiceField(
        choices=EmploymentStatus.choices,
        initial=EmploymentStatus.FULL_TIME,
        label='Employment Status'
    )
    availability_status = forms.ChoiceField(
        choices=AvailabilityStatus.choices,
        initial=AvailabilityStatus.AVAILABLE,
        label='Availability Status'
    )
    capacity = forms.IntegerField(initial=10, min_value=1, max_value=100, label='Workload Capacity')
    joining_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}), label='Joining Date')
    bio = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False, label='Bio / Summary')

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if not username:
            # Generate from email prefix
            base = self.cleaned_data.get('email', '').split('@')[0].lower()
            username = base
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base}{counter}"
                counter += 1
        elif User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_role(self):
        """Role escalation protection: only Super Admins can assign Super Admin role.
        Admins cannot promote others to Super Admin. Department Managers and below
        cannot assign any privileged role."""
        role = self.cleaned_data.get('role')
        # This form is used in the view which already checks caller permissions,
        # but we enforce the invariant here as a defence-in-depth layer.
        # The view passes creator_role via a constructor kwarg if needed;
        # without it we conservatively prevent Super Admin creation.
        creator_role = getattr(self, '_creator_role', None)
        if role == Role.SUPER_ADMIN and creator_role != Role.SUPER_ADMIN:
            raise forms.ValidationError(
                'Only a Super Admin can assign the Super Admin role.'
            )
        if role in [Role.SUPER_ADMIN, Role.ADMIN] and creator_role not in [Role.SUPER_ADMIN, Role.ADMIN]:
            raise forms.ValidationError(
                'You do not have permission to assign this role.'
            )
        return role

    def __init__(self, *args, creator_role=None, **kwargs):
        self._creator_role = creator_role
        super().__init__(*args, **kwargs)

    def save(self):
        cd = self.cleaned_data
        email = cd['email']
        username = cd['username']

        raw_password = cd.get('password', '').strip()
        if not raw_password:
            # Generate a cryptographically secure temporary password.
            # The administrator must communicate this to the employee via a
            # secure channel (e.g. face-to-face, encrypted message).
            # Never log this value.
            alphabet = string.ascii_letters + string.digits + '!@#$%^&*'
            raw_password = ''.join(secrets.choice(alphabet) for _ in range(16))
            self._generated_password = raw_password  # caller may read once if needed
        else:
            self._generated_password = None

        user = User.objects.create_user(
            username=username,
            email=email,
            password=raw_password,
            first_name=cd.get('first_name', ''),
            last_name=cd.get('last_name', ''),
            is_active=True
        )

        emp_id = cd.get('employee_id')
        if not emp_id:
            emp_id = f"FLY-EMP-{timezone.now().strftime('%y%m')}-{random.randint(1000, 9999)}"

        profile = EmployeeProfile.objects.create(
            user=user,
            role=cd.get('role', Role.EMPLOYEE),
            employee_id=emp_id,
            department=cd.get('department'),
            sub_department=cd.get('sub_department'),
            team=cd.get('team'),
            supervisor=cd.get('supervisor'),
            phone=cd.get('phone', ''),
            job_title=cd.get('job_title', ''),
            job_function=cd.get('job_function', ''),
            skills=cd.get('skills', ''),
            bio=cd.get('bio', ''),
            employment_status=cd.get('employment_status', EmploymentStatus.FULL_TIME),
            availability_status=cd.get('availability_status', AvailabilityStatus.AVAILABLE),
            capacity=cd.get('capacity', 10),
            joining_date=cd.get('joining_date') or timezone.now().date(),
            is_active=True,
            is_available=(cd.get('availability_status') == AvailabilityStatus.AVAILABLE)
        )
        return profile


class EmployeeUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=100, required=True, label='First Name')
    last_name = forms.CharField(max_length=100, required=False, label='Last Name')
    email = forms.EmailField(required=True, label='Corporate Email')

    class Meta:
        model = EmployeeProfile
        fields = [
            'role',
            'employee_id',
            'job_title',
            'job_function',
            'skills',
            'department',
            'sub_department',
            'team',
            'supervisor',
            'phone',
            'employment_status',
            'availability_status',
            'capacity',
            'joining_date',
            'bio',
            'is_active',
        ]
        widgets = {
            'joining_date': forms.DateInput(attrs={'type': 'date'}),
            'skills': forms.Textarea(attrs={'rows': 2}),
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, editor_profile=None, **kwargs):
        self.editor_profile = editor_profile
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

        # If editor is not a superadmin/admin, restrict privileged administrative fields
        if self.editor_profile and not (self.editor_profile.is_super_admin or self.editor_profile.is_admin):
            privileged_fields = ['role', 'employee_id', 'department', 'sub_department', 'team', 'capacity', 'is_active', 'joining_date']
            for f in privileged_fields:
                if f in self.fields:
                    self.fields[f].disabled = True

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        user_id = self.instance.user.id if self.instance and self.instance.user else None
        if User.objects.filter(email__iexact=email).exclude(pk=user_id).exists():
            raise forms.ValidationError('Another user with this email address already exists.')
        return email

    def clean_role(self):
        role = self.cleaned_data.get('role')
        if self.editor_profile and not (self.editor_profile.is_super_admin or self.editor_profile.is_admin):
            # Non-admin editors cannot change role at all
            return self.instance.role
        if self.editor_profile and not self.editor_profile.is_super_admin:
            # Admin editors cannot promote to Super Admin
            if role == Role.SUPER_ADMIN:
                raise forms.ValidationError(
                    'Only a Super Admin can assign the Super Admin role.'
                )
        return role

    def clean_department(self):
        dept = self.cleaned_data.get('department')
        if self.editor_profile and not (self.editor_profile.is_super_admin or self.editor_profile.is_admin):
            return self.instance.department
        return dept

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        user.email = self.cleaned_data.get('email', '')
        if self.editor_profile and (self.editor_profile.is_super_admin or self.editor_profile.is_admin):
            user.is_active = self.cleaned_data.get('is_active', True)
        user.save()

        profile.is_available = (profile.availability_status == AvailabilityStatus.AVAILABLE and profile.is_active)
        if commit:
            profile.save()
        return profile


class SystemSettingsForm(forms.ModelForm):
    """Form for updating platform settings by authorized administrators."""
    class Meta:
        model = SystemSetting
        fields = [
            'organization_name',
            'support_email',
            'contact_phone',
            'email_provider',
            'default_from_email',
            'contact_notification_email',
            'careers_notification_email',
            'partners_notification_email',
            'email_notifications_enabled',
            'urgent_alerts_enabled',
            'customer_confirmation_emails',
            'auto_assignment_enabled',
            'default_capacity_ceiling',
            'urgent_priority_weight',
            'max_overload_threshold',
            'maintenance_mode',
            'allow_public_tracking',
        ]
        widgets = {
            'organization_name': forms.TextInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'support_email': forms.EmailInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'contact_phone': forms.TextInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'email_provider': forms.Select(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'default_from_email': forms.TextInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'contact_notification_email': forms.EmailInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'careers_notification_email': forms.EmailInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'partners_notification_email': forms.EmailInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none'}),
            'default_capacity_ceiling': forms.NumberInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none', 'min': 1, 'max': 100}),
            'urgent_priority_weight': forms.NumberInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none', 'min': 1, 'max': 10}),
            'max_overload_threshold': forms.NumberInput(attrs={'class': 'w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-sm focus:border-amber-400 focus:outline-none', 'min': 10, 'max': 200}),
            'email_notifications_enabled': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
            'urgent_alerts_enabled': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
            'customer_confirmation_emails': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
            'auto_assignment_enabled': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
            'maintenance_mode': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
            'allow_public_tracking': forms.CheckboxInput(attrs={'class': 'w-4 h-4 rounded text-amber-500 bg-slate-950 border-slate-700 focus:ring-amber-400 focus:ring-offset-slate-900'}),
        }

    def clean_email_provider(self):
        provider = self.cleaned_data.get('email_provider', '').strip().lower()
        valid_providers = [c[0] for c in SystemSetting.EMAIL_PROVIDER_CHOICES]
        if provider not in valid_providers:
            raise forms.ValidationError(f"Invalid email provider '{provider}'. Must be one of: {', '.join(valid_providers)}.")
        return provider

    def clean_default_from_email(self):
        email_val = self.cleaned_data.get('default_from_email', '').strip()
        if not email_val:
            raise forms.ValidationError("Default sender email address is required.")
        return email_val

    def clean_default_capacity_ceiling(self):
        cap = self.cleaned_data.get('default_capacity_ceiling')
        if cap is not None and (cap < 1 or cap > 100):
            raise forms.ValidationError("Default capacity ceiling must be between 1 and 100.")
        return cap

    def clean_urgent_priority_weight(self):
        weight = self.cleaned_data.get('urgent_priority_weight')
        if weight is not None and (weight < 1 or weight > 10):
            raise forms.ValidationError("Urgent priority weight multiplier must be between 1 and 10.")
        return weight

    def clean_max_overload_threshold(self):
        threshold = self.cleaned_data.get('max_overload_threshold')
        if threshold is not None and (threshold < 10 or threshold > 200):
            raise forms.ValidationError("Overload alert threshold must be between 10% and 200%.")
        return threshold

