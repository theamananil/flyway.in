from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from flyway.emails import send_job_application_notifications, send_partner_enquiry_notifications
from .forms import JobApplicationForm, PartnerEnquiryForm
from .models import Career, TeamMember, JobApplication, PartnerEnquiry


def about(request):
    return render(request, 'about/about.html', {
        'team_members': TeamMember.objects.filter(is_active=True, is_leadership=True),
    })


def careers(request):
    careers_qs = Career.objects.filter(is_active=True).order_by('sort_order', 'title')
    departments = careers_qs.exclude(department='').values_list('department', flat=True).distinct()
    return render(request, 'about/careers.html', {
        'careers': careers_qs,
        'departments': sorted(list(departments)),
    })


def teams(request):
    team_members = TeamMember.objects.filter(is_active=True)
    leaders = team_members.filter(is_leadership=True)
    departments = team_members.filter(is_leadership=False).exclude(department='').values_list('department', flat=True).distinct()
    return render(request, 'about/teams.html', {
        'team_members': team_members,
        'leaders': leaders,
        'departments': sorted(list(departments)),
    })


def partner(request):
    return render(request, 'about/partner.html')


@require_POST
def submit_application(request):
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    
    # Normalize POST data for field name variations
    post_data = request.POST.copy()
    if 'fullName' not in post_data and 'full_name' in post_data:
        post_data['fullName'] = post_data['full_name']
    elif 'fullName' not in post_data and ('firstName' in post_data or 'lastName' in post_data):
        post_data['fullName'] = f"{post_data.get('firstName', '')} {post_data.get('lastName', '')}".strip()

    if 'emailAddr' not in post_data and 'email' in post_data:
        post_data['emailAddr'] = post_data['email']

    if 'phoneNum' not in post_data and 'phone' in post_data:
        post_data['phoneNum'] = post_data['phone']

    if 'currentRole' not in post_data and 'current_role' in post_data:
        post_data['currentRole'] = post_data['current_role']

    if 'coverNote' not in post_data and 'message' in post_data:
        post_data['coverNote'] = post_data['message']

    if 'jobTitle' not in post_data and 'job_title' in post_data:
        post_data['jobTitle'] = post_data['job_title']

    form = JobApplicationForm(post_data, request.FILES)

    if form.is_valid():
        app_obj = form.save()
        send_job_application_notifications(app_obj)

        # Create unified CustomerEnquiry for tracking in work management
        from system.models import CustomerEnquiry, EnquiryType, EnquiryPriority
        CustomerEnquiry.objects.create(
            full_name=app_obj.full_name,
            email=app_obj.email,
            phone=app_obj.phone,
            subject=f"Job Application: {app_obj.job_title}",
            related_service=f"Careers / {app_obj.department or 'General'}",
            enquiry_type=EnquiryType.BUSINESS,
            message=f"Candidate Application for {app_obj.job_title}.\nExperience: {app_obj.experience}\nCurrent Role: {app_obj.current_role}\nLinkedIn: {app_obj.linkedin}\nNote: {app_obj.message}",
            priority=EnquiryPriority.MEDIUM,
            ip_address=request.META.get('REMOTE_ADDR'),
            source_url=request.POST.get('next') or request.path,
        )

        success_msg = 'Your application has been submitted successfully. Our HR team will review your profile.'
        if is_ajax:
            return JsonResponse({'status': 'success', 'id': app_obj.id, 'message': success_msg})

        messages.success(request, success_msg)
        return redirect(request.POST.get('next') or 'careers')

    first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid application data.'
    if is_ajax:
        return JsonResponse({'status': 'error', 'message': first_error, 'errors': form.errors}, status=400)

    messages.error(request, f'Application error: {first_error}')
    return redirect(request.POST.get('next') or 'careers')


@require_POST
def submit_partner_enquiry(request):
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    form = PartnerEnquiryForm(request.POST)

    if form.is_valid():
        enquiry = form.save()
        send_partner_enquiry_notifications(enquiry)

        # Create unified CustomerEnquiry
        from system.models import CustomerEnquiry, EnquiryType, EnquiryPriority
        CustomerEnquiry.objects.create(
            full_name=enquiry.contact_name,
            email=enquiry.email,
            phone=enquiry.phone or '',
            company_name=enquiry.company_name,
            subject=f"Partnership: {enquiry.partnership_type or 'General'}",
            related_service=enquiry.partnership_type or 'Partnership',
            enquiry_type=EnquiryType.PARTNERSHIP,
            message=enquiry.message,
            priority=EnquiryPriority.HIGH,
            ip_address=request.META.get('REMOTE_ADDR'),
            source_url=request.POST.get('next') or request.path,
        )

        success_msg = 'Thank you for your enquiry. Our partnerships team will contact you soon.'
        if is_ajax:
            return JsonResponse({'status': 'success', 'id': enquiry.id, 'message': success_msg})

        messages.success(request, success_msg)
        return redirect('partner')

    first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid submission data.'
    if is_ajax:
        return JsonResponse({'status': 'error', 'message': first_error, 'errors': form.errors}, status=400)

    messages.error(request, f'Partner enquiry error: {first_error}')
    return redirect('partner')
