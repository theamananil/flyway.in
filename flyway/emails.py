import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_system_settings():
    """Helper to safely retrieve the singleton SystemSetting instance."""
    try:
        from system.models import SystemSetting
        return SystemSetting.get_settings()
    except Exception:
        return None


def send_mail(subject, message, from_email, recipient_list, fail_silently=True, **kwargs):
    """
    Routes email sending through the unified EmailService abstraction.
    Falls back gracefully to django.core.mail if needed.
    """
    try:
        from system.email_service import EmailService
        return EmailService.send_email(
            subject=subject,
            recipient_list=recipient_list,
            plain_message=message,
            from_email=from_email,
            fail_silently=fail_silently,
            **kwargs
        )
    except Exception as e:
        logger.warning(f"EmailService dispatch fallback: {e}")
        from django.core.mail import send_mail as django_send_mail
        return django_send_mail(
            subject,
            message,
            from_email,
            recipient_list,
            fail_silently=fail_silently
        )


def send_contact_enquiry_notifications(enquiry):
    """
    Sends internal notification to the Flyway team and an
    acknowledgement email to the submitter for a contact enquiry.
    """
    sys_settings = _get_system_settings()
    admin_recipient = getattr(sys_settings, 'contact_notification_email', None) or getattr(settings, 'CONTACT_NOTIFICATION_EMAIL', 'info@flyway.in')
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    # 1. Internal Team Notification
    admin_subject = f"[Contact Enquiry] {enquiry.subject} - {enquiry.full_name}"
    admin_body = (
        f"New Contact Enquiry Received:\n\n"
        f"Name: {enquiry.full_name}\n"
        f"Email: {enquiry.email}\n"
        f"Phone: {enquiry.phone}\n"
        f"Subject / Service: {enquiry.subject}\n"
        f"Department: {enquiry.department or 'N/A'}\n"
        f"Message:\n{enquiry.message}\n\n"
        f"Submitted on: {enquiry.created_at.strftime('%Y-%m-%d %H:%M:%S UTC') if enquiry.created_at else 'Just now'}\n"
    )

    try:
        send_mail(
            admin_subject,
            admin_body,
            from_email,
            [admin_recipient],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send contact admin email: {e}")

    # 2. User Acknowledgement (Customer-facing — checks customer_confirmation_emails toggle)
    if sys_settings and not sys_settings.customer_confirmation_emails:
        logger.info("Customer confirmation emails are disabled in System Settings. Skipping contact ack.")
        return

    user_subject = f"Thank you for contacting Flyway India - {enquiry.subject}"
    user_body = (
        f"Dear {enquiry.full_name},\n\n"
        f"Thank you for reaching out to Flyway India Pvt Ltd.\n\n"
        f"We have received your enquiry regarding '{enquiry.subject}'. "
        f"Our dedicated aviation and travel specialists will review your requirements "
        f"and get back to you within 24 hours.\n\n"
        f"Enquiry Summary:\n"
        f"- Reference Subject: {enquiry.subject}\n"
        f"- Phone: {enquiry.phone}\n\n"
        f"Warm regards,\n"
        f"Customer Relations Team\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send contact user acknowledgement email: {e}")


def send_service_enquiry_notifications(enquiry):
    """
    Sends notification to admin and customer for service-specific booking enquiries.
    """
    sys_settings = _get_system_settings()
    admin_recipient = getattr(sys_settings, 'contact_notification_email', None) or getattr(settings, 'CONTACT_NOTIFICATION_EMAIL', 'info@flyway.in')
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    admin_subject = f"[Service Booking] {enquiry.service} - {enquiry.full_name}"
    admin_body = (
        f"New Service Booking Request:\n\n"
        f"Customer Name: {enquiry.full_name}\n"
        f"Email: {enquiry.email}\n"
        f"Phone: {enquiry.phone}\n"
        f"Service: {enquiry.service}\n"
        f"Destination: {enquiry.destination or 'N/A'}\n"
        f"Travel Date: {enquiry.travel_date or 'N/A'}\n"
        f"Travelers: {enquiry.num_travelers or 'N/A'}\n"
        f"Room/Cabin Type: {enquiry.room_type or 'N/A'}\n"
        f"Special Requests:\n{enquiry.message or 'None'}\n\n"
        f"Submitted on: {enquiry.created_at.strftime('%Y-%m-%d %H:%M:%S UTC') if enquiry.created_at else 'Just now'}\n"
    )

    try:
        send_mail(
            admin_subject,
            admin_body,
            from_email,
            [admin_recipient],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send service enquiry admin email: {e}")

    # Customer Confirmation
    if sys_settings and not sys_settings.customer_confirmation_emails:
        logger.info("Customer confirmation emails are disabled in System Settings. Skipping booking receipt.")
        return

    user_subject = f"Booking Request Received: {enquiry.service} | Flyway India"
    user_body = (
        f"Dear {enquiry.full_name},\n\n"
        f"Thank you for choosing Flyway India for your travel requirements.\n\n"
        f"We have received your booking inquiry for '{enquiry.service}'. "
        f"Our travel concierge is actively reviewing flight availability, preferred stays, and curated itineraries.\n\n"
        f"Request Summary:\n"
        f"- Service: {enquiry.service}\n"
        f"- Destination: {enquiry.destination or 'As requested'}\n"
        f"- Preferred Date: {enquiry.travel_date or 'Flexible'}\n\n"
        f"A senior travel consultant will contact you via phone or email shortly.\n\n"
        f"Warm regards,\n"
        f"Flyway Travel Concierge\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send service enquiry user email: {e}")


def send_enquiry_notifications(enquiry):
    """
    Sends unified customer enquiry notifications with unique tracking number #FLY-YYYYMM-XXXX.
    Customer email contains secure tracking portal URL only, never internal dashboard routes.
    """
    sys_settings = _get_system_settings()
    admin_recipient = getattr(sys_settings, 'contact_notification_email', None) or getattr(settings, 'CONTACT_NOTIFICATION_EMAIL', 'info@flyway.in')
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    admin_subject = f"[{enquiry.enquiry_number}] {enquiry.get_enquiry_type_display()} - {enquiry.full_name}"
    admin_body = (
        f"New Customer Enquiry Received:\n\n"
        f"Tracking Reference: {enquiry.enquiry_number}\n"
        f"Customer Name: {enquiry.full_name}\n"
        f"Email: {enquiry.email}\n"
        f"Phone: {enquiry.phone}\n"
        f"Company: {enquiry.company_name or 'N/A'}\n"
        f"Enquiry Type: {enquiry.get_enquiry_type_display()}\n"
        f"Related Service / Focus: {enquiry.related_service or enquiry.subject or 'General'}\n"
        f"Priority: {enquiry.get_priority_display()}\n"
        f"Destination: {enquiry.destination or 'N/A'}\n"
        f"Travel Date: {enquiry.travel_date or 'N/A'}\n"
        f"Message Details:\n{enquiry.message}\n\n"
        f"Manage internally: /dashboard/enquiries/{enquiry.id}/\n"
    )

    try:
        send_mail(
            admin_subject,
            admin_body,
            from_email,
            [admin_recipient],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send unified enquiry admin email: {e}")

    # Customer Email
    if sys_settings and not sys_settings.customer_confirmation_emails:
        logger.info("Customer confirmation emails are disabled in System Settings. Skipping enquiry confirmation.")
        return

    token_suffix = f"&token={enquiry.tracking_token}" if getattr(enquiry, 'tracking_token', None) else ""
    portal_tracking_url = f"https://flyway.in/portal/?ref={enquiry.enquiry_number}{token_suffix}"

    user_subject = f"Enquiry Confirmation #{enquiry.enquiry_number} | Flyway India"
    user_body = (
        f"Dear {enquiry.full_name},\n\n"
        f"Thank you for contacting Flyway India.\n\n"
        f"We have received your enquiry regarding '{enquiry.related_service or enquiry.subject or enquiry.get_enquiry_type_display()}'.\n"
        f"Your unique enquiry tracking reference is: {enquiry.enquiry_number}\n\n"
        f"Track your enquiry status in real time anytime at:\n"
        f"{portal_tracking_url}\n\n"
        f"Our dedicated aviation and travel specialists have been assigned your request and will connect with you within 4 business hours.\n\n"
        f"Enquiry Details:\n"
        f"- Reference ID: {enquiry.enquiry_number}\n"
        f"- Category: {enquiry.get_enquiry_type_display()}\n"
        f"- Contact Phone: {enquiry.phone}\n\n"
        f"Warm regards,\n"
        f"Client Experience Team\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send unified enquiry customer email: {e}")


def send_job_application_notifications(application):
    """
    Sends notification for a job application submission.
    """
    sys_settings = _get_system_settings()
    admin_recipient = getattr(sys_settings, 'careers_notification_email', None) or getattr(settings, 'CAREERS_NOTIFICATION_EMAIL', 'careers@flyway.in')
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    admin_subject = f"[Job Application] {application.job_title} - {application.full_name}"
    admin_body = (
        f"New Job Application Received:\n\n"
        f"Candidate: {application.full_name}\n"
        f"Position: {application.job_title}\n"
        f"Department: {application.department or 'N/A'}\n"
        f"Email: {application.email}\n"
        f"Phone: {application.phone}\n"
        f"Current Role: {application.current_role or 'N/A'}\n"
        f"Experience: {application.experience or 'N/A'}\n"
        f"LinkedIn: {application.linkedin or 'N/A'}\n"
        f"Cover Note:\n{application.message or 'None'}\n\n"
        f"Resume Attached in Admin: Yes\n"
    )

    try:
        send_mail(
            admin_subject,
            admin_body,
            from_email,
            [admin_recipient],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send job application admin email: {e}")

    user_subject = f"Application Received: {application.job_title} | Flyway India"
    user_body = (
        f"Dear {application.full_name},\n\n"
        f"Thank you for applying for the position of '{application.job_title}' at Flyway India Pvt Ltd.\n\n"
        f"We have received your application and resume. Our Talent Acquisition team will review your qualifications "
        f"and reach out if your profile aligns with our current openings.\n\n"
        f"Warm regards,\n"
        f"Human Resources & Talent Team\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [application.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send job application user email: {e}")


def send_partner_enquiry_notifications(enquiry):
    """
    Sends notification for a B2B partner proposal.
    """
    sys_settings = _get_system_settings()
    admin_recipient = getattr(sys_settings, 'partners_notification_email', None) or getattr(settings, 'PARTNERS_NOTIFICATION_EMAIL', 'partners@flyway.in')
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    admin_subject = f"[Partner Proposal] {enquiry.company_name} - {enquiry.contact_name}"
    admin_body = (
        f"New Partnership Enquiry Received:\n\n"
        f"Company Name: {enquiry.company_name}\n"
        f"Contact Person: {enquiry.contact_name}\n"
        f"Email: {enquiry.email}\n"
        f"Phone: {enquiry.phone or 'N/A'}\n"
        f"Partnership Type: {enquiry.partnership_type or 'General'}\n"
        f"Proposal Details:\n{enquiry.message}\n"
    )

    try:
        send_mail(
            admin_subject,
            admin_body,
            from_email,
            [admin_recipient],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send partner admin email: {e}")

    user_subject = f"Partnership Enquiry Received: {enquiry.company_name} | Flyway India"
    user_body = (
        f"Dear {enquiry.contact_name},\n\n"
        f"Thank you for reaching out regarding a partnership with Flyway India Pvt Ltd.\n\n"
        f"We are excited about potential collaborations that expand aviation and travel horizons. "
        f"Our Business Development team will review your proposal and contact you shortly.\n\n"
        f"Warm regards,\n"
        f"Global Partnerships Team\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send partner user acknowledgement email: {e}")


def send_newsletter_welcome(subscriber):
    """
    Sends a welcome email to a new newsletter subscriber.
    """
    sys_settings = _get_system_settings()
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

    user_subject = "Welcome to Flyway India Newsletter"
    user_body = (
        f"Dear {subscriber.full_name},\n\n"
        f"Welcome to the Flyway India community!\n\n"
        f"You are now subscribed to our exclusive newsletter. Expect curated flight updates, "
        f"luxury holiday deals, private aviation insights, and travel recommendations directly "
        f"to your inbox.\n\n"
        f"If you ever need assistance with flights, hotels, or corporate travel, feel free to visit us at "
        f"https://flyway.in or contact our 24/7 concierge.\n\n"
        f"Warm regards,\n"
        f"Flyway India Team\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            user_subject,
            user_body,
            from_email,
            [subscriber.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send newsletter welcome email: {e}")


def send_customer_enquiry_receipt_email(enquiry):
    """
    Sends customer a receipt email with unique tracking reference number,
    enquiry details, and self-service tracking portal link.
    Guarantees no internal /dashboard/ links are ever exposed to the customer.
    """
    sys_settings = _get_system_settings()
    if sys_settings and not sys_settings.customer_confirmation_emails:
        logger.info("Customer confirmation emails are disabled in System Settings. Skipping receipt email.")
        return

    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')
    subject = f"Enquiry Received: {enquiry.enquiry_number} | Flyway India"

    token_suffix = f"&token={enquiry.tracking_token}" if getattr(enquiry, 'tracking_token', None) else ""
    portal_url = f"https://flyway.in/portal/?ref={enquiry.enquiry_number}{token_suffix}"

    body = (
        f"Dear {enquiry.full_name},\n\n"
        f"Thank you for choosing Flyway India. We have received your inquiry and our travel & aviation "
        f"specialists are already preparing your personalized options.\n\n"
        f"--------------------------------------------------\n"
        f"ENQUIRY SUMMARY & LIVE TRACKING\n"
        f"--------------------------------------------------\n"
        f"Reference Number : {enquiry.enquiry_number}\n"
        f"Service Category : {enquiry.get_enquiry_type_display()}\n"
        f"Subject / Route  : {enquiry.subject or enquiry.related_service or enquiry.destination or 'Travel Inquiry'}\n"
        f"Travel Date      : {enquiry.travel_date.strftime('%B %d, %Y') if enquiry.travel_date else 'Flexible / On Request'}\n"
        f"Travelers        : {enquiry.num_travelers or 'Not specified'}\n"
        f"Current Status   : {enquiry.get_status_display()}\n\n"
        f"You can track real-time progress, view assigned specialist notes, and add follow-up comments "
        f"anytime at your self-service portal:\n"
        f"{portal_url}\n\n"
        f"--------------------------------------------------\n\n"
        f"If you need immediate assistance, our 24/7 concierge is available at info@flyway.in or +91 80 4000 5000.\n\n"
        f"Warm regards,\n"
        f"Client Experience Team\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            subject,
            body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send customer enquiry receipt email: {e}")


def send_customer_status_update_email(enquiry, previous_status, new_status, note_text=''):
    """
    Sends customer an automated notification email when their enquiry status changes
    or when staff adds an important progress update.
    Guarantees no internal /dashboard/ links are ever exposed to the customer.
    """
    sys_settings = _get_system_settings()
    from_email = getattr(sys_settings, 'default_from_email', None) or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')
    subject = f"Status Update: [{enquiry.enquiry_number}] is now {enquiry.get_status_display()} | Flyway India"

    token_suffix = f"&token={enquiry.tracking_token}" if getattr(enquiry, 'tracking_token', None) else ""
    portal_url = f"https://flyway.in/portal/?ref={enquiry.enquiry_number}{token_suffix}"

    assigned_info = ""
    if enquiry.assigned_employee:
        role_label = getattr(enquiry.assigned_employee, 'job_title', None) or enquiry.assigned_employee.get_role_display()
        assigned_info = f"Assigned Specialist: {enquiry.assigned_employee.user.get_full_name() or enquiry.assigned_employee.user.username} ({role_label})\n"

    notes_section = ""
    if note_text:
        notes_section = f"\nLatest Update Notes:\n\"{note_text}\"\n"

    body = (
        f"Dear {enquiry.full_name},\n\n"
        f"There is an update on your Flyway inquiry reference #{enquiry.enquiry_number}.\n\n"
        f"--------------------------------------------------\n"
        f"STATUS CHANGE DETAILS\n"
        f"--------------------------------------------------\n"
        f"Previous Status : {previous_status}\n"
        f"Current Status  : {new_status}\n"
        f"{assigned_info}"
        f"{notes_section}\n"
        f"You can view the complete activity timeline and submit additional requirements at:\n"
        f"{portal_url}\n\n"
        f"Warm regards,\n"
        f"Client Support Desk\n"
        f"Flyway India Pvt Ltd\n"
        f"https://flyway.in\n"
    )

    try:
        send_mail(
            subject,
            body,
            from_email,
            [enquiry.email],
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Failed to send customer status update email: {e}")

