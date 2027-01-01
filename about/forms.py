import os
import re
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from .models import Career, JobApplication, PartnerEnquiry

PHONE_REGEX = re.compile(r'^\+?[0-9\s\-()]{7,25}$')
ALLOWED_RESUME_EXTENSIONS = {'.pdf', '.doc', '.docx'}
MAX_RESUME_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_phone(value):
    if not value:
        return value
    cleaned = value.strip()
    if not PHONE_REGEX.match(cleaned):
        raise ValidationError('Please enter a valid phone number.')
    digits = re.sub(r'\D', '', cleaned)
    if len(digits) < 7 or len(digits) > 15:
        raise ValidationError('Phone number must contain between 7 and 15 digits.')
    return cleaned


def validate_resume_file(file_obj):
    if not file_obj:
        return file_obj

    # Check file size
    if file_obj.size > MAX_RESUME_SIZE:
        raise ValidationError(f'Resume file size must not exceed 5MB. Current size is {file_obj.size / (1024 * 1024):.1f}MB.')

    # Check extension
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError('Invalid file type. Allowed formats are: .pdf, .doc, .docx')

    # Basic MIME verification if available
    content_type = getattr(file_obj, 'content_type', '')
    if content_type:
        allowed_mimes = [
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/octet-stream',
        ]
        if content_type.lower() not in allowed_mimes and not content_type.startswith('application/'):
            raise ValidationError('Invalid file content type.')

    return file_obj


class JobApplicationForm(forms.ModelForm):
    # Honeypot field
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    career_id = forms.IntegerField(required=False)
    jobTitle = forms.CharField(max_length=180, required=False)
    fullName = forms.CharField(max_length=150, required=True)
    emailAddr = forms.EmailField(required=True, validators=[EmailValidator('Please enter a valid email address.')])
    phoneNum = forms.CharField(max_length=30, required=True, validators=[validate_phone])
    currentRole = forms.CharField(max_length=150, required=False)
    experience = forms.CharField(max_length=50, required=False)
    website = forms.URLField(required=False)
    linkedin = forms.URLField(required=False)
    twitter = forms.CharField(max_length=200, required=False)
    coverNote = forms.CharField(widget=forms.Textarea, required=False)
    resume = forms.FileField(required=False, validators=[validate_resume_file])

    class Meta:
        model = JobApplication
        fields = ['resume']

    def clean_website_hp(self):
        hp = self.cleaned_data.get('website_hp')
        if hp:
            raise ValidationError('Bot submission detected.')
        return hp

    def clean_fullName(self):
        name = self.cleaned_data.get('fullName', '').strip()
        if len(name) < 2:
            raise ValidationError('Full name must be at least 2 characters long.')
        return name

    def save(self, commit=True):
        career_id = self.cleaned_data.get('career_id')
        career = None
        if career_id:
            try:
                career = Career.objects.get(pk=career_id)
            except Career.DoesNotExist:
                career = None

        job_title = self.cleaned_data.get('jobTitle') or (career.title if career else 'General Application')
        department = career.department if career else ''
        location = career.location if career else ''

        instance = JobApplication(
            career=career,
            job_title=job_title,
            department=department,
            location=location,
            full_name=self.cleaned_data['fullName'].strip(),
            email=self.cleaned_data['emailAddr'].strip().lower(),
            phone=self.cleaned_data['phoneNum'].strip(),
            current_role=self.cleaned_data.get('currentRole', '').strip(),
            experience=self.cleaned_data.get('experience', '').strip(),
            website=self.cleaned_data.get('website', '').strip(),
            linkedin=self.cleaned_data.get('linkedin', '').strip(),
            twitter=self.cleaned_data.get('twitter', '').strip(),
            message=self.cleaned_data.get('coverNote', '').strip(),
            resume=self.cleaned_data.get('resume'),
        )
        if commit:
            instance.save()
        return instance


class PartnerEnquiryForm(forms.ModelForm):
    # Honeypot field
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    company_name = forms.CharField(max_length=180, required=True)
    contact_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True, validators=[EmailValidator('Please enter a valid email address.')])
    phone = forms.CharField(max_length=30, required=False, validators=[validate_phone])
    partnership_type = forms.CharField(max_length=120, required=False)
    message = forms.CharField(widget=forms.Textarea, required=True)

    class Meta:
        model = PartnerEnquiry
        fields = ['company_name', 'contact_name', 'email', 'phone', 'partnership_type', 'message']

    def clean_website_hp(self):
        hp = self.cleaned_data.get('website_hp')
        if hp:
            raise ValidationError('Bot submission detected.')
        return hp

    def clean_company_name(self):
        name = self.cleaned_data.get('company_name', '').strip()
        if len(name) < 2:
            raise ValidationError('Company name must be at least 2 characters long.')
        return name

    def clean_contact_name(self):
        name = self.cleaned_data.get('contact_name', '').strip()
        if len(name) < 2:
            raise ValidationError('Contact name must be at least 2 characters long.')
        return name

    def clean_message(self):
        msg = self.cleaned_data.get('message', '').strip()
        if len(msg) < 5:
            raise ValidationError('Message must be at least 5 characters long.')
        return msg

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.company_name = self.cleaned_data['company_name'].strip()
        instance.contact_name = self.cleaned_data['contact_name'].strip()
        instance.email = self.cleaned_data['email'].strip().lower()
        instance.phone = self.cleaned_data.get('phone', '').strip()
        instance.partnership_type = self.cleaned_data.get('partnership_type', '').strip()
        instance.message = self.cleaned_data['message'].strip()
        if commit:
            instance.save()
        return instance
