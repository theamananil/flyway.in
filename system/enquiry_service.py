import re
from datetime import datetime
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.utils import timezone
from flyway.emails import send_enquiry_notifications, send_customer_enquiry_receipt_email
from .models import Customer, CustomerEnquiry, EnquiryType, EnquiryPriority, EnquiryStatus, Department, VIPTier

PHONE_REGEX = re.compile(r'^\+?[0-9\s\-()]{7,25}$')


def validate_phone_number(value):
    if not value:
        return value
    cleaned = value.strip()
    if not PHONE_REGEX.match(cleaned):
        raise ValidationError('Please enter a valid contact phone number.')
    digits = re.sub(r'\D', '', cleaned)
    if len(digits) < 7 or len(digits) > 15:
        raise ValidationError('Phone number must contain between 7 and 15 digits.')
    return cleaned


def create_customer_enquiry(
    full_name,
    email,
    phone,
    message,
    enquiry_type=EnquiryType.GENERAL_CONTACT,
    related_service='',
    subject='',
    company_name='',
    city_country='',
    travel_date=None,
    num_travelers='',
    room_or_cabin_type='',
    destination='',
    priority=EnquiryPriority.MEDIUM,
    ip_address=None,
    source_url='',
    website_hp=None
):
    """
    Central creation helper for unified customer enquiries.
    Validates anti-spam honeypot, phone, email, and travel dates.
    Auto-resolves or creates the Customer profile ledger and triggers assignment engine.
    """
    # 1. Anti-spam honeypot check
    if website_hp:
        raise ValidationError('Spam submission detected.')

    # 2. Field sanitization & validation
    full_name = (full_name or '').strip()
    if len(full_name) < 2:
        raise ValidationError('Full name must be at least 2 characters.')

    email = (email or '').strip().lower()
    EmailValidator('Please enter a valid email address.')(email)

    phone = validate_phone_number(phone)
    message = (message or '').strip()
    if not message:
        message = f"Inquiry for {related_service or subject or enquiry_type}"

    # 3. Date validation if supplied
    parsed_date = None
    if travel_date:
        if isinstance(travel_date, str):
            travel_date_str = travel_date.strip()
            if travel_date_str:
                try:
                    parsed_date = datetime.strptime(travel_date_str, '%Y-%m-%d').date()
                except ValueError:
                    try:
                        parsed_date = datetime.strptime(travel_date_str, '%d/%m/%Y').date()
                    except ValueError:
                        parsed_date = None
        elif isinstance(travel_date, type(timezone.localdate())):
            parsed_date = travel_date

        if parsed_date and parsed_date < timezone.localdate():
            raise ValidationError('Travel date cannot be in the past.')

    # 4. Auto-resolve or create Customer profile
    customer = Customer.objects.filter(email__iexact=email).first()
    if not customer:
        customer = Customer.objects.create(
            full_name=full_name,
            email=email,
            phone=phone,
            company_name=(company_name or '').strip(),
            city_country=(city_country or '').strip(),
            vip_tier=VIPTier.STANDARD,
        )
    else:
        # Update details if previously missing
        updated = False
        if not customer.phone and phone:
            customer.phone = phone
            updated = True
        if not customer.company_name and company_name:
            customer.company_name = company_name.strip()
            updated = True
        if not customer.city_country and city_country:
            customer.city_country = city_country.strip()
            updated = True
        if updated:
            customer.save(update_fields=['phone', 'company_name', 'city_country', 'updated_at'])

    # Auto-elevate enquiry priority for VIP tier customers if priority wasn't explicitly set to Urgent
    effective_priority = priority
    if customer.vip_tier == VIPTier.PLATINUM_VIP and priority in [EnquiryPriority.LOW, EnquiryPriority.MEDIUM]:
        effective_priority = EnquiryPriority.URGENT
    elif customer.vip_tier == VIPTier.GOLD and priority in [EnquiryPriority.LOW, EnquiryPriority.MEDIUM]:
        effective_priority = EnquiryPriority.HIGH
    elif customer.vip_tier == VIPTier.SILVER and priority == EnquiryPriority.LOW:
        effective_priority = EnquiryPriority.MEDIUM

    # 5. Create CustomerEnquiry linked to customer
    enquiry = CustomerEnquiry.objects.create(
        customer=customer,
        full_name=full_name,
        email=email,
        phone=phone,
        company_name=(company_name or '').strip(),
        city_country=(city_country or '').strip(),
        enquiry_type=enquiry_type,
        related_service=(related_service or '').strip(),
        subject=(subject or '').strip(),
        travel_date=parsed_date,
        num_travelers=(num_travelers or '').strip(),
        room_or_cabin_type=(room_or_cabin_type or '').strip(),
        destination=(destination or '').strip(),
        message=message,
        priority=effective_priority,
        status=EnquiryStatus.NEW,
        ip_address=ip_address,
        source_url=source_url or '',
    )

    # 6. Execute 12-Step Intelligent Automated Assignment Engine
    from .assignment_engine import assign_enquiry_automatically
    try:
        assign_enquiry_automatically(enquiry)
        enquiry.refresh_from_db()  # reflect the status/employee set inside atomic transaction
    except Exception:
        pass

    # 7. Send internal alert and customer confirmation email with tracking link
    try:
        send_enquiry_notifications(enquiry)
    except Exception:
        pass

    try:
        send_customer_enquiry_receipt_email(enquiry)
    except Exception:
        pass

    return enquiry

