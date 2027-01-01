import re
from datetime import datetime
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.utils import timezone
from .models import ServiceEnquiry

PHONE_REGEX = re.compile(r'^\+?[0-9\s\-()]{7,25}$')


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


class ServiceEnquiryForm(forms.ModelForm):
    # Honeypot field
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    fullName = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True, validators=[EmailValidator('Please enter a valid email address.')])
    phone = forms.CharField(max_length=30, required=True, validators=[validate_phone])
    subject = forms.CharField(max_length=150, required=False)
    destination = forms.CharField(max_length=150, required=False)
    startDate = forms.CharField(max_length=50, required=False)
    numTravelers = forms.CharField(max_length=10, required=False)
    roomType = forms.CharField(max_length=20, required=False)
    message = forms.CharField(widget=forms.Textarea, required=False)

    class Meta:
        model = ServiceEnquiry
        fields = ['fullName', 'email', 'phone', 'destination', 'message']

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

    def clean_startDate(self):
        start_date_str = self.cleaned_data.get('startDate', '').strip()
        if not start_date_str:
            return None
        try:
            parsed_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            try:
                parsed_date = datetime.strptime(start_date_str, '%d/%m/%Y').date()
            except ValueError:
                raise ValidationError('Please enter a valid travel date in YYYY-MM-DD format.')
        
        today = timezone.localdate()
        if parsed_date < today:
            raise ValidationError('Travel date cannot be in the past.')
        return parsed_date

    def save(self, commit=True):
        service_name = self.cleaned_data.get('subject', 'Service Booking').strip() or 'Service Booking'
        parsed_travel_date = self.cleaned_data.get('startDate')

        instance = ServiceEnquiry(
            full_name=self.cleaned_data['fullName'].strip(),
            email=self.cleaned_data['email'].strip().lower(),
            phone=self.cleaned_data['phone'].strip(),
            service=service_name,
            destination=self.cleaned_data.get('destination', '').strip(),
            travel_date=parsed_travel_date if isinstance(parsed_travel_date, type(timezone.localdate())) else None,
            num_travelers=self.cleaned_data.get('numTravelers', '').strip(),
            room_type=self.cleaned_data.get('roomType', '').strip(),
            message=self.cleaned_data.get('message', '').strip(),
        )
        if commit:
            instance.save()
        return instance
