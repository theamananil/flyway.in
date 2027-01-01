from datetime import date, timedelta
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse
from services.models import (
    Destination,
    DestinationCategory,
    HolidayPackage,
    HotelCategory,
    VisaCountry,
    CharterAircraft,
    CargoServiceOption,
    ServiceEnquiry,
    ServiceCategory,
)


class ServicesSectionTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = DestinationCategory.objects.create(
            name="International",
            slug="international",
            sort_order=1,
            is_active=True
        )
        self.destination = Destination.objects.create(
            name="Maldives Luxury Escape",
            slug="maldives-luxury-escape",
            location="Maldives",
            category="international",
            duration="5 Days / 4 Nights",
            price_from=85000,
            rating=4.9,
            is_popular=True,
            is_active=True
        )
        self.package = HolidayPackage.objects.create(
            title="Maldives Lagoon Villa Retreat",
            slug="maldives-lagoon-villa-retreat",
            destination=self.destination,
            duration="5 Days / 4 Nights",
            price=115000,
            is_featured=True,
            is_active=True
        )
        self.hotel = HotelCategory.objects.create(
            name="5-Star Ultra Luxury Resorts",
            slug="5-star-ultra-luxury-resorts",
            discount_badge="Exclusive 15% Off",
            description="Handpicked private island resorts and 5-star villas.",
            is_active=True
        )
        self.visa = VisaCountry.objects.create(
            country_name="United Arab Emirates",
            slug="united-arab-emirates",
            visa_type="Tourist e-Visa",
            fee_from=6500,
            is_popular=True,
            is_active=True
        )
        self.charter = CharterAircraft.objects.create(
            name="Bombardier Global 6000",
            slug="bombardier-global-6000",
            aircraft_type="Heavy Jet",
            passenger_capacity="12 - 14 Passengers",
            is_featured=True,
            is_active=True
        )
        self.cargo = CargoServiceOption.objects.create(
            title="Pharma Cold Chain Air Cargo",
            slug="pharma-cold-chain-air-cargo",
            delivery_speed="24 - 48 Hours",
            is_active=True
        )

    # 1. Service Listing Tests
    def test_services_index_loads(self):
        response = self.client.get(reverse('services'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Flight Booking")
        self.assertContains(response, "Hotel Reservations")
        self.assertContains(response, "Holiday Packages")
        self.assertContains(response, "Destinations")
        self.assertContains(response, "Visa Assistance")
        self.assertContains(response, "Charter Services")
        self.assertContains(response, "Cargo Logistics")

    def test_destinations_page_loads_with_data(self):
        response = self.client.get(reverse('destinations'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maldives Luxury Escape")

    def test_destinations_root_page_loads(self):
        response = self.client.get(reverse('destinations_root'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maldives Luxury Escape")

    def test_holiday_packages_loads(self):
        response = self.client.get(reverse('holiday_packages'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maldives Lagoon Villa Retreat")

    def test_hotel_reservations_loads(self):
        response = self.client.get(reverse('hotel_reservations'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "5-Star Ultra Luxury Resorts")

    def test_flight_booking_loads(self):
        response = self.client.get(reverse('flight_booking'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Flight Booking")

    def test_visa_assistance_loads(self):
        response = self.client.get(reverse('visa_assistance'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "United Arab Emirates")

    def test_charter_services_loads(self):
        response = self.client.get(reverse('charter_services'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bombardier Global 6000")

    def test_cargo_logistics_loads(self):
        response = self.client.get(reverse('cargo_logistics'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pharma Cold Chain Air Cargo")

    # Form Submissions and Categorization Tests
    def test_valid_service_enquiry_and_categorization(self):
        future_date = (date.today() + timedelta(days=30)).strftime('%Y-%m-%d')
        data = {
            'fullName': 'Dev Sharma',
            'email': 'dev.sharma@example.com',
            'phone': '+91 98765 66666',
            'subject': 'Private Jet Charter - Bombardier Global 6000',
            'destination': 'Dubai',
            'startDate': future_date,
            'numTravelers': '6',
            'roomType': 'suite',
            'message': 'Need direct charter flight from Mumbai to Dubai for executive team.',
        }
        mail.outbox = []
        response = self.client.post(
            reverse('service_submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertEqual(json_data['status'], 'success')

        enquiry = ServiceEnquiry.objects.filter(email='dev.sharma@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.service_category, ServiceCategory.CHARTER_SERVICES)
        self.assertEqual(enquiry.num_travelers, '6')
        self.assertEqual(enquiry.room_type, 'suite')

        # Check notification emails
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('dev.sharma@example.com', mail.outbox[1].to)

    def test_visa_enquiry_categorization(self):
        data = {
            'fullName': 'Pooja Hegde',
            'email': 'pooja@example.com',
            'phone': '+91 98765 12345',
            'subject': 'Visa Assistance - Schengen Europe',
            'destination': 'Europe',
            'message': 'Need appointment assistance for Schengen visa.',
        }
        response = self.client.post(
            reverse('service_submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        enquiry = ServiceEnquiry.objects.filter(email='pooja@example.com').first()
        self.assertEqual(enquiry.service_category, ServiceCategory.VISA_ASSISTANCE)

    def test_cargo_enquiry_categorization(self):
        data = {
            'fullName': 'Logistics Manager',
            'email': 'logistics@pharma.com',
            'phone': '+91 98765 99999',
            'subject': 'Air Cargo Freight Quote',
            'destination': 'Frankfurt',
            'message': 'Shipping 5 tons cold chain vaccines.',
        }
        response = self.client.post(
            reverse('service_submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        enquiry = ServiceEnquiry.objects.filter(email='logistics@pharma.com').first()
        self.assertEqual(enquiry.service_category, ServiceCategory.CARGO_LOGISTICS)

    def test_service_enquiry_rejects_past_date(self):
        past_date = (date.today() - timedelta(days=10)).strftime('%Y-%m-%d')
        data = {
            'fullName': 'Late Traveler',
            'email': 'late@example.com',
            'phone': '+91 98765 77777',
            'subject': 'Holiday Packages',
            'startDate': past_date,
        }
        response = self.client.post(
            reverse('service_submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ServiceEnquiry.objects.filter(email='late@example.com').exists())

    def test_service_enquiry_honeypot_rejection(self):
        data = {
            'fullName': 'Spam Traveler',
            'email': 'spam@travel.com',
            'phone': '+91 98765 88888',
            'subject': 'Flight Booking',
            'website_hp': 'http://spam.org',
        }
        response = self.client.post(
            reverse('service_submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ServiceEnquiry.objects.filter(email='spam@travel.com').exists())
