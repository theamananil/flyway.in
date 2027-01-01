from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from about.models import TeamMember
from services.models import Destination
from flyway.emails import send_contact_enquiry_notifications, send_newsletter_welcome
from .forms import ContactEnquiryForm, NewsletterSubscriberForm


def home(request):
    popular_destinations = Destination.objects.filter(is_active=True, is_popular=True)[:6]
    if not popular_destinations.exists():
        popular_destinations = Destination.objects.filter(is_active=True)[:6]

    leadership_team = TeamMember.objects.filter(is_active=True, is_leadership=True)
    if not leadership_team.exists():
        leadership_team = TeamMember.objects.filter(is_active=True)[:4]

    return render(request, 'index.html', {
        'popular_destinations': popular_destinations,
        'leadership_team': leadership_team,
    })


def contact(request):
    return render(request, 'contact.html')


@require_POST
def submit_enquiry(request):
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    form = ContactEnquiryForm(request.POST)

    if form.is_valid():
        enquiry = form.save()
        send_contact_enquiry_notifications(enquiry)

        # Create unified CustomerEnquiry
        from system.models import CustomerEnquiry, EnquiryType, EnquiryPriority
        sub_type = EnquiryType.GENERAL_CONTACT
        if 'business' in enquiry.subject.lower():
            sub_type = EnquiryType.BUSINESS
        elif 'travel' in enquiry.subject.lower() or 'flight' in enquiry.subject.lower():
            sub_type = EnquiryType.TRAVEL

        CustomerEnquiry.objects.create(
            full_name=enquiry.full_name,
            email=enquiry.email,
            phone=enquiry.phone,
            subject=enquiry.subject,
            related_service=enquiry.department or enquiry.subject,
            enquiry_type=sub_type,
            message=enquiry.message,
            priority=EnquiryPriority.MEDIUM,
            ip_address=request.META.get('REMOTE_ADDR'),
            source_url=request.POST.get('next') or request.path,
        )

        success_msg = 'Thank you. Your message has been sent successfully. Our team will contact you shortly.'
        if is_ajax:
            return JsonResponse({'status': 'success', 'message': success_msg, 'id': enquiry.id})
        
        messages.success(request, success_msg)
        return redirect(request.POST.get('next') or 'contact')

    # Handle form errors
    first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid data submitted.'
    if is_ajax:
        return JsonResponse({'status': 'error', 'message': first_error, 'errors': form.errors}, status=400)

    messages.error(request, f'Submission failed: {first_error}')
    return redirect(request.POST.get('next') or 'contact')


@require_POST
def subscribe_newsletter(request):
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    
    # Normalize POST data in case field names vary (fullName vs full_name)
    post_data = request.POST.copy()
    if 'full_name' in post_data and not post_data.get('fullName'):
        post_data['fullName'] = post_data.get('full_name')

    form = NewsletterSubscriberForm(post_data)

    if form.is_valid():
        subscriber, created = form.save()
        if created:
            send_newsletter_welcome(subscriber)

        success_msg = 'Thank you for subscribing to the Flyway India Newsletter!'
        if is_ajax:
            return JsonResponse({'status': 'success', 'message': success_msg})

        messages.success(request, success_msg)
        return redirect(request.POST.get('next') or 'home')

    first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid data.'
    if is_ajax:
        return JsonResponse({'status': 'error', 'message': first_error, 'errors': form.errors}, status=400)

    messages.error(request, f'Subscription error: {first_error}')
    return redirect(request.POST.get('next') or 'home')


def legal(request):
    return render(request, 'legal/legal.html')


def cancellation_refund(request):
    return render(request, 'legal/cancellation-refund.html')


def cookie_policy(request):
    return render(request, 'legal/cookie-policy.html')


def disclaimer(request):
    return render(request, 'legal/disclaimer.html')


def privacy_policy(request):
    return render(request, 'legal/privacy-policy.html')


def terms_conditions(request):
    return render(request, 'legal/terms-conditions.html')


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /dashboard/",
        "",
        f"Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")
