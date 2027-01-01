from django.contrib import messages
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from flyway.emails import send_service_enquiry_notifications
from .forms import ServiceEnquiryForm
from .models import (
    Destination,
    DestinationCategory,
    DestinationSectionHeader,
    HolidayPackage,
    HotelCategory,
    VisaCountry,
    CharterAircraft,
    CargoServiceOption,
    ServiceCategory,
)


def services(request):
    """Main Services Hub listing all 7 business verticals with features and CTAs."""
    packages = HolidayPackage.objects.filter(is_active=True, is_featured=True)[:3]
    destinations_list = Destination.objects.filter(is_active=True, is_popular=True)[:4]
    charters = CharterAircraft.objects.filter(is_active=True, is_featured=True)[:3]
    visas = VisaCountry.objects.filter(is_active=True, is_popular=True)[:4]
    cargo_options = CargoServiceOption.objects.filter(is_active=True)[:3]

    return render(request, 'services/services.html', {
        'featured_packages': packages,
        'popular_destinations': destinations_list,
        'featured_charters': charters,
        'popular_visas': visas,
        'cargo_options': cargo_options,
    })


def destinations(request):
    """Listing view of all travel destinations with category filter tabs."""
    header = DestinationSectionHeader.objects.filter(is_active=True).first()
    filter_tabs = DestinationCategory.objects.filter(is_active=True).order_by('sort_order', 'name')
    destinations_list = Destination.objects.filter(is_active=True).order_by('sort_order', 'name')
    return render(request, 'services/destinations.html', {
        'header': header,
        'filter_tabs': filter_tabs,
        'destinations': destinations_list,
    })


def holiday_packages(request):
    """Listing view of all curated holiday packages."""
    packages_qs = HolidayPackage.objects.filter(is_active=True).order_by('sort_order', 'price')
    popular_destinations = Destination.objects.filter(is_active=True).filter(
        Q(is_popular=True) | Q(category='popular')
    )[:6]

    return render(request, 'services/holiday-packages.html', {
        'packages': packages_qs,
        'popular_destinations': popular_destinations,
    })


def hotel_reservations(request):
    """Hotel booking categories and luxury hotel reservations."""
    categories = HotelCategory.objects.filter(is_active=True).order_by('sort_order', 'name')
    return render(request, 'services/hotel-reservations.html', {
        'categories': categories,
    })


def flight_booking(request):
    """Flight booking service page with domestic, international, and charter inquiry."""
    popular_destinations = Destination.objects.filter(is_active=True, is_popular=True)[:4]
    return render(request, 'services/flight-booking.html', {
        'popular_destinations': popular_destinations,
    })


def visa_assistance(request):
    """Visa advisory hub with list of destinations and application assistance."""
    visa_countries = VisaCountry.objects.filter(is_active=True).order_by('sort_order', 'country_name')
    return render(request, 'services/visa-assistance.html', {
        'visa_countries': visa_countries,
    })


def charter_services(request):
    """Private jet chartering and helicopter transfers."""
    aircraft_fleet = CharterAircraft.objects.filter(is_active=True).order_by('sort_order', 'name')
    return render(request, 'services/charter-services.html', {
        'aircraft_fleet': aircraft_fleet,
    })


def cargo_logistics(request):
    """Air cargo, freight forwarding, and cold-chain logistics."""
    cargo_services = CargoServiceOption.objects.filter(is_active=True).order_by('sort_order', 'title')
    return render(request, 'services/cargo-logistics.html', {
        'cargo_services': cargo_services,
    })


@require_POST
def submit_enquiry(request):
    """Unified service booking enquiry submission endpoint with category categorization."""
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    
    post_data = request.POST.copy()
    if 'fullName' not in post_data and 'full_name' in post_data:
        post_data['fullName'] = post_data['full_name']

    form = ServiceEnquiryForm(post_data)

    if form.is_valid():
        enquiry = form.save()
        
        # Categorize service type based on subject / service field
        service_str = enquiry.service.lower()
        if 'flight' in service_str:
            enquiry.service_category = ServiceCategory.FLIGHT_BOOKING
        elif 'hotel' in service_str or 'resort' in service_str or 'room' in service_str:
            enquiry.service_category = ServiceCategory.HOTEL_RESERVATIONS
        elif 'holiday' in service_str or 'package' in service_str or 'tour' in service_str:
            enquiry.service_category = ServiceCategory.HOLIDAY_PACKAGES
        elif 'destination' in service_str:
            enquiry.service_category = ServiceCategory.DESTINATIONS
        elif 'visa' in service_str:
            enquiry.service_category = ServiceCategory.VISA_ASSISTANCE
        elif 'charter' in service_str or 'jet' in service_str or 'helicopter' in service_str:
            enquiry.service_category = ServiceCategory.CHARTER_SERVICES
        elif 'cargo' in service_str or 'freight' in service_str or 'logistics' in service_str:
            enquiry.service_category = ServiceCategory.CARGO_LOGISTICS
        enquiry.save()

        send_service_enquiry_notifications(enquiry)

        # Create unified CustomerEnquiry
        from system.models import CustomerEnquiry, EnquiryType, EnquiryPriority
        type_mapping = {
            ServiceCategory.FLIGHT_BOOKING: EnquiryType.FLIGHT,
            ServiceCategory.HOTEL_RESERVATIONS: EnquiryType.HOTEL,
            ServiceCategory.HOLIDAY_PACKAGES: EnquiryType.HOLIDAY,
            ServiceCategory.DESTINATIONS: EnquiryType.TRAVEL,
            ServiceCategory.VISA_ASSISTANCE: EnquiryType.VISA,
            ServiceCategory.CHARTER_SERVICES: EnquiryType.CHARTER,
            ServiceCategory.CARGO_LOGISTICS: EnquiryType.CARGO,
        }
        mapped_type = type_mapping.get(enquiry.service_category, EnquiryType.TRAVEL)

        CustomerEnquiry.objects.create(
            full_name=enquiry.full_name,
            email=enquiry.email,
            phone=enquiry.phone,
            subject=enquiry.service,
            related_service=enquiry.service,
            destination=enquiry.destination or '',
            travel_date=enquiry.travel_date,
            num_travelers=enquiry.num_travelers or '',
            room_or_cabin_type=enquiry.room_type or '',
            enquiry_type=mapped_type,
            message=enquiry.message or f"Booking request for {enquiry.service}",
            priority=EnquiryPriority.HIGH if mapped_type in [EnquiryType.CHARTER, EnquiryType.CARGO] else EnquiryPriority.MEDIUM,
            ip_address=request.META.get('REMOTE_ADDR'),
            source_url=request.POST.get('next') or request.path,
        )

        success_msg = 'Thank you! Your booking request has been received. Our travel concierge will contact you shortly.'
        if is_ajax:
            return JsonResponse({'status': 'success', 'id': enquiry.id, 'message': success_msg})

        messages.success(request, success_msg)
        return redirect(request.POST.get('next') or 'services')

    first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid booking enquiry data.'
    if is_ajax:
        return JsonResponse({'status': 'error', 'message': first_error, 'errors': form.errors}, status=400)

    messages.error(request, f'Booking request error: {first_error}')
    return redirect(request.POST.get('next') or 'services')
