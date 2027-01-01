from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse
from app.models import ContactEnquiry, NewsletterSubscriber
from services.models import Destination
from about.models import TeamMember, Career


class PublicRoutesTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        # Seed test data for index and other views
        Destination.objects.create(
            name="Paris",
            location="France",
            category="popular",
            price_from=45000,
            is_popular=True,
            is_active=True
        )
        TeamMember.objects.create(
            name="Jane Doe",
            role="Director",
            department="Operations",
            is_leadership=True,
            is_active=True
        )
        Career.objects.create(
            title="Senior Aviation Travel Consultant",
            department="Client Relations",
            location="Bengaluru, India",
            experience="3-5 years",
            description="Seeking an experienced aviation consultant...",
            skills="Amadeus, Sabre, Ticketing",
            is_active=True
        )

    def test_all_public_named_routes_load_successfully(self):
        """Verify all named public routes load with status 200."""
        routes = [
            'home',
            'contact',
            'services',
            'destinations',
            'holiday_packages',
            'hotel_reservations',
            'flight_booking',
            'visa_assistance',
            'charter_services',
            'cargo_logistics',
            'about',
            'team',
            'careers',
            'partner',
            'partners',
            'legal',
            'cancellation_refund',
            'cookie_policy',
            'disclaimer',
            'privacy_policy',
            'terms_conditions',
        ]

        for route_name in routes:
            url = reverse(route_name)
            response = self.client.get(url)
            self.assertEqual(
                response.status_code, 200,
                f"Expected route '{route_name}' ({url}) to return 200, got {response.status_code}"
            )
            self.assertContains(response, "Flyway", status_code=200)

    def test_all_public_explicit_paths_load_successfully(self):
        """Verify exact public URL paths load with status 200."""
        public_paths = [
            '/',
            '/about/',
            '/about/team/',
            '/about/careers/',
            '/about/partners/',
            '/about/partner/',
            '/services/',
            '/services/destinations/',
            '/services/holiday-packages/',
            '/services/hotel-reservations/',
            '/services/flight-booking/',
            '/services/visa-assistance/',
            '/services/charter-services/',
            '/services/cargo-logistics/',
            '/contact/',
            '/partners/',
            '/partner/',
            '/destinations/',
            '/careers/',
            '/legal/',
            '/legal/cancellation-refund/',
            '/legal/cookie-policy/',
            '/legal/disclaimer/',
            '/legal/privacy-policy/',
            '/legal/terms-conditions/',
        ]

        for path in public_paths:
            response = self.client.get(path)
            self.assertEqual(
                response.status_code, 200,
                f"Expected explicit path '{path}' to return 200, got {response.status_code}"
            )

    def test_sitemap_xml(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/xml', response['Content-Type'])
        self.assertContains(response, '<urlset')

    def test_robots_txt(self):
        response = self.client.get(reverse('robots_txt'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'User-agent: *')
        self.assertContains(response, 'Disallow: /admin/')
        self.assertContains(response, 'Disallow: /dashboard/')
        self.assertContains(response, 'Sitemap:')

    def test_legal_shortcut_routes(self):
        shortcuts = [
            '/privacy/',
            '/terms/',
            '/cancellation/',
            '/refund-policy/',
            '/cookie-policy/',
            '/disclaimer/',
        ]
        for path in shortcuts:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, f"Shortcut {path} failed with status {response.status_code}")

    def test_seo_meta_and_open_graph_tags_present(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('<link rel="canonical"', content)
        self.assertIn('property="og:title"', content)
        self.assertIn('property="og:description"', content)
        self.assertIn('name="twitter:card"', content)
        self.assertIn('application/ld+json', content)

    def test_404_error_handler(self):
        response = self.client.get('/non-existent-random-page-12345/')
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, '404', status_code=404)

    def test_500_error_template_exists_and_renders(self):
        from flyway.urls import error_500
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/fake-500/')
        response = error_500(request)
        self.assertEqual(response.status_code, 500)
        self.assertIn(b'500', response.content)


class ContactEnquiryFormTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_valid_contact_submission(self):
        data = {
            'fullName': 'Rahul Sharma',
            'email': 'rahul.sharma@example.com',
            'phone': '+91 98765 43210',
            'subject': 'Flight Booking',
            'department': 'Operations',
            'message': 'I would like to inquire about business class flights to London.',
        }
        mail.outbox = []
        response = self.client.post(reverse('submit_enquiry'), data, follow=True)
        self.assertEqual(response.status_code, 200)

        # Check DB
        enquiry = ContactEnquiry.objects.filter(email='rahul.sharma@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.full_name, 'Rahul Sharma')
        self.assertEqual(enquiry.subject, 'Flight Booking')

        # Check notification & acknowledgement emails
        self.assertEqual(len(mail.outbox), 2)
        admin_email = mail.outbox[0]
        user_email = mail.outbox[1]
        self.assertIn('rahul.sharma@example.com', user_email.to)
        self.assertIn('Rahul Sharma', admin_email.body)

    def test_ajax_contact_submission(self):
        data = {
            'fullName': 'Priya Patel',
            'email': 'priya.patel@example.com',
            'phone': '+91 98765 11111',
            'subject': 'Holiday Packages',
            'message': 'Need itinerary for 4 people to Switzerland.',
        }
        response = self.client.post(
            reverse('submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertEqual(json_data['status'], 'success')
        self.assertTrue(ContactEnquiry.objects.filter(email='priya.patel@example.com').exists())

    def test_invalid_contact_missing_fields(self):
        data = {
            'fullName': '',
            'email': 'not-an-email',
            'phone': '123',
            'message': '',
        }
        response = self.client.post(
            reverse('submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ContactEnquiry.objects.filter(email='not-an-email').exists())

    def test_honeypot_spam_rejection(self):
        data = {
            'fullName': 'Spam Bot',
            'email': 'bot@spam.com',
            'phone': '+91 98765 43210',
            'message': 'Spam message test',
            'website_hp': 'http://spamsite.com',  # Honeypot filled by bot
        }
        response = self.client.post(
            reverse('submit_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ContactEnquiry.objects.filter(email='bot@spam.com').exists())


class NewsletterSubscriptionTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_valid_newsletter_subscription(self):
        data = {
            'fullName': 'Amit Verma',
            'country': 'India',
            'email': 'amit.verma@example.com',
            'phone': '+91 98765 22222',
        }
        mail.outbox = []
        response = self.client.post(
            reverse('subscribe_newsletter'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(NewsletterSubscriber.objects.filter(email='amit.verma@example.com').exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('amit.verma@example.com', mail.outbox[0].to)

    def test_duplicate_newsletter_subscription_idempotent(self):
        NewsletterSubscriber.objects.create(
            full_name='Amit Verma',
            country='India',
            email='amit.verma@example.com',
            phone='+91 98765 22222'
        )
        data = {
            'fullName': 'Amit Verma Updated',
            'country': 'Singapore',
            'email': 'amit.verma@example.com',
            'phone': '+65 9123 4567',
        }
        response = self.client.post(reverse('subscribe_newsletter'), data, follow=True)
        self.assertEqual(response.status_code, 200)
        sub = NewsletterSubscriber.objects.get(email='amit.verma@example.com')
        self.assertEqual(sub.full_name, 'Amit Verma Updated')
        self.assertEqual(sub.country, 'Singapore')
