import tempfile
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from about.models import Career, JobApplication, PartnerEnquiry, TeamMember, EmploymentType, ApplicationStatus
from system.models import CustomerEnquiry, EnquiryType


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class AboutSectionTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.team_member = TeamMember.objects.create(
            name="Alexander Wright",
            role="Chief Operating Officer",
            department="Operations",
            is_leadership=True,
            is_active=True
        )
        self.career = Career.objects.create(
            title="Senior Aviation Travel Consultant",
            department="Client Relations",
            location="Bengaluru, India (Hybrid)",
            experience="3-5 years",
            employment_type=EmploymentType.FULL_TIME,
            description="Seeking an experienced aviation consultant...",
            requirements="Amadeus GDS certification\n3+ years corporate travel experience",
            skills="Amadeus, Sabre, Ticketing",
            is_active=True
        )

    def test_about_page_renders_team(self):
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alexander Wright")

    def test_team_page_renders(self):
        response = self.client.get(reverse('team'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alexander Wright")

    def test_careers_page_renders_openings(self):
        response = self.client.get(reverse('careers'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Senior Aviation Travel Consultant")

    def test_partner_page_renders(self):
        response = self.client.get(reverse('partner'))
        self.assertEqual(response.status_code, 200)

        partners_resp = self.client.get(reverse('partners'))
        self.assertEqual(partners_resp.status_code, 200)

    def test_valid_job_application_with_pdf_resume(self):
        pdf_content = b"%PDF-1.4 sample resume content..."
        resume_file = SimpleUploadedFile(
            "resume_john_doe.pdf",
            pdf_content,
            content_type="application/pdf"
        )
        data = {
            'career_id': self.career.id,
            'jobTitle': self.career.title,
            'fullName': 'John Doe',
            'emailAddr': 'john.doe@example.com',
            'phoneNum': '+91 98765 33333',
            'currentRole': 'Travel Executive',
            'experience': '3-5 years',
            'coverNote': 'I have 4 years of luxury travel operations experience.',
            'resume': resume_file,
        }
        mail.outbox = []
        response = self.client.post(
            reverse('submit_application'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 200)
        json_data = response.json()
        self.assertEqual(json_data['status'], 'success')

        app_obj = JobApplication.objects.filter(email='john.doe@example.com').first()
        self.assertIsNotNone(app_obj)
        self.assertEqual(app_obj.full_name, 'John Doe')
        self.assertTrue(app_obj.resume.name.endswith('.pdf'))
        self.assertEqual(app_obj.status, ApplicationStatus.NEW)

        # Check unified CustomerEnquiry creation
        cust_enq = CustomerEnquiry.objects.filter(email='john.doe@example.com').first()
        self.assertIsNotNone(cust_enq)
        self.assertTrue(cust_enq.enquiry_number.startswith('FLY-'))

        # Check emails triggered
        self.assertEqual(len(mail.outbox), 2)
        admin_email = mail.outbox[0]
        user_email = mail.outbox[1]
        self.assertIn('john.doe@example.com', user_email.to)
        self.assertIn('John Doe', admin_email.body)

    def test_job_application_disallows_unsafe_files(self):
        unsafe_file = SimpleUploadedFile(
            "malicious_script.exe",
            b"MZ executable content...",
            content_type="application/x-msdownload"
        )
        data = {
            'career_id': self.career.id,
            'fullName': 'Attacker',
            'emailAddr': 'attacker@example.com',
            'phoneNum': '+91 98765 44444',
            'resume': unsafe_file,
        }
        response = self.client.post(
            reverse('submit_application'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(JobApplication.objects.filter(email='attacker@example.com').exists())

    def test_job_application_disallows_oversized_files(self):
        oversized_content = b"0" * (6 * 1024 * 1024)
        oversized_file = SimpleUploadedFile(
            "large_resume.pdf",
            oversized_content,
            content_type="application/pdf"
        )
        data = {
            'career_id': self.career.id,
            'fullName': 'Big File User',
            'emailAddr': 'bigfile@example.com',
            'phoneNum': '+91 98765 55555',
            'resume': oversized_file,
        }
        response = self.client.post(
            reverse('submit_application'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(JobApplication.objects.filter(email='bigfile@example.com').exists())

    def test_valid_partner_enquiry(self):
        data = {
            'company_name': 'Global Jet Charters Ltd',
            'contact_name': 'Sarah Connor',
            'email': 'sarah@globaljet.com',
            'phone': '+44 20 7946 0999',
            'partnership_type': 'Aircraft Charter Provider',
            'message': 'We would like to partner with Flyway India for European charter operations.',
        }
        mail.outbox = []
        response = self.client.post(reverse('submit_partner_enquiry'), data, follow=True)
        self.assertEqual(response.status_code, 200)

        enquiry = PartnerEnquiry.objects.filter(email='sarah@globaljet.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.company_name, 'Global Jet Charters Ltd')

        # Check unified CustomerEnquiry creation
        cust_enq = CustomerEnquiry.objects.filter(email='sarah@globaljet.com').first()
        self.assertIsNotNone(cust_enq)
        self.assertEqual(cust_enq.enquiry_type, EnquiryType.PARTNERSHIP)

        # Check emails triggered
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('sarah@globaljet.com', mail.outbox[1].to)

    def test_invalid_partner_enquiry(self):
        data = {
            'company_name': '',
            'contact_name': '',
            'email': 'not-an-email',
            'message': 'Hi',
        }
        response = self.client.post(
            reverse('submit_partner_enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(PartnerEnquiry.objects.filter(email='not-an-email').exists())
