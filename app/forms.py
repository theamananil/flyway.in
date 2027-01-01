import re
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from .models import ContactEnquiry, NewsletterSubscriber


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


class ContactEnquiryForm(forms.ModelForm):
    # Honeypot field for anti-spam protection
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    fullName = forms.CharField(max_length=150, required=True)
    phone = forms.CharField(max_length=30, required=True, validators=[validate_phone])
    email = forms.EmailField(required=True, validators=[EmailValidator('Please enter a valid email address.')])
    subject = forms.CharField(max_length=150, required=False)
    department = forms.CharField(max_length=100, required=False)
    message = forms.CharField(widget=forms.Textarea, required=True)

    class Meta:
        model = ContactEnquiry
        fields = ['fullName', 'email', 'phone', 'subject', 'department', 'message']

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

    def clean_message(self):
        msg = self.cleaned_data.get('message', '').strip()
        if len(msg) < 5:
            raise ValidationError('Message must be at least 5 characters long.')
        return msg

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.full_name = self.cleaned_data['fullName']
        instance.email = self.cleaned_data['email'].strip().lower()
        instance.phone = self.cleaned_data['phone'].strip()
        instance.subject = self.cleaned_data.get('subject', 'General Inquiry').strip() or 'General Inquiry'
        instance.department = self.cleaned_data.get('department', '').strip()
        instance.message = self.cleaned_data['message'].strip()
        if commit:
            instance.save()
        return instance


class NewsletterSubscriberForm(forms.Form):
    # Honeypot field
    website_hp = forms.CharField(required=False, widget=forms.HiddenInput)

    fullName = forms.CharField(max_length=150, required=True)
    country = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True, validators=[EmailValidator('Please enter a valid email address.')])
    phone = forms.CharField(max_length=30, required=True, validators=[validate_phone])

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

    def clean_country(self):
        country = self.cleaned_data.get('country', '').strip()
        if not country:
            raise ValidationError('Country is required.')
        return country

    def save(self):
        email = self.cleaned_data['email'].strip().lower()
        defaults = {
            'full_name': self.cleaned_data['fullName'].strip(),
            'country': self.cleaned_data['country'].strip(),
            'phone': self.cleaned_data['phone'].strip(),
            'is_active': True,
        }
        subscriber, created = NewsletterSubscriber.objects.update_or_create(
            email=email,
            defaults=defaults
        )
        return subscriber, created

