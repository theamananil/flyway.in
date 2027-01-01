from django.urls import path
from . import views

urlpatterns = [
    # Hub & Form Endpoint
    path('', views.services, name='services'),
    path('submit-enquiry/', views.submit_enquiry, name='service_submit_enquiry'),

    # 1. Destinations
    path('destinations/', views.destinations, name='destinations'),

    # 2. Holiday Packages
    path('holiday-packages/', views.holiday_packages, name='holiday_packages'),

    # 3. Hotel Reservations
    path('hotel-reservations/', views.hotel_reservations, name='hotel_reservations'),

    # 4. Flight Booking
    path('flight-booking/', views.flight_booking, name='flight_booking'),

    # 5. Visa Assistance
    path('visa-assistance/', views.visa_assistance, name='visa_assistance'),

    # 6. Charter Services
    path('charter-services/', views.charter_services, name='charter_services'),

    # 7. Cargo Logistics
    path('cargo-logistics/', views.cargo_logistics, name='cargo_logistics'),
]
