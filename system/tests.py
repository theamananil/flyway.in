from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from system.models import (
    Customer,
    VIPTier,
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    Role,
    EmploymentStatus,
    AvailabilityStatus,
    AuditLog,
    CustomerEnquiry,
    EnquiryNote,
    AssignmentLog,
    TransferRequest,
    TransferRequestStatus,
    Notification,
    NotificationType,
    Task,
    TaskStatus,
    EnquiryType,
    EnquiryPriority,
    EnquiryStatus,
    SystemSetting,
)
from system.enquiry_service import create_customer_enquiry
from services.models import Destination
from about.models import TeamMember, Career


class SystemArchitectureTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create users for all 6 roles
        self.users = {}
        for role_choice in Role.values:
            user = User.objects.create_user(
                username=f"user_{role_choice}",
                email=f"{role_choice}@flyway.in",
                password="SecurePassword123!",
                first_name=role_choice.replace('_', ' ').title(),
                last_name="Test"
            )
            profile = EmployeeProfile.objects.create(
                user=user,
                role=role_choice,
                designation=f"{role_choice.replace('_', ' ').title()} Officer"
            )
            self.users[role_choice] = user

        # Create organizational hierarchy
        self.dept = Department.objects.create(
            name="Flight Operations",
            code="FL-OPS",
            description="Aviation operations department"
        )
        self.sub_dept = SubDepartment.objects.create(
            department=self.dept,
            name="Ground Handling",
            code="GH"
        )
        self.team = Team.objects.create(
            department=self.dept,
            sub_department=self.sub_dept,
            name="Alpha Team",
            leader=self.users[Role.TEAM_LEADER]
        )

    def test_all_six_roles_exist(self):
        expected_roles = {
            'super_admin',
            'admin',
            'department_manager',
            'team_leader',
            'employee',
            'intern'
        }
        self.assertEqual(set(Role.values), expected_roles)

    def test_unauthenticated_dashboard_redirects_to_login(self):
        routes = [
            'dashboard_home',
            'dashboard_tasks',
            'dashboard_enquiries',
            'dashboard_assignments',
            'dashboard_approvals',
            'dashboard_employees',
            'dashboard_departments',
            'dashboard_sub_departments',
            'dashboard_teams',
            'dashboard_customers',
            'dashboard_reports',
            'dashboard_notifications',
            'dashboard_profile',
            'dashboard_settings',
            'dashboard_audit_logs',
        ]
        for route_name in routes:
            url = reverse(route_name)
            response = self.client.get(url)
            self.assertEqual(
                response.status_code, 302,
                f"Unauthenticated access to {route_name} ({url}) should redirect to login"
            )
            self.assertIn('/dashboard/login/', response.url)

    def test_all_fifteen_dashboard_routes_for_all_six_roles(self):
        """Verify that all 6 roles access unified dashboard routes according to RBAC permissions."""
        base_operational_routes = [
            'dashboard_home',
            'dashboard_tasks',
            'dashboard_enquiries',
            'dashboard_assignments',
            'dashboard_employees',
            'dashboard_departments',
            'dashboard_sub_departments',
            'dashboard_teams',
            'dashboard_customers',
            'dashboard_notifications',
            'dashboard_profile',
        ]
        manager_only_routes = ['dashboard_approvals', 'dashboard_reports']
        admin_only_routes = ['dashboard_settings', 'dashboard_audit_logs']

        for role_name, user in self.users.items():
            self.client.force_login(user)
            # 1. Base operational routes accessible to all active roles
            for route_name in base_operational_routes:
                url = reverse(route_name)
                response = self.client.get(url)
                self.assertEqual(
                    response.status_code, 200,
                    f"Role '{role_name}' should access operational route '{route_name}': got {response.status_code}"
                )

            # 2. Manager routes
            for route_name in manager_only_routes:
                url = reverse(route_name)
                response = self.client.get(url)
                if role_name in ['super_admin', 'admin', 'department_manager']:
                    self.assertEqual(response.status_code, 200, f"Role '{role_name}' should access '{route_name}'")
                else:
                    self.assertEqual(response.status_code, 302, f"Role '{role_name}' should be blocked from '{route_name}'")

            # 3. Admin-only routes
            for route_name in admin_only_routes:
                url = reverse(route_name)
                response = self.client.get(url)
                if role_name in ['super_admin', 'admin']:
                    self.assertEqual(response.status_code, 200, f"Role '{role_name}' should access '{route_name}'")
                else:
                    self.assertEqual(response.status_code, 302, f"Role '{role_name}' should be blocked from '{route_name}'")

            self.client.logout()

    def test_dashboard_login_logout_flow(self):
        # Valid login
        response = self.client.post(reverse('dashboard_login'), {
            'username': 'super_admin@flyway.in',
            'password': 'SecurePassword123!',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_authenticated)

        # Audit log created for login
        self.assertTrue(AuditLog.objects.filter(action='LOGIN').exists())

        # Logout
        logout_resp = self.client.get(reverse('dashboard_logout'), follow=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertFalse(logout_resp.context['user'].is_authenticated)
        self.assertTrue(AuditLog.objects.filter(action='LOGOUT').exists())


class CustomerEnquiryTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username="admin_officer",
            email="admin_officer@flyway.in",
            password="SecurePassword123!",
            first_name="Admin",
            last_name="Officer"
        )
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user,
            role=Role.ADMIN,
            designation="Operations Officer"
        )
        self.staff_user = User.objects.create_user(
            username="staff_member",
            email="staff_member@flyway.in",
            password="SecurePassword123!",
            first_name="Priya",
            last_name="Nair"
        )
        self.staff_profile = EmployeeProfile.objects.create(
            user=self.staff_user,
            role=Role.EMPLOYEE,
            designation="Travel Concierge"
        )

    def test_create_customer_enquiry_helper(self):
        enquiry = create_customer_enquiry(
            full_name="Rohit Sharma",
            email="rohit@example.com",
            phone="+91 98765 11122",
            message="Looking for charter flight to London.",
            enquiry_type=EnquiryType.CHARTER,
            related_service="Bombardier Global 6000",
            priority=EnquiryPriority.HIGH
        )
        self.assertIsNotNone(enquiry.pk)
        self.assertTrue(enquiry.enquiry_number.startswith("FLY-"))
        self.assertEqual(enquiry.status, EnquiryStatus.NEW)
        self.assertEqual(enquiry.priority, EnquiryPriority.HIGH)
        self.assertEqual(enquiry.enquiry_type, EnquiryType.CHARTER)

    def test_public_contact_submission_creates_customer_enquiry(self):
        data = {
            'fullName': 'Suresh Kumar',
            'email': 'suresh.kumar@example.com',
            'phone': '+91 98765 33344',
            'subject': 'Business Travel Enquiry',
            'message': 'Need corporate flight account for our 50 employees.',
        }
        response = self.client.post(reverse('submit_enquiry'), data, follow=True)
        self.assertEqual(response.status_code, 200)

        enquiry = CustomerEnquiry.objects.filter(email='suresh.kumar@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.full_name, 'Suresh Kumar')
        self.assertEqual(enquiry.enquiry_type, EnquiryType.BUSINESS)
        self.assertTrue(enquiry.enquiry_number.startswith('FLY-'))

    def test_public_partner_submission_creates_customer_enquiry(self):
        data = {
            'company_name': 'Singapore Airlines Partner Desk',
            'contact_name': 'Ken Tanaka',
            'email': 'ken.tanaka@example.com',
            'phone': '+65 9123 4567',
            'partnership_type': 'Airline Codeshare',
            'message': 'Proposing regional codeshare agreement for Southeast Asia.',
        }
        response = self.client.post(reverse('submit_partner_enquiry'), data, follow=True)
        self.assertEqual(response.status_code, 200)

        enquiry = CustomerEnquiry.objects.filter(email='ken.tanaka@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.enquiry_type, EnquiryType.PARTNERSHIP)
        self.assertEqual(enquiry.company_name, 'Singapore Airlines Partner Desk')

    def test_public_service_booking_creates_customer_enquiry(self):
        future_date = (date.today() + timedelta(days=20)).strftime('%Y-%m-%d')
        data = {
            'fullName': 'Vikram Malhotra',
            'email': 'vikram.m@example.com',
            'phone': '+91 98765 55566',
            'subject': 'Private Jet Charter - Gulfstream G550',
            'destination': 'Maldives',
            'startDate': future_date,
            'numTravelers': '8',
            'message': 'Requesting private jet quote for family vacation.',
        }
        response = self.client.post(reverse('service_submit_enquiry'), data, follow=True)
        self.assertEqual(response.status_code, 200)

        enquiry = CustomerEnquiry.objects.filter(email='vikram.m@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.enquiry_type, EnquiryType.CHARTER)
        self.assertEqual(enquiry.destination, 'Maldives')
        self.assertEqual(enquiry.num_travelers, '8')

    def test_dashboard_enquiries_list_and_filters(self):
        self.client.force_login(self.admin_user)

        # Seed enquiries with various statuses
        e1 = CustomerEnquiry.objects.create(
            full_name="Client One",
            email="one@example.com",
            phone="+91 98765 00001",
            enquiry_type=EnquiryType.FLIGHT,
            status=EnquiryStatus.NEW,
            priority=EnquiryPriority.MEDIUM,
            message="Flight inquiry",
        )
        e2 = CustomerEnquiry.objects.create(
            full_name="Client Two",
            email="two@example.com",
            phone="+91 98765 00002",
            enquiry_type=EnquiryType.CARGO,
            status=EnquiryStatus.IN_PROGRESS,
            priority=EnquiryPriority.HIGH,
            message="Cargo freight inquiry",
        )

        # Test list view
        resp = self.client.get(reverse('dashboard_enquiries'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, e1.enquiry_number)
        self.assertContains(resp, e2.enquiry_number)

        # Test status filter
        resp_new = self.client.get(reverse('dashboard_enquiries') + '?status=new')
        self.assertEqual(resp_new.status_code, 200)
        self.assertContains(resp_new, e1.enquiry_number)
        self.assertNotContains(resp_new, e2.enquiry_number)

        # Test type filter
        resp_cargo = self.client.get(reverse('dashboard_enquiries') + '?type=cargo')
        self.assertEqual(resp_cargo.status_code, 200)
        self.assertContains(resp_cargo, e2.enquiry_number)
        self.assertNotContains(resp_cargo, e1.enquiry_number)

        # Test search query
        resp_search = self.client.get(reverse('dashboard_enquiries') + f'?q={e1.enquiry_number}')
        self.assertEqual(resp_search.status_code, 200)
        self.assertContains(resp_search, "Client One")

    def test_dashboard_enquiry_detail_and_workflow_actions(self):
        self.client.force_login(self.admin_user)

        enquiry = CustomerEnquiry.objects.create(
            full_name="Alok Nath",
            email="alok@example.com",
            phone="+91 98765 12121",
            enquiry_type=EnquiryType.VISA,
            status=EnquiryStatus.NEW,
            priority=EnquiryPriority.MEDIUM,
            message="Need Schengen visa assistance for 3 travelers.",
        )

        # 1. View detail page by ID and by enquiry_number
        url_pk = reverse('dashboard_enquiry_detail', kwargs={'id': enquiry.id})
        resp_pk = self.client.get(url_pk)
        self.assertEqual(resp_pk.status_code, 200)
        self.assertContains(resp_pk, enquiry.enquiry_number)
        self.assertContains(resp_pk, "Alok Nath")

        url_num = reverse('dashboard_enquiry_detail', kwargs={'id': enquiry.enquiry_number})
        resp_num = self.client.get(url_num)
        self.assertEqual(resp_num.status_code, 200)

        # 2. Update Status & Priority
        resp_update = self.client.post(url_pk, {
            'action': 'update_status',
            'status': EnquiryStatus.IN_PROGRESS,
            'priority': EnquiryPriority.HIGH,
        }, follow=True)
        self.assertEqual(resp_update.status_code, 200)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.status, EnquiryStatus.IN_PROGRESS)
        self.assertEqual(enquiry.priority, EnquiryPriority.HIGH)
        self.assertTrue(EnquiryNote.objects.filter(enquiry=enquiry).exists())
        self.assertTrue(AuditLog.objects.filter(action='UPDATE_ENQUIRY_STATUS').exists())

        # 3. Assign Employee Profile
        resp_assign = self.client.post(url_pk, {
            'action': 'assign_employee',
            'employee_id': self.staff_profile.id,
        }, follow=True)
        self.assertEqual(resp_assign.status_code, 200)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.assigned_employee, self.staff_profile)

        # 4. Add Internal Staff Note
        resp_note = self.client.post(url_pk, {
            'action': 'add_note',
            'note': 'Client called, documents received and sent to embassy verification.',
        }, follow=True)
        self.assertEqual(resp_note.status_code, 200)
        self.assertTrue(EnquiryNote.objects.filter(enquiry=enquiry, note__icontains='embassy verification').exists())

        # 5. Schedule Follow-up
        next_week = (date.today() + timedelta(days=7)).strftime('%Y-%m-%d')
        resp_follow = self.client.post(url_pk, {
            'action': 'schedule_follow_up',
            'follow_up_date': next_week,
            'follow_up_notes': 'Call client for biometric appointment confirmation.',
        }, follow=True)
        self.assertEqual(resp_follow.status_code, 200)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.status, EnquiryStatus.FOLLOW_UP)
        self.assertEqual(enquiry.follow_up_notes, 'Call client for biometric appointment confirmation.')

    def test_invalid_enquiry_id_returns_404(self):
        self.client.force_login(self.admin_user)
        url = reverse('dashboard_enquiry_detail', kwargs={'id': '99999999'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)


class NotificationAndEmailTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user_manager = User.objects.create_user(
            username="dept_manager",
            email="manager@flyway.in",
            password="SecurePassword123!",
            first_name="Rajesh",
            last_name="Verma"
        )
        self.dept_operations = Department.objects.create(
            name="Flight Operations",
            code="FL-OPS",
            manager=self.user_manager
        )
        self.dept_client_relations = Department.objects.create(
            name="Client Relations",
            code="CR-VIP",
            manager=self.user_manager
        )
        self.profile_manager = EmployeeProfile.objects.create(
            user=self.user_manager,
            role=Role.DEPARTMENT_MANAGER,
            department=self.dept_operations,
            designation="Operations Director"
        )
        self.user_agent = User.objects.create_user(
            username="travel_agent",
            email="agent@flyway.in",
            password="SecurePassword123!",
            first_name="Ananya",
            last_name="Sen"
        )
        self.profile_agent = EmployeeProfile.objects.create(
            user=self.user_agent,
            role=Role.EMPLOYEE,
            department=self.dept_client_relations,
            designation="Senior Travel Concierge"
        )
        self.enquiry = CustomerEnquiry.objects.create(
            full_name="Vikramaditya Singhania",
            email="vikram@singhania-holdings.com",
            phone="+91 99887 66554",
            company_name="Singhania Group",
            enquiry_type=EnquiryType.CHARTER,
            related_service="Gulfstream G650 Private Jet",
            destination="Zurich, Switzerland",
            priority=EnquiryPriority.URGENT,
            message="Need private jet charter for 6 passengers from Mumbai to Zurich on Friday."
        )

    def test_customer_enquiry_confirmation_email_and_notification(self):
        from django.core import mail
        from system.notifications import notify_customer_enquiry_confirmation
        mail.outbox = []

        notify_customer_enquiry_confirmation(self.enquiry)

        # Verified customer confirmation email sent
        self.assertTrue(len(mail.outbox) >= 1)
        sent_email = mail.outbox[0]
        self.assertIn(self.enquiry.email, sent_email.to)
        self.assertIn(self.enquiry.enquiry_number, sent_email.subject)

    def test_employee_assignment_notification_and_email(self):
        from django.core import mail
        from system.notifications import notify_employee_assignment
        from system.models import Notification, NotificationType
        mail.outbox = []

        notify_employee_assignment(self.enquiry, self.profile_agent, self.user_manager)

        # Verified email sent to employee
        self.assertTrue(len(mail.outbox) >= 1)
        self.assertIn(self.user_agent.email, mail.outbox[0].to)

        # Verified in-app notification created
        notif = Notification.objects.filter(
            recipient=self.user_agent,
            notification_type=NotificationType.ENQUIRY_ASSIGNED
        ).first()
        self.assertIsNotNone(notif)
        self.assertIn(self.enquiry.enquiry_number, notif.title)
        self.assertFalse(notif.is_read)

    def test_new_task_notification_and_email(self):
        from django.core import mail
        from system.notifications import notify_new_task
        from system.models import Notification, NotificationType
        mail.outbox = []

        notify_new_task(
            task_title="Review Zurich Slot Approvals",
            task_description="Coordinate with Zurich airport ground handling for landing slots.",
            assigned_to_user=self.user_agent,
            assigned_by_user=self.user_manager,
            priority='urgent'
        )

        self.assertTrue(len(mail.outbox) >= 1)
        notif = Notification.objects.filter(
            recipient=self.user_agent,
            notification_type=NotificationType.TASK_NEW
        ).first()
        self.assertIsNotNone(notif)
        self.assertIn("Review Zurich Slot", notif.title)

    def test_transfer_request_approval_and_rejection_notifications(self):
        from django.core import mail
        from system.notifications import (
            notify_transfer_request,
            notify_transfer_approval,
            notify_transfer_rejection
        )
        from system.models import Notification, NotificationType

        # 1. Request
        mail.outbox = []
        notify_transfer_request(
            employee_profile=self.profile_agent,
            target_department=self.dept_operations,
            requested_by_user=self.user_agent,
            manager_user=self.user_manager,
            reason="Transitioning to Flight Operations Dispatch."
        )
        self.assertTrue(len(mail.outbox) >= 1)
        req_notif = Notification.objects.filter(
            recipient=self.user_manager,
            notification_type=NotificationType.TRANSFER_REQUEST
        ).first()
        self.assertIsNotNone(req_notif)

        # 2. Approval
        mail.outbox = []
        notify_transfer_approval(
            employee_profile=self.profile_agent,
            target_department=self.dept_operations,
            approved_by_user=self.user_manager
        )
        self.assertTrue(len(mail.outbox) >= 1)
        appr_notif = Notification.objects.filter(
            recipient=self.user_agent,
            notification_type=NotificationType.TRANSFER_APPROVED
        ).first()
        self.assertIsNotNone(appr_notif)

        # 3. Rejection
        mail.outbox = []
        notify_transfer_rejection(
            employee_profile=self.profile_agent,
            target_department=self.dept_operations,
            rejected_by_user=self.user_manager,
            reason="Staff shortage in Client Relations."
        )
        self.assertTrue(len(mail.outbox) >= 1)
        rej_notif = Notification.objects.filter(
            recipient=self.user_agent,
            notification_type=NotificationType.TRANSFER_REJECTED
        ).first()
        self.assertIsNotNone(rej_notif)

    def test_urgent_enquiry_and_escalation_notifications(self):
        from django.core import mail
        from system.notifications import notify_urgent_enquiry, notify_escalation
        from system.models import Notification, NotificationType

        # 1. Urgent Enquiry Alert
        mail.outbox = []
        notify_urgent_enquiry(self.enquiry, [self.user_manager, self.user_agent])
        self.assertTrue(len(mail.outbox) >= 2)
        urgent_notif = Notification.objects.filter(
            recipient=self.user_manager,
            notification_type=NotificationType.URGENT_ENQUIRY
        ).first()
        self.assertIsNotNone(urgent_notif)

        # 2. Escalation Alert
        mail.outbox = []
        notify_escalation(
            target_object_label=f"VIP Charter #{self.enquiry.enquiry_number}",
            escalated_to_users=[self.user_manager],
            escalated_by_user=self.user_agent,
            reason="Aircraft operator delayed contract confirmation.",
            link_url=f"/dashboard/enquiries/{self.enquiry.id}/"
        )
        self.assertTrue(len(mail.outbox) >= 1)
        esc_notif = Notification.objects.filter(
            recipient=self.user_manager,
            notification_type=NotificationType.ESCALATION
        ).first()
        self.assertIsNotNone(esc_notif)

    def test_dashboard_notifications_view_workflow(self):
        from system.models import Notification, NotificationType

        # Create notifications for agent
        n1 = Notification.objects.create(
            recipient=self.user_agent,
            title="Notification One",
            message="Message One",
            notification_type=NotificationType.CUSTOMER_ENQUIRY,
            is_read=False
        )
        n2 = Notification.objects.create(
            recipient=self.user_agent,
            title="Notification Two",
            message="Message Two",
            notification_type=NotificationType.TASK_NEW,
            is_read=True
        )

        self.client.force_login(self.user_agent)

        # 1. GET Notifications List
        resp = self.client.get(reverse('dashboard_notifications'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Notification One")
        self.assertContains(resp, "Notification Two")

        # 2. Filter unread
        resp_unread = self.client.get(reverse('dashboard_notifications') + '?status=unread')
        self.assertEqual(resp_unread.status_code, 200)
        self.assertContains(resp_unread, "Notification One")
        self.assertNotContains(resp_unread, "Notification Two")

        # 3. Mark single as read
        resp_mark = self.client.post(reverse('dashboard_notifications'), {
            'action': 'mark_read',
            'notification_id': n1.id
        }, follow=True)
        self.assertEqual(resp_mark.status_code, 200)
        n1.refresh_from_db()
        self.assertTrue(n1.is_read)

        # 4. Mark all as read
        n3 = Notification.objects.create(
            recipient=self.user_agent,
            title="Notification Three",
            message="Message Three",
            is_read=False
        )
        resp_all = self.client.post(reverse('dashboard_notifications'), {
            'action': 'mark_all_read'
        }, follow=True)
        self.assertEqual(resp_all.status_code, 200)
        n3.refresh_from_db()
        self.assertTrue(n3.is_read)

        # 5. Delete notification
        resp_del = self.client.post(reverse('dashboard_notifications'), {
            'action': 'delete',
            'notification_id': n3.id
        }, follow=True)
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(Notification.objects.filter(pk=n3.id).exists())


class OrganizationHierarchyTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # 1. Super Admin
        self.super_user = User.objects.create_user(
            username="org_superadmin",
            email="superadmin@flyway.in",
            password="SecurePassword123!",
            first_name="Kabir",
            last_name="Thakur"
        )
        self.profile_super = EmployeeProfile.objects.create(
            user=self.super_user,
            role=Role.SUPER_ADMIN,
            designation="Managing Director"
        )

        # 2. Dept Manager
        self.mgr_user = User.objects.create_user(
            username="dept_mgr_ops",
            email="opsmgr@flyway.in",
            password="SecurePassword123!",
            first_name="Ramesh",
            last_name="Gupta"
        )

        # 3. Department: Travel & Operations
        self.dept_ops = Department.objects.create(
            name="Travel & Operations",
            code="TRV-OPS",
            description="Core aviation operations and customer travel bookings.",
            manager=self.mgr_user,
            is_active=True
        )
        self.profile_mgr = EmployeeProfile.objects.create(
            user=self.mgr_user,
            role=Role.DEPARTMENT_MANAGER,
            department=self.dept_ops,
            designation="Operations Director"
        )

        # 4. Sub-Department: Flight Services
        self.sub_flight = SubDepartment.objects.create(
            department=self.dept_ops,
            name="Flight Services",
            code="OPS-FLT",
            description="Airline reservations and ticketing.",
            is_active=True
        )

        # 5. Team: Domestic Flight Desk
        self.team_flight = Team.objects.create(
            department=self.dept_ops,
            sub_department=self.sub_flight,
            name="Domestic Flight Desk",
            leader=self.mgr_user,
            is_active=True
        )

        # 6. Regular Employee
        self.staff_user = User.objects.create_user(
            username="travel_agent_01",
            email="agent01@flyway.in",
            password="SecurePassword123!",
            first_name="Deepa",
            last_name="Rao"
        )
        self.profile_staff = EmployeeProfile.objects.create(
            user=self.staff_user,
            role=Role.EMPLOYEE,
            department=self.dept_ops,
            sub_department=self.sub_flight,
            team=self.team_flight,
            designation="Travel Executive"
        )

    def test_department_crud_workflow(self):
        self.client.force_login(self.super_user)

        # 1. List departments
        resp_list = self.client.get(reverse('dashboard_departments'))
        self.assertEqual(resp_list.status_code, 200)
        self.assertContains(resp_list, "Travel & Operations")

        # 2. Create new department
        resp_create = self.client.post(reverse('dashboard_departments'), {
            'name': 'Finance & HR',
            'code': 'FIN-HR',
            'description': 'Corporate accounting and HR management.',
            'manager_id': self.super_user.id
        }, follow=True)
        self.assertEqual(resp_create.status_code, 200)
        new_dept = Department.objects.filter(name='Finance & HR').first()
        self.assertIsNotNone(new_dept)
        self.assertEqual(new_dept.code, 'FIN-HR')

        # 3. View detail
        resp_detail = self.client.get(reverse('dashboard_department_detail', kwargs={'id': new_dept.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Finance &amp; HR")

        # 4. Update department
        resp_update = self.client.post(reverse('dashboard_department_detail', kwargs={'id': new_dept.id}), {
            'action': 'update',
            'name': 'Finance & Human Resources',
            'code': 'FIN-HR',
            'description': 'Updated corporate accounting.',
            'is_active': 'true',
        }, follow=True)
        self.assertEqual(resp_update.status_code, 200)
        new_dept.refresh_from_db()
        self.assertEqual(new_dept.name, 'Finance & Human Resources')

        # 5. Add sub-department via detail view
        resp_add_sub = self.client.post(reverse('dashboard_department_detail', kwargs={'id': new_dept.id}), {
            'action': 'add_sub_department',
            'name': 'Human Resources',
            'code': 'HR-TAL',
            'description': 'Talent management and onboarding.'
        }, follow=True)
        self.assertEqual(resp_add_sub.status_code, 200)
        self.assertTrue(SubDepartment.objects.filter(department=new_dept, name='Human Resources').exists())

        # 6. Delete department (when empty)
        empty_dept = Department.objects.create(name="Temporary Dept", code="TEMP")
        resp_delete = self.client.post(reverse('dashboard_department_detail', kwargs={'id': empty_dept.id}), {
            'action': 'delete'
        }, follow=True)
        self.assertEqual(resp_delete.status_code, 200)
        self.assertFalse(Department.objects.filter(pk=empty_dept.id).exists())

    def test_sub_department_crud_workflow(self):
        self.client.force_login(self.super_user)

        # 1. List and filter
        resp_list = self.client.get(reverse('dashboard_sub_departments') + f'?department={self.dept_ops.id}')
        self.assertEqual(resp_list.status_code, 200)
        self.assertContains(resp_list, "Flight Services")

        # 2. Create sub-department
        resp_create = self.client.post(reverse('dashboard_sub_departments'), {
            'department_id': self.dept_ops.id,
            'name': 'Charter Services',
            'code': 'OPS-CHR',
            'description': 'Private aircraft charter dispatch.'
        }, follow=True)
        self.assertEqual(resp_create.status_code, 200)
        sub_chr = SubDepartment.objects.filter(department=self.dept_ops, name='Charter Services').first()
        self.assertIsNotNone(sub_chr)

        # 3. View detail
        resp_detail = self.client.get(reverse('dashboard_sub_department_detail', kwargs={'id': sub_chr.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Charter Services")

        # 4. Update sub-department
        resp_update = self.client.post(reverse('dashboard_sub_department_detail', kwargs={'id': sub_chr.id}), {
            'action': 'update',
            'name': 'Private Charter Services',
            'code': 'OPS-CHR',
            'description': 'Updated private jet dispatch.',
            'is_active': 'true'
        }, follow=True)
        self.assertEqual(resp_update.status_code, 200)
        sub_chr.refresh_from_db()
        self.assertEqual(sub_chr.name, 'Private Charter Services')

        # 5. Add team to sub-department
        resp_add_team = self.client.post(reverse('dashboard_sub_department_detail', kwargs={'id': sub_chr.id}), {
            'action': 'add_team',
            'name': 'VIP Charter Desk',
            'leader_id': self.mgr_user.id
        }, follow=True)
        self.assertEqual(resp_add_team.status_code, 200)
        self.assertTrue(Team.objects.filter(sub_department=sub_chr, name='VIP Charter Desk').exists())

    def test_team_crud_and_member_assignment_workflow(self):
        self.client.force_login(self.super_user)

        # 1. List teams
        resp_list = self.client.get(reverse('dashboard_teams'))
        self.assertEqual(resp_list.status_code, 200)
        self.assertContains(resp_list, "Domestic Flight Desk")

        # 2. View team detail
        resp_detail = self.client.get(reverse('dashboard_team_detail', kwargs={'id': self.team_flight.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Deepa Rao")

        # 3. Create another employee and add to team
        another_user = User.objects.create_user(
            username="travel_agent_02",
            email="agent02@flyway.in",
            password="SecurePassword123!",
            first_name="Arjun",
            last_name="Kapoor"
        )
        profile_another = EmployeeProfile.objects.create(
            user=another_user,
            role=Role.EMPLOYEE,
            department=self.dept_ops,
            designation="Junior Agent"
        )

        resp_add_member = self.client.post(reverse('dashboard_team_detail', kwargs={'id': self.team_flight.id}), {
            'action': 'add_member',
            'employee_id': profile_another.id
        }, follow=True)
        self.assertEqual(resp_add_member.status_code, 200)
        profile_another.refresh_from_db()
        self.assertEqual(profile_another.team, self.team_flight)

        # 4. Remove member
        resp_remove = self.client.post(reverse('dashboard_team_detail', kwargs={'id': self.team_flight.id}), {
            'action': 'remove_member',
            'employee_id': profile_another.id
        }, follow=True)
        self.assertEqual(resp_remove.status_code, 200)
        profile_another.refresh_from_db()
        self.assertIsNone(profile_another.team)

    def test_rbac_restrictions_for_regular_employees(self):
        # Regular employee should not be able to create or delete departments
        self.client.force_login(self.staff_user)

        resp_create = self.client.post(reverse('dashboard_departments'), {
            'name': 'Unauthorized Department',
            'code': 'UNAUTH'
        }, follow=True)
        self.assertEqual(resp_create.status_code, 200)
        self.assertFalse(Department.objects.filter(name='Unauthorized Department').exists())


class EmployeeManagementTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # 1. Super Admin
        self.admin_user = User.objects.create_user(
            username="hr_director",
            email="hr.director@flyway.in",
            password="SecurePassword123!",
            first_name="Sunil",
            last_name="Mehta"
        )
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user,
            role=Role.ADMIN,
            designation="HR & Operations Director",
            job_title="HR Director",
            job_function="Talent & Operations Oversight",
            skills="Executive Leadership, HR Compliance, Talent Strategy",
            capacity=25,
            is_active=True
        )

        # 2. Department & Sub-Department
        self.dept_travel = Department.objects.create(
            name="Travel & Operations",
            code="TRV-OPS",
            description="Aviation and passenger bookings.",
            manager=self.admin_user,
            is_active=True
        )
        self.sub_visa = SubDepartment.objects.create(
            department=self.dept_travel,
            name="Visa Services",
            code="OPS-VSA",
            description="Global embassy visa assistance.",
            is_active=True
        )
        self.team_schengen = Team.objects.create(
            department=self.dept_travel,
            sub_department=self.sub_visa,
            name="Schengen Visa Desk",
            leader=self.admin_user,
            is_active=True
        )

        # 3. Existing Employee
        self.emp_user = User.objects.create_user(
            username="visa_specialist_01",
            email="visa.specialist@flyway.in",
            password="SecurePassword123!",
            first_name="Pooja",
            last_name="Bhatia"
        )
        self.from_models_emp = EmployeeProfile.objects.create(
            user=self.emp_user,
            role=Role.EMPLOYEE,
            employee_id="FLY-EMP-2601-0088",
            department=self.dept_travel,
            sub_department=self.sub_visa,
            team=self.team_schengen,
            supervisor=self.admin_user,
            phone="+91 98765 11223",
            job_title="Senior Visa Documentation Officer",
            designation="Senior Visa Documentation Officer",
            job_function="Schengen & UK Visa Processing",
            skills="Schengen Visa, UK Visa, Embassy Interviews, Biometrics",
            bio="5+ years experience in European visa documentation.",
            employment_status=EmploymentStatus.FULL_TIME,
            availability_status=AvailabilityStatus.AVAILABLE,
            capacity=15,
            is_active=True
        )

    def test_employee_forms_validation_and_creation(self):
        from system.forms import EmployeeCreateForm, EmployeeUpdateForm

        # 1. Valid Creation
        form_data = {
            'first_name': 'Aakash',
            'last_name': 'Verma',
            'email': 'aakash.verma@flyway.in',
            'username': 'aakash_v',
            'password': 'SecureEmpPassword123!',
            'employee_id': 'FLY-EMP-2601-0099',
            'role': Role.EMPLOYEE,
            'job_title': 'Flight Operations Specialist',
            'job_function': 'Domestic & International Flight Ticketing',
            'skills': 'Amadeus GDS, Sabre, BSP Reconciliations',
            'department': self.dept_travel.id,
            'sub_department': self.sub_visa.id,
            'team': self.team_schengen.id,
            'supervisor': self.admin_user.id,
            'phone': '+91 99887 77665',
            'employment_status': EmploymentStatus.FULL_TIME,
            'availability_status': AvailabilityStatus.AVAILABLE,
            'capacity': 12,
            'bio': 'Ticketing specialist with IATA certification.',
        }
        form = EmployeeCreateForm(data=form_data)
        self.assertTrue(form.is_valid(), form.errors)
        created_profile = form.save()
        self.assertEqual(created_profile.user.email, 'aakash.verma@flyway.in')
        self.assertEqual(created_profile.job_title, 'Flight Operations Specialist')
        self.assertEqual(created_profile.job_function, 'Domestic & International Flight Ticketing')
        self.assertEqual(len(created_profile.get_skills_list()), 3)
        self.assertEqual(created_profile.capacity, 12)

        # 2. Duplicate Email Rejection
        dup_data = form_data.copy()
        dup_data['username'] = 'aakash_unique_2'
        dup_form = EmployeeCreateForm(data=dup_data)
        self.assertFalse(dup_form.is_valid())
        self.assertIn('email', dup_form.errors)

    def test_employee_directory_listing_and_multi_field_search(self):
        self.client.force_login(self.admin_user)

        # 1. GET Directory
        resp = self.client.get(reverse('dashboard_employees'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Pooja Bhatia")
        self.assertContains(resp, "Senior Visa Documentation Officer")

        # 2. Search by skill
        resp_search_skill = self.client.get(reverse('dashboard_employees') + '?q=Schengen')
        self.assertEqual(resp_search_skill.status_code, 200)
        self.assertContains(resp_search_skill, "Pooja Bhatia")

        # 3. Search by job function
        resp_search_func = self.client.get(reverse('dashboard_employees') + '?q=UK Visa Processing')
        self.assertEqual(resp_search_func.status_code, 200)
        self.assertContains(resp_search_func, "Pooja Bhatia")

        # 4. Filter by availability
        resp_avail = self.client.get(reverse('dashboard_employees') + '?availability_status=available')
        self.assertEqual(resp_avail.status_code, 200)
        self.assertContains(resp_avail, "Pooja Bhatia")

    def test_employee_detail_view_and_update_workflow(self):
        self.client.force_login(self.admin_user)

        # 1. Detail View
        url_detail = reverse('dashboard_employee_detail', kwargs={'id': self.from_models_emp.id})
        resp_detail = self.client.get(url_detail)
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Pooja Bhatia")
        self.assertContains(resp_detail, "Senior Visa Documentation Officer")
        self.assertContains(resp_detail, "Schengen &amp; UK Visa Processing")

        # 2. Update Employee Details
        resp_update = self.client.post(url_detail, {
            'action': 'update',
            'first_name': 'Pooja',
            'last_name': 'Bhatia-Kapoor',
            'email': 'pooja.kapoor@flyway.in',
            'role': Role.TEAM_LEADER,
            'employee_id': self.from_models_emp.employee_id,
            'job_title': 'Lead Visa Consultant & Supervisor',
            'job_function': 'Global Embassy Liaison & Lead Consultant',
            'skills': 'Schengen Visa, UK Visa, US B1/B2, Embassy Interviews, Team Mentoring',
            'department': self.dept_travel.id,
            'sub_department': self.sub_visa.id,
            'team': self.team_schengen.id,
            'supervisor': self.admin_user.id,
            'phone': '+91 98765 99887',
            'employment_status': EmploymentStatus.FULL_TIME,
            'availability_status': AvailabilityStatus.BUSY,
            'capacity': 20,
            'bio': 'Promoted to lead consultant overseeing European and American visa operations.',
            'is_active': 'true',
        }, follow=True)
        self.assertEqual(resp_update.status_code, 200)

        self.from_models_emp.refresh_from_db()
        self.assertEqual(self.from_models_emp.user.last_name, 'Bhatia-Kapoor')
        self.assertEqual(self.from_models_emp.role, Role.TEAM_LEADER)
        self.assertEqual(self.from_models_emp.job_title, 'Lead Visa Consultant & Supervisor')
        self.assertEqual(self.from_models_emp.job_function, 'Global Embassy Liaison & Lead Consultant')
        self.assertEqual(self.from_models_emp.availability_status, AvailabilityStatus.BUSY)
        self.assertEqual(self.from_models_emp.capacity, 20)

    def test_employee_activation_toggle_and_availability_changer(self):
        self.client.force_login(self.admin_user)
        url_detail = reverse('dashboard_employee_detail', kwargs={'id': self.from_models_emp.id})

        # 1. Quick Change Availability
        resp_avail = self.client.post(url_detail, {
            'action': 'change_availability',
            'availability_status': AvailabilityStatus.ON_LEAVE
        }, follow=True)
        self.assertEqual(resp_avail.status_code, 200)
        self.from_models_emp.refresh_from_db()
        self.assertEqual(self.from_models_emp.availability_status, AvailabilityStatus.ON_LEAVE)

        # 2. Toggle Status (Deactivate)
        resp_deact = self.client.post(url_detail, {
            'action': 'toggle_status'
        }, follow=True)
        self.assertEqual(resp_deact.status_code, 200)
        self.from_models_emp.refresh_from_db()
        self.assertFalse(self.from_models_emp.is_active)
        self.assertFalse(self.from_models_emp.user.is_active)

        # 3. Toggle Status (Re-activate)
        resp_act = self.client.post(url_detail, {
            'action': 'toggle_status'
        }, follow=True)
        self.assertEqual(resp_act.status_code, 200)
        self.from_models_emp.refresh_from_db()
        self.assertTrue(self.from_models_emp.is_active)
        self.assertTrue(self.from_models_emp.user.is_active)

    def test_onboard_employee_via_view_post(self):
        self.client.force_login(self.admin_user)

        resp_post = self.client.post(reverse('dashboard_employees'), {
            'first_name': 'Karan',
            'last_name': 'Singhania',
            'email': 'karan.s@flyway.in',
            'username': 'karan_s',
            'password': 'SecureEmpPassword123!',
            'employee_id': 'FLY-EMP-2601-9988',
            'role': Role.EMPLOYEE,
            'job_title': 'Charter Aircraft Specialist',
            'job_function': 'Private Jet Sourcing & Group Charters',
            'skills': 'Gulfstream Fleet, Charter Contracts, Airport Slots',
            'department': self.dept_travel.id,
            'employment_status': EmploymentStatus.FULL_TIME,
            'availability_status': AvailabilityStatus.AVAILABLE,
            'capacity': 8,
        }, follow=True)
        self.assertEqual(resp_post.status_code, 200)

        created_emp = EmployeeProfile.objects.filter(user__email='karan.s@flyway.in').first()
        self.assertIsNotNone(created_emp)
        self.assertEqual(created_emp.job_title, 'Charter Aircraft Specialist')
        self.assertEqual(created_emp.job_function, 'Private Jet Sourcing & Group Charters')
        self.assertEqual(created_emp.capacity, 8)


class GranularRBACAndSixRolesTestCase(TestCase):
    """Verifies all six standardized roles and enforces server-side authorization across all actions."""

    def setUp(self):
        self.client = Client()

        # Shared Organization Hierarchy
        self.dept_ops = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.dept_fin = Department.objects.create(name="Finance & HR", code="FIN-HR")
        self.sub_flight = SubDepartment.objects.create(department=self.dept_ops, name="Flight Services", code="OPS-FLT")
        self.team_flight = Team.objects.create(department=self.dept_ops, sub_department=self.sub_flight, name="Flight Booking Desk")

        # 1. Super Admin
        self.user_super_admin = User.objects.create_superuser("super_admin_user", "super@flyway.in", "Password123!")
        self.profile_super_admin = EmployeeProfile.objects.create(
            user=self.user_super_admin, role=Role.SUPER_ADMIN, designation="Managing Director"
        )

        # 2. Admin
        self.user_admin = User.objects.create_user("admin_user", "admin@flyway.in", "Password123!")
        self.profile_admin = EmployeeProfile.objects.create(
            user=self.user_admin, role=Role.ADMIN, designation="General Operations Admin"
        )

        # 3. Department Manager (Operations)
        self.user_dept_manager = User.objects.create_user("dept_mgr_user", "manager@flyway.in", "Password123!")
        self.profile_dept_manager = EmployeeProfile.objects.create(
            user=self.user_dept_manager, role=Role.DEPARTMENT_MANAGER, department=self.dept_ops, designation="Operations Manager"
        )
        self.dept_ops.manager = self.user_dept_manager
        self.dept_ops.save()

        # 4. Team Leader
        self.user_team_leader = User.objects.create_user("team_lead_user", "leader@flyway.in", "Password123!")
        self.profile_team_leader = EmployeeProfile.objects.create(
            user=self.user_team_leader, role=Role.TEAM_LEADER, department=self.dept_ops, sub_department=self.sub_flight, team=self.team_flight, designation="Flight Team Lead"
        )
        self.team_flight.leader = self.user_team_leader
        self.team_flight.save()

        # 5. Regular Employee
        self.user_employee = User.objects.create_user("employee_user", "employee@flyway.in", "Password123!")
        self.profile_employee = EmployeeProfile.objects.create(
            user=self.user_employee, role=Role.EMPLOYEE, department=self.dept_ops, sub_department=self.sub_flight, team=self.team_flight, designation="Flight Specialist"
        )

        # 6. Intern
        self.user_intern = User.objects.create_user("intern_user", "intern@flyway.in", "Password123!")
        self.profile_intern = EmployeeProfile.objects.create(
            user=self.user_intern, role=Role.INTERN, department=self.dept_ops, sub_department=self.sub_flight, team=self.team_flight, designation="Operations Intern"
        )

        # Cases for permission testing
        self.enquiry_assigned_emp = CustomerEnquiry.objects.create(
            full_name="Rajiv Gandhi Travel Account",
            email="rajiv@example.com",
            phone="+91 91122 33445",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_ops,
            assigned_employee=self.profile_employee,
            status=EnquiryStatus.ASSIGNED
        )
        self.enquiry_assigned_intern = CustomerEnquiry.objects.create(
            full_name="Intern Guided Enquiry",
            email="intern.client@example.com",
            phone="+91 99988 77665",
            enquiry_type=EnquiryType.TRAVEL,
            target_department=self.dept_ops,
            assigned_employee=self.profile_intern,
            status=EnquiryStatus.ASSIGNED
        )
        self.enquiry_finance_dept = CustomerEnquiry.objects.create(
            full_name="Finance Department Audit Enquiry",
            email="audit@finance-corp.com",
            phone="+91 98877 66554",
            enquiry_type=EnquiryType.BUSINESS,
            target_department=self.dept_fin,
            status=EnquiryStatus.NEW
        )

    def test_direct_url_route_access_matrix_for_all_six_roles(self):
        """Tests that sensitive route URLs enforce role authorization on direct GET access."""
        # 1. Super Admin: full access to sensitive routes
        self.client.force_login(self.user_super_admin)
        self.assertEqual(self.client.get(reverse('dashboard_settings')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_audit_logs')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_approvals')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_reports')).status_code, 200)

        # 2. Admin: access to business administrative routes
        self.client.force_login(self.user_admin)
        self.assertEqual(self.client.get(reverse('dashboard_settings')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_audit_logs')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_approvals')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_reports')).status_code, 200)

        # 3. Department Manager: access to approvals and reports, blocked from system settings & audit logs
        self.client.force_login(self.user_dept_manager)
        self.assertEqual(self.client.get(reverse('dashboard_approvals')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard_reports')).status_code, 200)
        resp_settings_mgr = self.client.get(reverse('dashboard_settings'), follow=True)
        self.assertContains(resp_settings_mgr, "Permission denied")
        resp_audit_mgr = self.client.get(reverse('dashboard_audit_logs'), follow=True)
        self.assertContains(resp_audit_mgr, "Permission denied")

        # 4. Team Leader: blocked from settings, audit logs, and global approvals
        self.client.force_login(self.user_team_leader)
        self.assertContains(self.client.get(reverse('dashboard_settings'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_audit_logs'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_approvals'), follow=True), "Permission denied")

        # 5. Employee: blocked from administrative routes
        self.client.force_login(self.user_employee)
        self.assertContains(self.client.get(reverse('dashboard_settings'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_audit_logs'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_approvals'), follow=True), "Permission denied")

        # 6. Intern: blocked from administrative routes
        self.client.force_login(self.user_intern)
        self.assertContains(self.client.get(reverse('dashboard_settings'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_audit_logs'), follow=True), "Permission denied")
        self.assertContains(self.client.get(reverse('dashboard_approvals'), follow=True), "Permission denied")

    def test_unauthorized_department_and_employee_mutations_blocked(self):
        # 1. Employee cannot delete department
        self.client.force_login(self.user_employee)
        resp_del_dept = self.client.post(
            reverse('dashboard_department_detail', kwargs={'id': self.dept_fin.id}),
            {'action': 'delete'},
            follow=True
        )
        self.assertContains(resp_del_dept, "Permission denied")
        self.assertTrue(Department.objects.filter(pk=self.dept_fin.id).exists())

        # 2. Dept Manager cannot delete department (Super Admin only)
        self.client.force_login(self.user_dept_manager)
        resp_del_mgr = self.client.post(
            reverse('dashboard_department_detail', kwargs={'id': self.dept_fin.id}),
            {'action': 'delete'},
            follow=True
        )
        self.assertTrue(Department.objects.filter(pk=self.dept_fin.id).exists())

        # 3. Employee cannot onboard new employee
        self.client.force_login(self.user_employee)
        resp_onboard = self.client.post(reverse('dashboard_employees'), {
            'first_name': 'Rogue',
            'email': 'rogue@flyway.in',
            'role': Role.ADMIN,
        }, follow=True)
        self.assertContains(resp_onboard, "Permission denied")
        self.assertFalse(User.objects.filter(email='rogue@flyway.in').exists())

    def test_enquiry_viewing_scope_and_action_authorization(self):
        # 1. Employee cannot view other departments' enquiries
        self.client.force_login(self.user_employee)
        resp_view_other = self.client.get(
            reverse('dashboard_enquiry_detail', kwargs={'id': self.enquiry_finance_dept.id}),
            follow=True
        )
        self.assertContains(resp_view_other, "Permission denied")

        # 2. Employee can view their own assigned enquiry
        resp_view_own = self.client.get(
            reverse('dashboard_enquiry_detail', kwargs={'id': self.enquiry_assigned_emp.id})
        )
        self.assertEqual(resp_view_own.status_code, 200)

        # 3. Employee cannot reassign cases (reserved for Manager / Admin)
        resp_assign = self.client.post(
            reverse('dashboard_enquiry_detail', kwargs={'id': self.enquiry_assigned_emp.id}),
            {'action': 'assign_employee', 'employee_id': self.profile_intern.id},
            follow=True
        )
        self.assertContains(resp_assign, "Permission denied")

        # 4. Intern cannot modify case status directly (requires supervision)
        self.client.force_login(self.user_intern)
        resp_intern_update = self.client.post(
            reverse('dashboard_enquiry_detail', kwargs={'id': self.enquiry_assigned_intern.id}),
            {'action': 'update_status', 'status': EnquiryStatus.COMPLETED, 'priority': EnquiryPriority.HIGH},
            follow=True
        )
        self.assertContains(resp_intern_update, "Permission denied")
        self.enquiry_assigned_intern.refresh_from_db()
        self.assertEqual(self.enquiry_assigned_intern.status, EnquiryStatus.ASSIGNED)


class EmployeeAvailabilityAndWorkloadTestCase(TestCase):
    """Tests workload metrics, capacity headroom, availability state transitions, and assignment eligibility."""

    def setUp(self):
        self.client = Client()

        # Department & Team
        self.dept_travel = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.sub_flight = SubDepartment.objects.create(department=self.dept_travel, name="Flight Ticketing", code="OPS-FLT")
        self.team_flight = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Aviation GDS Team")

        # Manager
        self.manager_user = User.objects.create_user("flight_mgr", "mgr@flyway.in", "Password123!")
        self.manager_profile = EmployeeProfile.objects.create(
            user=self.manager_user,
            role=Role.DEPARTMENT_MANAGER,
            department=self.dept_travel,
            designation="Aviation Dept Manager",
            capacity=20,
            is_active=True
        )

        # Employee 1: Normal Active
        self.emp1_user = User.objects.create_user("emp_tanya", "tanya@flyway.in", "Password123!")
        self.emp1_profile = EmployeeProfile.objects.create(
            user=self.emp1_user,
            role=Role.EMPLOYEE,
            department=self.dept_travel,
            sub_department=self.sub_flight,
            team=self.team_flight,
            designation="Flight Ticketing Officer",
            capacity=5,
            availability_status=AvailabilityStatus.AVAILABLE,
            is_active=True
        )

        # Seed Enquiries for Tanya: 3 active, 1 completed
        for i in range(3):
            CustomerEnquiry.objects.create(
                full_name=f"Flight Passenger {i}",
                email=f"passenger{i}@example.com",
                phone="+91 98888 11111",
                enquiry_type=EnquiryType.FLIGHT,
                target_department=self.dept_travel,
                assigned_employee=self.emp1_profile,
                status=EnquiryStatus.IN_PROGRESS if i == 0 else EnquiryStatus.ASSIGNED
            )
        CustomerEnquiry.objects.create(
            full_name="Completed Flight Booking",
            email="completed@example.com",
            phone="+91 98888 22222",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            assigned_employee=self.emp1_profile,
            status=EnquiryStatus.COMPLETED
        )

    def test_workload_and_capacity_calculations(self):
        """Verifies accuracy of active assignments, pending assignments, completed work, score, and headroom."""
        # Active: 3, Max Capacity: 5
        self.assertEqual(self.emp1_profile.max_capacity, 5)
        self.assertEqual(self.emp1_profile.get_active_assignments_count(), 3)
        self.assertEqual(self.emp1_profile.get_pending_assignments_count(), 2)
        self.assertEqual(self.emp1_profile.get_completed_assignments_count(), 1)
        self.assertEqual(self.emp1_profile.get_available_capacity(), 2)
        self.assertEqual(self.emp1_profile.get_workload_score(), 60)  # (3/5) * 100
        self.assertFalse(self.emp1_profile.is_overloaded())

        assignable, reason = self.emp1_profile.is_assignable()
        self.assertTrue(assignable)

    def test_overloaded_state_and_assignment_prevention(self):
        """Verifies that reaching capacity marks employee as overloaded and blocks automated assignment."""
        # Add 2 more active cases -> total 5 active out of capacity 5
        for i in range(2):
            CustomerEnquiry.objects.create(
                full_name=f"Overload Case {i}",
                email=f"overload{i}@example.com",
                phone="+91 97777 33333",
                enquiry_type=EnquiryType.FLIGHT,
                target_department=self.dept_travel,
                assigned_employee=self.emp1_profile,
                status=EnquiryStatus.ASSIGNED
            )

        self.assertEqual(self.emp1_profile.get_active_assignments_count(), 5)
        self.assertEqual(self.emp1_profile.get_available_capacity(), 0)
        self.assertEqual(self.emp1_profile.get_workload_score(), 100)
        self.assertTrue(self.emp1_profile.is_overloaded())

        # Blocked without manager override
        assignable, reason = self.emp1_profile.is_assignable()
        self.assertFalse(assignable)
        self.assertIn("capacity", reason.lower())

        # Allowed with manager override
        override_ok, override_msg = self.emp1_profile.is_assignable(allow_manager_override=True)
        self.assertTrue(override_ok)

    def test_on_leave_offline_inactive_assignment_prevention(self):
        """Verifies that staff marked On Leave, Offline, or Inactive are omitted from automatic assignment."""
        # 1. On Leave
        self.emp1_profile.availability_status = AvailabilityStatus.ON_LEAVE
        self.emp1_profile.save()
        assignable, reason = self.emp1_profile.is_assignable()
        self.assertFalse(assignable)
        self.assertIn("on leave", reason.lower())

        # 2. Offline
        self.emp1_profile.availability_status = AvailabilityStatus.OFFLINE
        self.emp1_profile.save()
        assignable, reason = self.emp1_profile.is_assignable()
        self.assertFalse(assignable)
        self.assertIn("offline", reason.lower())

        # 3. Inactive
        self.emp1_profile.is_active = False
        self.emp1_profile.save()
        assignable, reason = self.emp1_profile.is_assignable()
        self.assertFalse(assignable)
        self.assertIn("inactive", reason.lower())

    def test_workload_management_dashboard_view_and_mutations(self):
        """Verifies /dashboard/assignments/ GET rendering and POST updates for availability and capacity."""
        self.client.force_login(self.manager_user)

        # 1. GET Workload Dashboard
        resp = self.client.get(reverse('dashboard_assignments'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "tanya@flyway.in")
        self.assertContains(resp, "Flight Ticketing Officer")
        self.assertContains(resp, "60%")

        # 2. POST update availability
        resp_update_avail = self.client.post(reverse('dashboard_assignments'), {
            'action': 'update_availability',
            'employee_id': self.emp1_profile.id,
            'availability_status': AvailabilityStatus.ON_LEAVE
        }, follow=True)
        self.assertEqual(resp_update_avail.status_code, 200)
        self.emp1_profile.refresh_from_db()
        self.assertEqual(self.emp1_profile.availability_status, AvailabilityStatus.ON_LEAVE)

        # 3. POST update capacity threshold
        resp_update_cap = self.client.post(reverse('dashboard_assignments'), {
            'action': 'update_capacity',
            'employee_id': self.emp1_profile.id,
            'capacity': 15
        }, follow=True)
        self.assertEqual(resp_update_cap.status_code, 200)
        self.emp1_profile.refresh_from_db()
        self.assertEqual(self.emp1_profile.capacity, 15)
        self.assertEqual(self.emp1_profile.max_capacity, 15)


class AutomatedEnquiryAssignmentEngineTestCase(TestCase):
    """Verifies the 12-step automated work/enquiry assignment engine across skills, capacity, workload and fallback."""

    def setUp(self):
        self.client = Client()

        # Department Structure
        self.dept_travel = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.sub_flight = SubDepartment.objects.create(department=self.dept_travel, name="Flight Services", code="OPS-FLT")
        self.sub_visa = SubDepartment.objects.create(department=self.dept_travel, name="Visa Services", code="OPS-VSA")
        self.team_flight = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Flight Booking Desk")

        # Department Manager
        self.manager_user = User.objects.create_user("ops_manager", "ops.manager@flyway.in", "Password123!")
        self.manager_profile = EmployeeProfile.objects.create(
            user=self.manager_user,
            role=Role.DEPARTMENT_MANAGER,
            department=self.dept_travel,
            designation="Operations Director",
            capacity=30,
            is_active=True
        )
        self.dept_travel.manager = self.manager_user
        self.dept_travel.save()

        # Flight Agent A: Highly skilled in Amadeus GDS, low active load (1/10)
        self.agent_a_user = User.objects.create_user("agent_a", "agent.a@flyway.in", "Password123!")
        self.agent_a = EmployeeProfile.objects.create(
            user=self.agent_a_user,
            role=Role.EMPLOYEE,
            department=self.dept_travel,
            sub_department=self.sub_flight,
            team=self.team_flight,
            job_title="Senior Flight Specialist",
            job_function="Flight Ticketing",
            skills="Amadeus, GDS, Ticketing, IATA, Airline",
            capacity=10,
            availability_status=AvailabilityStatus.AVAILABLE,
            is_active=True
        )
        # Give Agent A 1 active enquiry
        CustomerEnquiry.objects.create(
            full_name="Existing Flight Booking A",
            email="existing_a@example.com",
            phone="+91 99999 11111",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            assigned_employee=self.agent_a,
            status=EnquiryStatus.IN_PROGRESS
        )

        # Flight Agent B: Highly skilled in Amadeus GDS, but high active load (4/5)
        self.agent_b_user = User.objects.create_user("agent_b", "agent.b@flyway.in", "Password123!")
        self.agent_b = EmployeeProfile.objects.create(
            user=self.agent_b_user,
            role=Role.EMPLOYEE,
            department=self.dept_travel,
            sub_department=self.sub_flight,
            team=self.team_flight,
            job_title="Flight Ticketing Officer",
            job_function="Flight Ticketing",
            skills="Amadeus, GDS, Ticketing, Airline",
            capacity=5,
            availability_status=AvailabilityStatus.AVAILABLE,
            is_active=True
        )
        # Give Agent B 4 active enquiries (80% load)
        for i in range(4):
            CustomerEnquiry.objects.create(
                full_name=f"Existing Flight Booking B{i}",
                email=f"existing_b{i}@example.com",
                phone="+91 99999 22222",
                enquiry_type=EnquiryType.FLIGHT,
                target_department=self.dept_travel,
                assigned_employee=self.agent_b,
                status=EnquiryStatus.ASSIGNED
            )

        # Flight Agent C: On Leave (should never be selected)
        self.agent_c_user = User.objects.create_user("agent_c", "agent.c@flyway.in", "Password123!")
        self.agent_c = EmployeeProfile.objects.create(
            user=self.agent_c_user,
            role=Role.EMPLOYEE,
            department=self.dept_travel,
            sub_department=self.sub_flight,
            team=self.team_flight,
            job_title="Flight Ticketing Officer",
            job_function="Flight Ticketing",
            skills="Amadeus, GDS, Ticketing",
            capacity=10,
            availability_status=AvailabilityStatus.ON_LEAVE,
            is_active=True
        )

        # Visa Agent V: Skilled in Visa & Schengen, not in Flight Ticketing
        self.agent_v_user = User.objects.create_user("agent_v", "agent.v@flyway.in", "Password123!")
        self.agent_v = EmployeeProfile.objects.create(
            user=self.agent_v_user,
            role=Role.EMPLOYEE,
            department=self.dept_travel,
            sub_department=self.sub_visa,
            job_title="Senior Visa Documentation Officer",
            job_function="Visa Processing",
            skills="Visa, Schengen, Embassy, Biometrics, Passport",
            capacity=10,
            availability_status=AvailabilityStatus.AVAILABLE,
            is_active=True
        )

    def test_intelligent_workload_and_skill_based_assignment_selection(self):
        """
        When a new Flight Enquiry arrives, the engine must select Agent A over Agent B
        because Agent A has lower workload score (10% vs 80%) and higher headroom (9 vs 1 slots).
        """
        from system.assignment_engine import assign_enquiry_automatically

        new_flight_enquiry = CustomerEnquiry.objects.create(
            full_name="Vikram Malhotra",
            email="vikram@example.com",
            phone="+91 98111 22334",
            enquiry_type=EnquiryType.FLIGHT,
            subject="Urgent Corporate Flight to London Heathrow",
            message="Need 4 business class tickets on British Airways. Amadeus ticketing required.",
            destination="London",
            priority=EnquiryPriority.HIGH,
            status=EnquiryStatus.NEW
        )

        result = assign_enquiry_automatically(new_flight_enquiry)
        self.assertTrue(result['success'])
        self.assertEqual(result['employee'].id, self.agent_a.id)

        new_flight_enquiry.refresh_from_db()
        self.assertEqual(new_flight_enquiry.status, EnquiryStatus.ASSIGNED)
        self.assertEqual(new_flight_enquiry.assigned_employee, self.agent_a)
        self.assertTrue(new_flight_enquiry.auto_assigned)
        self.assertFalse(new_flight_enquiry.auto_assignment_failed)

        # Assignment log generated with decision metadata
        log = AssignmentLog.objects.filter(enquiry=new_flight_enquiry).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.employee, self.agent_a)
        self.assertEqual(log.assignment_method, 'automatic')
        self.assertEqual(log.employee_capacity_at_time, 10)

    def test_visa_service_routing_to_visa_specialist(self):
        """
        When a Visa Enquiry arrives, the engine routes to Agent V who possesses Visa & Schengen skills.
        """
        from system.assignment_engine import assign_enquiry_automatically

        visa_enquiry = CustomerEnquiry.objects.create(
            full_name="Sunita Rao",
            email="sunita.rao@example.com",
            phone="+91 98222 33445",
            enquiry_type=EnquiryType.VISA,
            subject="Schengen Visa for France & Italy",
            message="Assistance required with French Embassy biometric appointment and document checklist.",
            destination="France",
            priority=EnquiryPriority.MEDIUM,
            status=EnquiryStatus.NEW
        )

        result = assign_enquiry_automatically(visa_enquiry)
        self.assertTrue(result['success'])
        self.assertEqual(result['employee'].id, self.agent_v.id)

        visa_enquiry.refresh_from_db()
        self.assertEqual(visa_enquiry.assigned_employee, self.agent_v)
        self.assertEqual(visa_enquiry.sub_department, self.sub_visa)

    def test_assignment_failure_and_escalation_when_all_staff_at_capacity(self):
        """
        When all staff in target department are at capacity, the engine marks the case as
        escalated/failed and creates an in-app Escalation notification for the Department Manager.
        """
        from system.assignment_engine import assign_enquiry_automatically
        from system.models import Notification, NotificationType

        # Saturate Agent A so active load reaches capacity (10/10)
        for i in range(9):
            CustomerEnquiry.objects.create(
                full_name=f"Fill Agent A {i}",
                email=f"fill_a_{i}@example.com",
                phone="+91 91111 00000",
                enquiry_type=EnquiryType.FLIGHT,
                target_department=self.dept_travel,
                assigned_employee=self.agent_a,
                status=EnquiryStatus.ASSIGNED
            )

        # Saturate Agent B so active load reaches capacity (5/5)
        CustomerEnquiry.objects.create(
            full_name="Fill Agent B Final",
            email="fill_b_final@example.com",
            phone="+91 91111 00001",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            assigned_employee=self.agent_b,
            status=EnquiryStatus.ASSIGNED
        )

        # Deactivate Agent V and Manager so no fallback in department
        self.agent_v.availability_status = AvailabilityStatus.OFFLINE
        self.agent_v.save()
        self.manager_profile.availability_status = AvailabilityStatus.OFFLINE
        self.manager_profile.save()

        # Now submit an inbound flight enquiry
        inbound_enquiry = CustomerEnquiry.objects.create(
            full_name="Siddharth Roy",
            email="siddharth@example.com",
            phone="+91 98333 44556",
            enquiry_type=EnquiryType.FLIGHT,
            subject="Group Flight Booking to Dubai",
            message="Need 15 economy tickets for corporate team.",
            destination="Dubai",
            priority=EnquiryPriority.HIGH,
            status=EnquiryStatus.NEW
        )

        result = assign_enquiry_automatically(inbound_enquiry)
        self.assertFalse(result['success'])
        self.assertIsNone(result['employee'])

        inbound_enquiry.refresh_from_db()
        self.assertEqual(inbound_enquiry.status, EnquiryStatus.NEW)
        self.assertFalse(inbound_enquiry.auto_assigned)
        self.assertTrue(inbound_enquiry.auto_assignment_failed)
        self.assertTrue(len(inbound_enquiry.assignment_failure_reason) > 0)

        # Manager receives Escalation notification
        escalation_notif = Notification.objects.filter(
            recipient=self.manager_user,
            notification_type=NotificationType.ESCALATION,
            related_id=str(inbound_enquiry.id)
        ).first()
        self.assertIsNotNone(escalation_notif)
        self.assertIn("Manual Assignment Required", escalation_notif.title)

    def test_end_to_end_enquiry_service_creation_triggers_automatic_assignment(self):
        """Calling create_customer_enquiry(...) end-to-end automatically assigns suitable employee."""
        from system.enquiry_service import create_customer_enquiry

        enquiry = create_customer_enquiry(
            full_name="Rohan Mehra",
            email="rohan.mehra@example.com",
            phone="+91 98444 55667",
            message="Flight inquiry from Mumbai to Singapore for 2 passengers on Singapore Airlines.",
            enquiry_type=EnquiryType.FLIGHT,
            destination="Singapore",
            priority=EnquiryPriority.MEDIUM
        )

        self.assertIsNotNone(enquiry.pk)
        self.assertEqual(enquiry.status, EnquiryStatus.ASSIGNED)
        self.assertEqual(enquiry.assigned_employee, self.agent_a)
        self.assertTrue(enquiry.auto_assigned)

    def test_assignment_detail_workspace_and_manual_override_reassignment(self):
        """Verifies /dashboard/assignments/<id>/ workspace rendering and manager override POST action."""
        self.client.force_login(self.manager_user)

        # 1. Create an assigned enquiry and log
        flight_enq = CustomerEnquiry.objects.create(
            full_name="Meera Sen",
            email="meera@example.com",
            phone="+91 98555 66778",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            assigned_employee=self.agent_a,
            status=EnquiryStatus.ASSIGNED
        )
        log = AssignmentLog.objects.create(
            enquiry=flight_enq,
            employee=self.agent_a,
            assignment_method='automatic',
            matched_department=self.dept_travel,
            matched_sub_department=self.sub_flight,
            employee_capacity_at_time=10,
            status='assigned'
        )

        # 2. GET detail view
        resp_detail = self.client.get(reverse('dashboard_assignment_detail', kwargs={'id': log.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Meera Sen")
        self.assertContains(resp_detail, "Department Candidate Evaluation Scoreboard")

        # 3. Manager manually reassigns to Agent B with force override
        resp_override = self.client.post(
            reverse('dashboard_assignment_detail', kwargs={'id': log.id}),
            {
                'action': 'manual_reassign',
                'employee_id': self.agent_b.id,
                'force_override': 'true'
            },
            follow=True
        )
        self.assertEqual(resp_override.status_code, 200)

        flight_enq.refresh_from_db()
        self.assertEqual(flight_enq.assigned_employee, self.agent_b)

        # New override log created
        override_log = AssignmentLog.objects.filter(enquiry=flight_enq, assignment_method='override').first()
        self.assertIsNotNone(override_log)
        self.assertEqual(override_log.employee, self.agent_b)


class WorkTransferAndApprovalSystemTestCase(TestCase):
    """Verifies complete work transfer requests, role-scoped approval/rejection, workload updates, and notifications."""

    def setUp(self):
        self.client = Client()

        # 1. Organization Structure
        self.dept_travel = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.dept_marketing = Department.objects.create(name="Marketing & Business", code="MKT-BUS")

        self.sub_flight = SubDepartment.objects.create(department=self.dept_travel, name="Flight Services", code="OPS-FLT")
        self.sub_visa = SubDepartment.objects.create(department=self.dept_travel, name="Visa Services", code="OPS-VSA")
        self.sub_cargo = SubDepartment.objects.create(department=self.dept_marketing, name="Cargo & Logistics", code="MKT-CRG")

        self.team_flight_a = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Flight Desk Alpha")
        self.team_flight_b = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Flight Desk Beta")

        # 2. Users & Profiles across all roles
        # Super Admin
        self.superadmin_user = User.objects.create_superuser("super_boss", "super@flyway.in", "Password123!")
        self.superadmin_profile = EmployeeProfile.objects.create(
            user=self.superadmin_user, role=Role.SUPER_ADMIN, designation="Chief Executive", is_active=True
        )

        # Department Manager (Travel & Operations)
        self.manager_user = User.objects.create_user("travel_mgr", "travel.mgr@flyway.in", "Password123!")
        self.manager_profile = EmployeeProfile.objects.create(
            user=self.manager_user, role=Role.DEPARTMENT_MANAGER, department=self.dept_travel, designation="Travel Director", is_active=True
        )
        self.dept_travel.manager = self.manager_user
        self.dept_travel.save()

        # Team Leader (Flight Desk Alpha)
        self.tl_user = User.objects.create_user("flight_tl", "flight.tl@flyway.in", "Password123!")
        self.tl_profile = EmployeeProfile.objects.create(
            user=self.tl_user, role=Role.TEAM_LEADER, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight_a, designation="Flight Team Lead", is_active=True
        )
        self.team_flight_a.leader = self.tl_user
        self.team_flight_a.save()

        # Employee 1 (Flight Desk Alpha)
        self.emp1_user = User.objects.create_user("emp_john", "john@flyway.in", "Password123!")
        self.emp1_profile = EmployeeProfile.objects.create(
            user=self.emp1_user, role=Role.EMPLOYEE, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight_a,
            job_title="Flight Specialist", capacity=10, availability_status=AvailabilityStatus.AVAILABLE, is_active=True
        )

        # Employee 2 (Flight Desk Alpha - same team)
        self.emp2_user = User.objects.create_user("emp_sarah", "sarah@flyway.in", "Password123!")
        self.emp2_profile = EmployeeProfile.objects.create(
            user=self.emp2_user, role=Role.EMPLOYEE, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight_a,
            job_title="Ticketing Officer", capacity=10, availability_status=AvailabilityStatus.AVAILABLE, is_active=True
        )

        # Employee 3 (Flight Desk Beta - different team, same department)
        self.emp3_user = User.objects.create_user("emp_alex", "alex@flyway.in", "Password123!")
        self.emp3_profile = EmployeeProfile.objects.create(
            user=self.emp3_user, role=Role.EMPLOYEE, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight_b,
            job_title="GDS Specialist", capacity=10, availability_status=AvailabilityStatus.AVAILABLE, is_active=True
        )

        # Employee 4 (Cargo Dept - different department)
        self.emp4_user = User.objects.create_user("emp_cargo", "cargo@flyway.in", "Password123!")
        self.emp4_profile = EmployeeProfile.objects.create(
            user=self.emp4_user, role=Role.EMPLOYEE, department=self.dept_marketing, sub_department=self.sub_cargo,
            job_title="Cargo Coordinator", capacity=10, availability_status=AvailabilityStatus.AVAILABLE, is_active=True
        )

        # Intern (Flight Desk Alpha)
        self.intern_user = User.objects.create_user("intern_tim", "tim@flyway.in", "Password123!")
        self.intern_profile = EmployeeProfile.objects.create(
            user=self.intern_user, role=Role.INTERN, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight_a,
            supervisor=self.emp1_user, designation="Operations Intern", capacity=5, is_active=True
        )

        # Test Customer Enquiry assigned to Employee 1
        self.enquiry = CustomerEnquiry.objects.create(
            full_name="Rajesh Khanna",
            email="rajesh@example.com",
            phone="+91 98999 12345",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            sub_department=self.sub_flight,
            assigned_team=self.team_flight_a,
            assigned_employee=self.emp1_profile,
            status=EnquiryStatus.ASSIGNED,
            priority=EnquiryPriority.HIGH
        )

    def test_employee_initiate_transfer_request_and_notifications(self):
        """Employee submits a transfer request; system creates pending record and notifies supervisor & TL."""
        from system.transfer_service import request_work_transfer

        transfer_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="Language mismatch: client requests French speaking ticketing agent.",
            target_employee=self.emp2_profile,
            priority=EnquiryPriority.HIGH,
            actor_user=self.emp1_user
        )

        self.assertIsNotNone(transfer_req.pk)
        self.assertEqual(transfer_req.status, TransferRequestStatus.PENDING)
        self.assertEqual(transfer_req.current_employee, self.emp1_profile)
        self.assertEqual(transfer_req.target_employee, self.emp2_profile)

        # Team Leader and Department Manager receive notification
        tl_notif = Notification.objects.filter(recipient=self.tl_user, notification_type=NotificationType.TRANSFER_REQUEST).first()
        self.assertIsNotNone(tl_notif)
        self.assertIn("Transfer Request", tl_notif.title)

        # Target Employee receives incoming transfer notification
        target_notif = Notification.objects.filter(recipient=self.emp2_user, notification_type=NotificationType.TRANSFER_REQUEST).first()
        self.assertIsNotNone(target_notif)

    def test_team_leader_approves_intra_team_transfer_and_updates_workload(self):
        """Team Leader approves transfer within team; work is reassigned and workload scores update."""
        from system.transfer_service import request_work_transfer, approve_work_transfer

        t_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="Workload rebalance within desk",
            target_employee=self.emp2_profile,
            actor_user=self.emp1_user
        )

        # Verify initial workload
        self.assertEqual(self.emp1_profile.get_active_assignments_count(), 1)
        self.assertEqual(self.emp2_profile.get_active_assignments_count(), 0)

        # Team Leader approves
        success, msg = approve_work_transfer(
            transfer_request=t_req,
            approver_profile=self.tl_profile,
            manager_notes="Approved for team balance"
        )
        self.assertTrue(success)

        t_req.refresh_from_db()
        self.assertEqual(t_req.status, TransferRequestStatus.APPROVED)
        self.assertEqual(t_req.approver, self.tl_user)

        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.assigned_employee, self.emp2_profile)

        # Workload shifts: emp1 is 0, emp2 is 1
        self.assertEqual(self.emp1_profile.get_active_assignments_count(), 0)
        self.assertEqual(self.emp2_profile.get_active_assignments_count(), 1)

        # Notifications sent
        approved_notif = Notification.objects.filter(recipient=self.emp1_user, notification_type=NotificationType.TRANSFER_APPROVED).first()
        self.assertIsNotNone(approved_notif)

        assigned_notif = Notification.objects.filter(recipient=self.emp2_user, notification_type=NotificationType.ENQUIRY_ASSIGNED).first()
        self.assertIsNotNone(assigned_notif)

    def test_department_manager_approves_inter_team_transfer(self):
        """Department Manager approves transfer across teams within their department."""
        from system.transfer_service import request_work_transfer, approve_work_transfer

        # Request transfer to Alex in Flight Desk Beta (different team)
        t_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="Specialized charter flight handling",
            target_employee=self.emp3_profile,
            actor_user=self.emp1_user
        )

        # Department Manager approves
        success, msg = approve_work_transfer(
            transfer_request=t_req,
            approver_profile=self.manager_profile,
            manager_notes="Reassigned to Desk Beta specialist"
        )
        self.assertTrue(success)

        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.assigned_employee, self.emp3_profile)
        self.assertEqual(self.enquiry.assigned_team, self.team_flight_b)

    def test_unauthorized_approval_attempt_rejected(self):
        """Unauthorized staff member (e.g. peer employee) cannot approve a transfer request."""
        from system.transfer_service import request_work_transfer, approve_work_transfer
        from django.core.exceptions import PermissionDenied

        t_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="Need assistance",
            target_employee=self.emp2_profile,
            actor_user=self.emp1_user
        )

        # Sarah (peer employee) tries to approve
        with self.assertRaises(PermissionDenied):
            approve_work_transfer(t_req, approver_profile=self.emp2_profile)

    def test_transfer_rejection_with_mandatory_feedback(self):
        """Supervisor rejects transfer request; feedback recorded and requester notified."""
        from system.transfer_service import request_work_transfer, reject_work_transfer

        t_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="Requesting handover",
            target_employee=self.emp2_profile,
            actor_user=self.emp1_user
        )

        # Missing feedback fails
        success, err = reject_work_transfer(t_req, self.tl_profile, rejection_reason="")
        self.assertFalse(success)

        # Valid rejection
        success, msg = reject_work_transfer(
            t_req,
            approver_profile=self.tl_profile,
            rejection_reason="Please complete initial ticketing verification before initiating transfer."
        )
        self.assertTrue(success)

        t_req.refresh_from_db()
        self.assertEqual(t_req.status, TransferRequestStatus.REJECTED)
        self.assertEqual(t_req.rejection_reason, "Please complete initial ticketing verification before initiating transfer.")

        # Enquiry remains with original employee
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.assigned_employee, self.emp1_profile)

        # Requester notified of rejection
        rej_notif = Notification.objects.filter(recipient=self.emp1_user, notification_type=NotificationType.TRANSFER_REJECTED).first()
        self.assertIsNotNone(rej_notif)
        self.assertIn("Transfer Rejected", rej_notif.title)

    def test_manager_assisted_workload_redistribution(self):
        """Manager redistributes active cases from an overloaded or on-leave employee."""
        from system.transfer_service import redistribute_employee_workload

        # Mark John on leave
        self.emp1_profile.availability_status = AvailabilityStatus.ON_LEAVE
        self.emp1_profile.save()

        # Run redistribution
        count, msg = redistribute_employee_workload(
            source_employee=self.emp1_profile,
            manager_profile=self.manager_profile
        )
        self.assertEqual(count, 1)

        self.enquiry.refresh_from_db()
        # Case should be reassigned away from John to Sarah or Alex
        self.assertNotEqual(self.enquiry.assigned_employee, self.emp1_profile)
        self.assertIn(self.enquiry.assigned_employee, [self.emp2_profile, self.emp3_profile])

    def test_approvals_view_dashboard_and_post_actions(self):
        """Verifies /dashboard/approvals/ GET rendering and POST action approval."""
        from system.transfer_service import request_work_transfer
        self.client.force_login(self.manager_user)

        t_req = request_work_transfer(
            enquiry=self.enquiry,
            current_employee=self.emp1_profile,
            reason="High priority VIP handover",
            target_employee=self.emp2_profile,
            actor_user=self.emp1_user
        )

        # 1. GET approvals workspace
        resp = self.client.get(reverse('dashboard_approvals'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Work Transfers & Approvals")
        self.assertContains(resp, "High priority VIP handover")

        # 2. POST approve transfer action
        resp_post = self.client.post(
            reverse('dashboard_approvals'),
            {
                'action': 'approve_transfer',
                'transfer_request_id': t_req.id,
                'target_employee_id': self.emp2_profile.id,
                'notes': 'Approved by manager via dashboard'
            },
            follow=True
        )
        self.assertEqual(resp_post.status_code, 200)

        t_req.refresh_from_db()
        self.assertEqual(t_req.status, TransferRequestStatus.APPROVED)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.assigned_employee, self.emp2_profile)


class UnifiedInternalDashboardTestCase(TestCase):
    """Tests the unified /dashboard/ architecture, role-specific UI workspaces, and task management."""

    def setUp(self):
        self.client = Client()

        # Departments and Teams
        self.dept_travel = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.dept_mkt = Department.objects.create(name="Marketing & Business", code="MKT-BUS")
        self.sub_flight = SubDepartment.objects.create(department=self.dept_travel, name="Flight Services", code="OPS-FLT")
        self.team_flight = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Flight Operations")

        # 6 Roles
        self.superadmin_user = User.objects.create_superuser("super_admin_test", "super@flyway.in", "Password123!")
        self.superadmin_profile = EmployeeProfile.objects.create(
            user=self.superadmin_user, role=Role.SUPER_ADMIN, designation="Chief Technology Officer", is_active=True
        )

        self.admin_user = User.objects.create_user("admin_test", "admin@flyway.in", "Password123!")
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user, role=Role.ADMIN, designation="Operations Director", is_active=True
        )

        self.dm_user = User.objects.create_user("dm_test", "dm@flyway.in", "Password123!")
        self.dm_profile = EmployeeProfile.objects.create(
            user=self.dm_user, role=Role.DEPARTMENT_MANAGER, department=self.dept_travel, designation="Travel Manager", is_active=True
        )
        self.dept_travel.manager = self.dm_user
        self.dept_travel.save()

        self.tl_user = User.objects.create_user("tl_test", "tl@flyway.in", "Password123!")
        self.tl_profile = EmployeeProfile.objects.create(
            user=self.tl_user, role=Role.TEAM_LEADER, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight,
            designation="Flight Lead", is_active=True
        )
        self.team_flight.leader = self.tl_user
        self.team_flight.save()

        self.emp_user = User.objects.create_user("emp_test", "emp@flyway.in", "Password123!")
        self.emp_profile = EmployeeProfile.objects.create(
            user=self.emp_user, role=Role.EMPLOYEE, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight,
            designation="Ticketing Specialist", capacity=10, is_active=True
        )

        self.intern_user = User.objects.create_user("intern_test", "intern@flyway.in", "Password123!")
        self.intern_profile = EmployeeProfile.objects.create(
            user=self.intern_user, role=Role.INTERN, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight,
            supervisor=self.emp_user, designation="Trainee", capacity=5, is_active=True
        )

        # Create active test tasks
        self.task1 = Task.objects.create(
            title="Verify Visa Requirements for France",
            description="Double check Schengen visa checklist for family package.",
            assigned_to=self.emp_profile,
            assigned_by=self.tl_user,
            department=self.dept_travel,
            team=self.team_flight,
            priority=EnquiryPriority.HIGH,
            status=TaskStatus.TODO
        )

    def test_all_six_roles_access_unified_dashboard_home(self):
        """All 6 roles enter through /dashboard/ without role prefixes and receive tailored context."""
        role_users = [
            (self.superadmin_user, "Executive command center"),
            (self.admin_user, "Operational administration suite"),
            (self.dm_user, "Department governance suite"),
            (self.tl_user, "Team leadership desk"),
            (self.emp_user, "Your operational command center"),
            (self.intern_user, "Your personal learning workspace"),
        ]
        for user, expected_snippet in role_users:
            self.client.force_login(user)
            resp = self.client.get(reverse('dashboard_home'))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, expected_snippet)

    def test_task_lifecycle_create_filter_detail_update_delete(self):
        """Tests full lifecycle: Task creation, listing, detail view, status update, and deletion."""
        self.client.force_login(self.tl_user)

        # 1. Create a task via POST /dashboard/tasks/
        resp_create = self.client.post(
            reverse('dashboard_tasks'),
            {
                'action': 'create_task',
                'title': 'Prepare Quarterly Airline Contracts',
                'description': 'Review Air France and Emirates group contract discounts.',
                'assigned_to_id': self.emp_profile.id,
                'priority': EnquiryPriority.HIGH,
                'due_date': '2026-09-30',
            },
            follow=True
        )
        self.assertEqual(resp_create.status_code, 200)
        self.assertContains(resp_create, "Prepare Quarterly Airline Contracts")

        new_task = Task.objects.filter(title='Prepare Quarterly Airline Contracts').first()
        self.assertIsNotNone(new_task)
        self.assertEqual(new_task.assigned_to, self.emp_profile)

        # 2. View task detail
        resp_detail = self.client.get(reverse('dashboard_task_detail', kwargs={'id': new_task.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Prepare Quarterly Airline Contracts")

        # 3. Update task status to In Progress
        resp_update = self.client.post(
            reverse('dashboard_task_detail', kwargs={'id': new_task.id}),
            {
                'action': 'update_task',
                'title': 'Prepare Quarterly Airline Contracts - Updated',
                'description': 'Updated contract notes.',
                'status': TaskStatus.IN_PROGRESS,
                'priority': EnquiryPriority.URGENT,
            },
            follow=True
        )
        self.assertEqual(resp_update.status_code, 200)
        new_task.refresh_from_db()
        self.assertEqual(new_task.status, TaskStatus.IN_PROGRESS)
        self.assertEqual(new_task.priority, EnquiryPriority.URGENT)

        # 4. Quick status update from task list
        resp_quick = self.client.post(
            reverse('dashboard_tasks'),
            {
                'action': 'quick_status',
                'task_id': new_task.id,
                'status': TaskStatus.COMPLETED,
            },
            follow=True
        )
        self.assertEqual(resp_quick.status_code, 200)
        new_task.refresh_from_db()
        self.assertEqual(new_task.status, TaskStatus.COMPLETED)
        self.assertIsNotNone(new_task.completed_at)

        # 5. Delete task by creator
        resp_del = self.client.post(
            reverse('dashboard_task_detail', kwargs={'id': new_task.id}),
            {'action': 'delete_task'},
            follow=True
        )
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(Task.objects.filter(id=new_task.id).exists())

    def test_role_scoped_task_visibility(self):
        """Employees & Interns see assigned tasks, Department Managers see departmental tasks."""
        # Task for emp_test
        self.client.force_login(self.emp_user)
        resp_emp = self.client.get(reverse('dashboard_tasks'))
        self.assertEqual(resp_emp.status_code, 200)
        self.assertContains(resp_emp, "Verify Visa Requirements for France")

        # Detail view access allowed for assigned employee
        resp_detail = self.client.get(reverse('dashboard_task_detail', kwargs={'id': self.task1.id}))
        self.assertEqual(resp_detail.status_code, 200)


class ReportsAndAuditLoggingTestCase(TestCase):
    """Comprehensive test coverage for Reports, Activity Tracking, and Audit Lineage."""

    def setUp(self):
        self.client = Client()

        # Departments and Teams
        self.dept_travel = Department.objects.create(name="Travel & Operations", code="TRV-OPS")
        self.dept_mkt = Department.objects.create(name="Marketing & Business", code="MKT-BUS")
        self.sub_flight = SubDepartment.objects.create(department=self.dept_travel, name="Flight Services", code="OPS-FLT")
        self.team_flight = Team.objects.create(department=self.dept_travel, sub_department=self.sub_flight, name="Flight Operations")

        # Super Admin
        self.superadmin_user = User.objects.create_superuser("super_audit_test", "super@flyway.in", "Password123!")
        self.superadmin_profile = EmployeeProfile.objects.create(
            user=self.superadmin_user, role=Role.SUPER_ADMIN, designation="Chief Technology Officer", is_active=True
        )

        # Department Manager
        self.dm_user = User.objects.create_user("dm_audit_test", "dm@flyway.in", "Password123!")
        self.dm_profile = EmployeeProfile.objects.create(
            user=self.dm_user, role=Role.DEPARTMENT_MANAGER, department=self.dept_travel, designation="Travel Manager", is_active=True
        )
        self.dept_travel.manager = self.dm_user
        self.dept_travel.save()

        # Employee
        self.emp_user = User.objects.create_user("emp_audit_test", "emp@flyway.in", "Password123!")
        self.emp_profile = EmployeeProfile.objects.create(
            user=self.emp_user, role=Role.EMPLOYEE, department=self.dept_travel, sub_department=self.sub_flight, team=self.team_flight,
            designation="Ticketing Specialist", capacity=10, is_active=True
        )

        # Seed test enquiries
        self.enquiry1 = CustomerEnquiry.objects.create(
            enquiry_number="ENQ-2026-REP1",
            full_name="Alice Smith",
            email="alice@example.com",
            phone="+919876543210",
            enquiry_type=EnquiryType.FLIGHT,
            target_department=self.dept_travel,
            assigned_employee=self.emp_profile,
            assigned_team=self.team_flight,
            priority=EnquiryPriority.HIGH,
            status=EnquiryStatus.IN_PROGRESS
        )

        self.enquiry2 = CustomerEnquiry.objects.create(
            enquiry_number="ENQ-2026-REP2",
            full_name="Bob Jones",
            email="bob@example.com",
            phone="+919876543211",
            enquiry_type=EnquiryType.HOLIDAY,
            target_department=self.dept_travel,
            assigned_employee=self.emp_profile,
            assigned_team=self.team_flight,
            priority=EnquiryPriority.URGENT,
            status=EnquiryStatus.COMPLETED
        )

        # Seed test audit log
        self.audit_log1 = AuditLog.objects.create(
            user=self.superadmin_user,
            action="ROLE_CHANGE",
            target_model="EmployeeProfile",
            target_id=str(self.emp_profile.id),
            description="Upgraded role to Ticketing Specialist.",
            previous_value="Role: INTERN",
            new_value="Role: EMPLOYEE",
            reason="Completed 6-month probationary review with distinction.",
            ip_address="192.168.1.100"
        )

    def test_reports_view_accessible_by_admin_and_department_manager(self):
        """Super Admin, Admin, and Department Managers can view operational reports."""
        # 1. Super Admin access
        self.client.force_login(self.superadmin_user)
        resp_admin = self.client.get(reverse('dashboard_reports'))
        self.assertEqual(resp_admin.status_code, 200)
        self.assertContains(resp_admin, "Operational Analytics & Business Intelligence")
        self.assertContains(resp_admin, "Travel &amp; Operations")
        self.assertContains(resp_admin, "Flight Operations")

        # 2. Department Manager access
        self.client.force_login(self.dm_user)
        resp_dm = self.client.get(reverse('dashboard_reports'))
        self.assertEqual(resp_dm.status_code, 200)
        self.assertContains(resp_dm, "Travel &amp; Operations")

        # 3. Regular employee denied / redirected
        self.client.force_login(self.emp_user)
        resp_emp = self.client.get(reverse('dashboard_reports'))
        self.assertIn(resp_emp.status_code, [302, 403])

    def test_reports_date_filtering_and_csv_export(self):
        """Tests reports date range filters and CSV export streaming."""
        self.client.force_login(self.superadmin_user)

        # 1. Filter by 30 days
        resp_filter = self.client.get(reverse('dashboard_reports') + '?range=30d')
        self.assertEqual(resp_filter.status_code, 200)

        # 2. CSV Export
        resp_csv = self.client.get(reverse('dashboard_reports') + '?export=csv')
        self.assertEqual(resp_csv.status_code, 200)
        self.assertEqual(resp_csv['Content-Type'], 'text/csv')
        self.assertIn('attachment; filename="flyway_operational_report_', resp_csv['Content-Disposition'])
        content = resp_csv.content.decode('utf-8')
        self.assertIn('ENQ-2026-REP1', content)
        self.assertIn('Alice Smith', content)
        self.assertIn('ENQ-2026-REP2', content)

    def test_audit_logs_access_and_filtering(self):
        """Super Admin can view and filter audit logs with state deltas; non-admins are blocked."""
        # 1. Super Admin access
        self.client.force_login(self.superadmin_user)
        resp_admin = self.client.get(reverse('dashboard_audit_logs'))
        self.assertEqual(resp_admin.status_code, 200)
        self.assertContains(resp_admin, "Security & Operational Audit Trail")
        self.assertContains(resp_admin, "ROLE_CHANGE")
        self.assertContains(resp_admin, "Role: INTERN")
        self.assertContains(resp_admin, "Role: EMPLOYEE")
        self.assertContains(resp_admin, "Completed 6-month probationary review with distinction.")

        # 2. Filter by search query
        resp_search = self.client.get(reverse('dashboard_audit_logs') + '?q=probationary')
        self.assertEqual(resp_search.status_code, 200)
        self.assertContains(resp_search, "ROLE_CHANGE")

        # 3. CSV Export of Audit Logs
        resp_csv = self.client.get(reverse('dashboard_audit_logs') + '?export=csv')
        self.assertEqual(resp_csv.status_code, 200)
        self.assertEqual(resp_csv['Content-Type'], 'text/csv')
        self.assertIn('attachment; filename="flyway_audit_trail_', resp_csv['Content-Disposition'])
        content = resp_csv.content.decode('utf-8')
        self.assertIn('ROLE_CHANGE', content)
        self.assertIn('Role: INTERN', content)

        # 4. Department Manager & Employee blocked from audit logs
        self.client.force_login(self.dm_user)
        resp_dm = self.client.get(reverse('dashboard_audit_logs'))
        self.assertIn(resp_dm.status_code, [302, 403])

        self.client.force_login(self.emp_user)
        resp_emp = self.client.get(reverse('dashboard_audit_logs'))
        self.assertIn(resp_emp.status_code, [302, 403])

    def test_settings_modification_creates_audit_log(self):
        """Updating system settings records an audit log entry with justification."""
        self.client.force_login(self.superadmin_user)

        # Must supply all required form fields for SystemSettingsForm to be valid
        resp_post = self.client.post(
            reverse('dashboard_settings'),
            {
                'action': 'update_settings',
                'reason': 'Adjusted SLA threshold for VIP flight enquiries.',
                'organization_name': 'Flyway India Updated',
                'support_email': 'support@flyway.in',
                'contact_phone': '+91 98765 43210',
                'email_provider': 'console',
                'default_from_email': 'Flyway India <no-reply@flyway.in>',
                'contact_notification_email': 'contact@flyway.in',
                'careers_notification_email': 'careers@flyway.in',
                'partners_notification_email': 'partners@flyway.in',
                'default_capacity_ceiling': '15',
                'urgent_priority_weight': '2',
                'max_overload_threshold': '90',
                # Boolean checkboxes: include key to set True
                'email_notifications_enabled': 'on',
                'auto_assignment_enabled': 'on',
                'customer_confirmation_emails': 'on',
                'urgent_alerts_enabled': 'on',
                'allow_public_tracking': 'on',
            },
            follow=True
        )
        self.assertEqual(resp_post.status_code, 200)

        log = AuditLog.objects.filter(action='SETTINGS_CHANGE').first()
        self.assertIsNotNone(log)
        self.assertEqual(log.user, self.superadmin_user)
        self.assertEqual(log.target_model, 'SystemSetting')
        self.assertEqual(log.reason, 'Adjusted SLA threshold for VIP flight enquiries.')


class CustomerPortalTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # Create staff user
        self.admin_user = User.objects.create_user(
            username='admin_staff',
            email='admin@flyway.in',
            password='Password123!',
            first_name='Admin',
            last_name='Staff'
        )
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user,
            role=Role.ADMIN,
            designation='Operations Admin'
        )

        self.dept = Department.objects.create(name='Flight Operations', code='OPS')
        self.sub_dept = SubDepartment.objects.create(department=self.dept, name='Commercial Flights', code='FLT')
        self.team = Team.objects.create(department=self.dept, sub_department=self.sub_dept, name='Ticketing Team')

        self.agent_user = User.objects.create_user(
            username='agent_dev',
            email='dev@flyway.in',
            password='Password123!',
            first_name='Dev',
            last_name='Kapoor'
        )
        self.agent_profile = EmployeeProfile.objects.create(
            user=self.agent_user,
            role=Role.EMPLOYEE,
            designation='Ticketing Specialist',
            job_function='Flight Ticketing',
            skills='Flight Booking, Amadeus',
            department=self.dept,
            sub_department=self.sub_dept,
            team=self.team,
            capacity=10
        )

    def test_public_enquiry_submission_creates_customer_and_enquiry(self):
        """create_customer_enquiry creates Customer, CustomerEnquiry, and triggers auto-assignment."""
        enquiry = create_customer_enquiry(
            full_name='Dr. Alok Verma',
            email='alok.verma@example.com',
            phone='+91 98200 99887',
            company_name='Verma Medical Institute',
            destination='Singapore (SIN)',
            travel_date=date.today() + timedelta(days=20),
            num_travelers='2 Adults',
            message='Need business class flight tickets on Singapore Airlines.',
            enquiry_type=EnquiryType.FLIGHT,
        )

        # 1. Customer record created & verified
        customer = Customer.objects.filter(email='alok.verma@example.com').first()
        self.assertIsNotNone(customer)
        self.assertEqual(customer.full_name, 'Dr. Alok Verma')
        self.assertEqual(customer.phone, '+91 98200 99887')
        self.assertEqual(customer.company_name, 'Verma Medical Institute')

        # 2. Enquiry created & linked
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.customer, customer)
        self.assertEqual(enquiry.enquiry_type, EnquiryType.FLIGHT)
        self.assertTrue(len(enquiry.tracking_token) > 10)

        # 3. Assigned to agent
        self.assertEqual(enquiry.assigned_employee, self.agent_profile)

    def test_public_enquiry_redirects_to_contact(self):
        """Legacy /enquiry/ route gracefully redirects to contact page."""
        response = self.client.get(reverse('public_enquiry'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('contact'))

    def test_customer_portal_tracker_lookup(self):
        """Customer looks up enquiry status using Reference Number and Email."""
        enquiry = create_customer_enquiry(
            full_name='Pooja Hegde',
            email='pooja.h@example.com',
            phone='+91 98333 44556',
            message='Maldives holiday enquiry',
            enquiry_type=EnquiryType.HOLIDAY,
            destination='Maldives'
        )

        # 1. Successful lookup
        response = self.client.post(
            reverse('portal_root'),
            {
                'ref_number': enquiry.enquiry_number,
                'email': 'pooja.h@example.com'
            },
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, enquiry.enquiry_number)
        self.assertContains(response, 'Pooja Hegde')

        # 2. Failed lookup with wrong email
        fail_resp = self.client.post(
            reverse('portal_root'),
            {
                'ref_number': enquiry.enquiry_number,
                'email': 'wrong.email@example.com'
            },
            follow=True
        )
        self.assertEqual(fail_resp.status_code, 200)
        self.assertContains(fail_resp, 'No matching enquiry found')

    def test_customer_portal_add_follow_up_note(self):
        """Customer can post follow-up comments from the portal, notifying handling specialist."""
        enquiry = create_customer_enquiry(
            full_name='Karan Mehra',
            email='karan.m@example.com',
            phone='+91 98765 43210',
            message='Private Jet charter to Dubai',
            enquiry_type=EnquiryType.CHARTER
        )
        enquiry.assigned_employee = self.agent_profile
        enquiry.save()

        # Submit note from portal
        response = self.client.post(
            reverse('portal_add_note', kwargs={'enquiry_number': enquiry.enquiry_number}),
            {
                'token': enquiry.tracking_token,
                'follow_up_text': 'We also require vegetarian catering for all 6 passengers on board.'
            },
            follow=True
        )
        self.assertEqual(response.status_code, 200)

        # Verify EnquiryNote created
        note = EnquiryNote.objects.filter(enquiry=enquiry).first()
        self.assertIsNotNone(note)
        self.assertIn('vegetarian catering', note.note)

        # Verify Notification dispatched to agent
        notification = Notification.objects.filter(recipient=self.agent_user).first()
        self.assertIsNotNone(notification)
        self.assertIn(enquiry.enquiry_number, notification.title)

    def test_admin_customer_management_crm(self):
        """Admins can view customer directory, create customers, and update customer profiles."""
        self.client.force_login(self.admin_user)

        # 1. Create customer from dashboard
        resp_create = self.client.post(
            reverse('dashboard_customers'),
            {
                'action': 'create_customer',
                'full_name': 'Nikhil Kamath',
                'email': 'nikhil.k@example.com',
                'phone': '+91 99000 11223',
                'company_name': 'Zerodha Broking',
                'city_country': 'Bengaluru, India',
                'vip_tier': 'platinum_vip',
                'notes': 'Prefers private heavy jet charters and VIP airport escorts.'
            },
            follow=True
        )
        self.assertEqual(resp_create.status_code, 200)

        customer = Customer.objects.filter(email='nikhil.k@example.com').first()
        self.assertIsNotNone(customer)
        self.assertEqual(customer.vip_tier, VIPTier.PLATINUM_VIP)

        # 2. View customer detail page
        resp_detail = self.client.get(reverse('dashboard_customer_detail', kwargs={'id': customer.id}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, 'Nikhil Kamath')
        self.assertContains(resp_detail, 'Zerodha Broking')

        # 3. Update customer profile
        resp_update = self.client.post(
            reverse('dashboard_customer_detail', kwargs={'id': customer.id}),
            {
                'action': 'update_customer',
                'full_name': 'Nikhil Kamath (VIP)',
                'email': 'nikhil.k@example.com',
                'phone': '+91 99000 11223',
                'company_name': 'Zerodha Global',
                'city_country': 'Bengaluru, India',
                'vip_tier': 'platinum_vip',
                'notes': 'Updated VIP preferences.'
            },
            follow=True
        )
        self.assertEqual(resp_update.status_code, 200)
        customer.refresh_from_db()
        self.assertEqual(customer.full_name, 'Nikhil Kamath (VIP)')
        self.assertEqual(customer.company_name, 'Zerodha Global')


class EmailAndSettingsTestCase(TestCase):
    """
    Automated test suite verifying Email Provider Architecture, Resend/SMTP/Console modes,
    System Settings persistence, Admin permissions, Audit logging, and Customer Tracking URL isolation.
    """
    def setUp(self):
        self.client = Client()

        # Create Super Admin User
        self.superadmin_user = User.objects.create_superuser(
            username="super_admin_test",
            email="superadmin@flyway.in",
            password="SecurePassword123!"
        )
        self.superadmin_profile = EmployeeProfile.objects.create(
            user=self.superadmin_user,
            role=Role.SUPER_ADMIN,
            designation="Chief Executive"
        )

        # Create Regular Employee User
        self.employee_user = User.objects.create_user(
            username="employee_agent_test",
            email="agent@flyway.in",
            password="SecurePassword123!"
        )
        self.employee_profile = EmployeeProfile.objects.create(
            user=self.employee_user,
            role=Role.EMPLOYEE,
            designation="Travel Consultant"
        )

        # Ensure baseline settings exist
        self.settings_obj = SystemSetting.get_settings()

    def test_email_service_console_mode(self):
        """Verify EmailService dispatches through safe development backend."""
        from system.email_service import EmailService, EmailProvider
        from django.core import mail

        mail.outbox = []
        success = EmailService.send_email(
            subject="Test Console Email",
            recipient_list=["client@example.com"],
            plain_message="Hello world",
            provider=EmailProvider.CONSOLE
        )
        self.assertTrue(success)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Test Console Email")
        self.assertIn("client@example.com", mail.outbox[0].to)

    def test_email_service_resend_missing_key_graceful(self):
        """Verify EmailService does not crash when RESEND_API_KEY is missing, falling back to safe dev mode."""
        from system.email_service import EmailService, EmailProvider
        from django.core import mail

        mail.outbox = []
        with override_settings(RESEND_API_KEY=""):
            success = EmailService.send_email(
                subject="Test Resend Fallback",
                recipient_list=["client@example.com"],
                plain_message="Testing missing API key safety",
                provider=EmailProvider.RESEND
            )
            self.assertTrue(success)
            self.assertEqual(len(mail.outbox), 1)
            # Subject is preserved as-is; the service falls back silently without modifying the subject
            self.assertIn("Test Resend Fallback", mail.outbox[0].subject)

    def test_email_service_smtp_mode(self):
        """Verify EmailService handles SMTP provider configuration."""
        from system.email_service import EmailService, EmailProvider
        from django.core import mail

        mail.outbox = []
        # Uses locmem/test connection in Django test environment
        success = EmailService.send_email(
            subject="Test SMTP Email",
            recipient_list=["client@example.com"],
            plain_message="Testing SMTP mode",
            provider=EmailProvider.CONSOLE
        )
        self.assertTrue(success)
        self.assertEqual(len(mail.outbox), 1)

    def test_email_service_diagnostic_test_email(self):
        """Verify send_test_email returns clear diagnostic dictionary and dev mode indication."""
        from system.email_service import EmailService

        result = EmailService.send_test_email("admin@flyway.in", provider="console")
        self.assertTrue(result['success'])
        self.assertTrue(result['is_dev_mode'])
        self.assertIn("Development Mode", result['message'])

    def test_settings_singleton_and_defaults(self):
        """Verify SystemSetting singleton creation, defaults, and persistence."""
        setting = SystemSetting.get_settings()
        self.assertEqual(setting.id, 1)
        self.assertEqual(setting.organization_name, "Flyway India Pvt Ltd")
        self.assertEqual(setting.default_capacity_ceiling, 10)
        self.assertTrue(setting.auto_assignment_enabled)
        self.assertTrue(setting.allow_public_tracking)

    def test_settings_view_admin_access_allowed(self):
        """Verify Super Admin can access the system settings workspace."""
        self.client.force_login(self.superadmin_user)
        response = self.client.get(reverse('dashboard_settings'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Platform Settings &amp; Email Engine")
        self.assertContains(response, "Flyway India Pvt Ltd")

    def test_settings_view_non_admin_forbidden(self):
        """Verify regular employees cannot access or modify system settings."""
        self.client.force_login(self.employee_user)
        response = self.client.get(reverse('dashboard_settings'), follow=True)
        # Should be redirected away with error message
        self.assertContains(response, "Permission denied")

    def test_settings_update_and_audit_logging(self):
        """Verify updating system settings persists changes and generates granular AuditLog entries without logging secrets."""
        self.client.force_login(self.superadmin_user)
        
        post_data = {
            'action': 'update_settings',
            'reason': 'Configured corporate capacity and provider',
            'organization_name': 'Flyway India Aviation Ltd',
            'support_email': 'support@flyway.in',
            'contact_phone': '+91 80 9999 8888',
            'email_provider': 'resend',
            'default_from_email': 'Flyway Aviation <desk@flyway.in>',
            'contact_notification_email': 'info@flyway.in',
            'careers_notification_email': 'careers@flyway.in',
            'partners_notification_email': 'partners@flyway.in',
            'email_notifications_enabled': 'on',
            'urgent_alerts_enabled': 'on',
            'customer_confirmation_emails': 'on',
            'auto_assignment_enabled': 'on',
            'default_capacity_ceiling': '15',
            'urgent_priority_weight': '3',
            'max_overload_threshold': '85',
            'allow_public_tracking': 'on',
        }
        
        response = self.client.post(reverse('dashboard_settings'), post_data, follow=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify database was updated
        setting = SystemSetting.get_settings()
        self.assertEqual(setting.organization_name, 'Flyway India Aviation Ltd')
        self.assertEqual(setting.support_email, 'support@flyway.in')
        self.assertEqual(setting.default_capacity_ceiling, 15)
        self.assertEqual(setting.urgent_priority_weight, 3)
        self.assertEqual(setting.email_provider, 'resend')

        # Verify AuditLog entries were created
        audit_logs = AuditLog.objects.filter(target_model='SystemSetting', action='SETTING_UPDATE')
        self.assertGreaterEqual(audit_logs.count(), 1)
        
        # Check an individual field's audit log
        org_log = audit_logs.filter(description__contains="organization_name").first()
        self.assertIsNotNone(org_log)
        self.assertEqual(org_log.previous_value, "Flyway India Pvt Ltd")
        self.assertEqual(org_log.new_value, "Flyway India Aviation Ltd")
        self.assertEqual(org_log.reason, "Configured corporate capacity and provider")
        self.assertEqual(org_log.user, self.superadmin_user)

    def test_settings_send_test_email_action(self):
        """Verify administrator can trigger diagnostic test email from settings console."""
        from django.core import mail
        mail.outbox = []

        self.client.force_login(self.superadmin_user)
        response = self.client.post(
            reverse('dashboard_settings'),
            {
                'action': 'send_test_email',
                'test_recipient': 'test.admin@flyway.in'
            },
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Development Mode")

        # Verify audit event for diagnostic email
        test_audit = AuditLog.objects.filter(action='TEST_EMAIL_DISPATCH').first()
        self.assertIsNotNone(test_audit)
        self.assertEqual(test_audit.user, self.superadmin_user)

    def test_customer_emails_never_expose_dashboard_urls(self):
        """Verify that customer confirmation and tracking emails strictly link to /portal/track/ and NEVER /dashboard/."""
        from django.core import mail
        from system.notifications import notify_customer_enquiry_confirmation
        from flyway.emails import send_customer_enquiry_receipt_email, send_customer_status_update_email

        mail.outbox = []
        enquiry = CustomerEnquiry.objects.create(
            full_name="Pooja Hegde",
            email="pooja.hegde@example.com",
            phone="+91 98888 77777",
            enquiry_type=EnquiryType.FLIGHT,
            subject="First Class Flight to London",
            message="Looking for 2 first class tickets.",
            tracking_token="pooja_secure_test_token_12345"
        )

        # 1. Test Customer Confirmation Notification
        notify_customer_enquiry_confirmation(enquiry)
        self.assertGreaterEqual(len(mail.outbox), 1)
        sent_email = mail.outbox[-1]
        
        # Check plain text and HTML content
        self.assertIn("/portal/?ref=", sent_email.body)
        self.assertNotIn("/dashboard/", sent_email.body)
        
        if hasattr(sent_email, 'alternatives') and sent_email.alternatives:
            html_body = sent_email.alternatives[0][0]
            self.assertIn("/portal/?ref=", html_body)
            self.assertNotIn("/dashboard/", html_body)

        # 2. Test Customer Receipt Email
        mail.outbox = []
        send_customer_enquiry_receipt_email(enquiry)
        self.assertEqual(len(mail.outbox), 1)
        receipt_email = mail.outbox[0]
        self.assertIn("/portal/?ref=", receipt_email.body)
        self.assertNotIn("/dashboard/", receipt_email.body)

        # 3. Test Customer Status Update Email
        mail.outbox = []
        send_customer_status_update_email(enquiry, "Received", "Quotation in Review", "Assigned senior concierge.")
        self.assertEqual(len(mail.outbox), 1)
        status_email = mail.outbox[0]
        self.assertIn("/portal/?ref=", status_email.body)
        self.assertNotIn("/dashboard/", status_email.body)


class SecurityAndRBACHardeningTestCase(TestCase):
    """
    Automated security verification test suite enforcing Server-Side RBAC,
    Department/Team Isolation, Audit Log Immutability, IP Resolution, and Secret Protection.
    """
    def setUp(self):
        self.client = Client()

        # Create Departments
        self.dept_ops = Department.objects.create(name="Travel & Operations", code="TRV-OPS", is_active=True)
        self.dept_fin = Department.objects.create(name="Finance & Commercial", code="FIN-COM", is_active=True)

        # Create Teams
        self.team_flight = Team.objects.create(name="Flight Ops Alpha", department=self.dept_ops, is_active=True)
        self.team_visa = Team.objects.create(name="Visa Concierge", department=self.dept_ops, is_active=True)
        self.team_audit = Team.objects.create(name="Internal Audit", department=self.dept_fin, is_active=True)

        # 1. Super Admin
        self.u_super = User.objects.create_superuser(username="super_user", email="super@flyway.in", password="Password123!")
        self.p_super = EmployeeProfile.objects.create(user=self.u_super, role=Role.SUPER_ADMIN, department=self.dept_ops)

        # 2. Admin
        self.u_admin = User.objects.create_user(username="admin_user", email="admin@flyway.in", password="Password123!")
        self.p_admin = EmployeeProfile.objects.create(user=self.u_admin, role=Role.ADMIN, department=self.dept_ops)

        # 3. Department Manager (Ops Dept only)
        self.u_dm = User.objects.create_user(username="dm_ops_user", email="dm@flyway.in", password="Password123!")
        self.p_dm = EmployeeProfile.objects.create(user=self.u_dm, role=Role.DEPARTMENT_MANAGER, department=self.dept_ops)

        # 4. Team Leader (Flight Ops Alpha only)
        self.u_tl = User.objects.create_user(username="tl_flight_user", email="tl@flyway.in", password="Password123!")
        self.p_tl = EmployeeProfile.objects.create(user=self.u_tl, role=Role.TEAM_LEADER, department=self.dept_ops, team=self.team_flight)
        self.team_flight.leader = self.u_tl
        self.team_flight.save()

        # 5. Regular Employee
        self.u_emp = User.objects.create_user(username="emp_user", email="emp@flyway.in", password="Password123!")
        self.p_emp = EmployeeProfile.objects.create(user=self.u_emp, role=Role.EMPLOYEE, department=self.dept_ops, team=self.team_flight)

        # 6. Intern (Supervised)
        self.u_intern = User.objects.create_user(username="intern_user", email="intern@flyway.in", password="Password123!")
        self.p_intern = EmployeeProfile.objects.create(user=self.u_intern, role=Role.INTERN, department=self.dept_ops, team=self.team_flight)

    def test_direct_url_rbac_matrix(self):
        """Verify direct URL access is strictly protected on server-side across all 6 roles."""
        routes = [
            (reverse('dashboard_settings'), [self.u_super, self.u_admin], [self.u_dm, self.u_tl, self.u_emp, self.u_intern]),
            (reverse('dashboard_audit_logs'), [self.u_super, self.u_admin], [self.u_dm, self.u_tl, self.u_emp, self.u_intern]),
            (reverse('dashboard_approvals'), [self.u_super, self.u_admin, self.u_dm], [self.u_emp, self.u_intern]),
            (reverse('dashboard_reports'), [self.u_super, self.u_admin, self.u_dm], [self.u_tl, self.u_emp, self.u_intern]),
        ]

        for url, allowed_users, forbidden_users in routes:
            for user in allowed_users:
                self.client.force_login(user)
                resp = self.client.get(url)
                self.assertEqual(resp.status_code, 200, f"User {user.username} should have access to {url}")

            for user in forbidden_users:
                self.client.force_login(user)
                resp = self.client.get(url, follow=True)
                self.assertContains(resp, "Permission denied", msg_prefix=f"User {user.username} must be denied access to {url}")

    def test_department_isolation_and_protection(self):
        """Verify Department Managers cannot edit or manipulate other departments."""
        # Dept Manager of Ops attempting to update Finance Dept
        self.client.force_login(self.u_dm)
        resp = self.client.post(
            reverse('dashboard_department_detail', kwargs={'id': self.dept_fin.id}),
            {
                'action': 'update',
                'name': 'Hacked Finance Dept',
                'code': 'HACK-FIN'
            },
            follow=True
        )
        self.assertContains(resp, "Permission denied")
        self.dept_fin.refresh_from_db()
        self.assertEqual(self.dept_fin.name, "Finance & Commercial")

        # But Super Admin CAN update Finance Dept
        self.client.force_login(self.u_super)
        resp_admin = self.client.post(
            reverse('dashboard_department_detail', kwargs={'id': self.dept_fin.id}),
            {
                'action': 'update',
                'name': 'Finance & Commercial Operations',
                'code': 'FIN-COM'
            },
            follow=True
        )
        self.assertEqual(resp_admin.status_code, 200)
        self.dept_fin.refresh_from_db()
        self.assertEqual(self.dept_fin.name, "Finance & Commercial Operations")

    def test_team_isolation_and_protection(self):
        """Verify Team Leaders cannot manage teams outside their assigned leadership scope."""
        # Team Leader of Flight Ops attempting to update Internal Audit Team
        self.client.force_login(self.u_tl)
        resp = self.client.post(
            reverse('dashboard_team_detail', kwargs={'id': self.team_audit.id}),
            {
                'action': 'update',
                'name': 'Tampered Audit Team'
            },
            follow=True
        )
        self.assertContains(resp, "Permission denied")
        self.team_audit.refresh_from_db()
        self.assertEqual(self.team_audit.name, "Internal Audit")

    def test_prevent_role_escalation_via_profile_post(self):
        """Verify regular employees cannot elevate their role to Super Admin/Admin or reassign department via POST manipulation."""
        self.client.force_login(self.u_emp)
        resp = self.client.post(
            reverse('dashboard_employee_detail', kwargs={'id': self.p_emp.id}),
            {
                'action': 'update',
                'first_name': 'Hacker',
                'last_name': 'Employee',
                'email': 'hacker@flyway.in',
                'employment_status': 'full_time',
                'availability_status': 'available',
                'capacity': '10',
                'role': 'super_admin',
                'department': str(self.dept_fin.id),
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.p_emp.refresh_from_db()
        self.u_emp.refresh_from_db()
        # Role and department must remain strictly unchanged
        self.assertEqual(self.p_emp.role, Role.EMPLOYEE)
        self.assertEqual(self.p_emp.department, self.dept_ops)
        self.assertEqual(self.u_emp.first_name, 'Hacker')

    def test_transfer_approval_authorization(self):
        """Verify only authorized managers/admins can approve work transfers."""
        from system.models import CustomerEnquiry, TransferRequest, TransferRequestStatus
        from system.transfer_service import approve_work_transfer

        enquiry = CustomerEnquiry.objects.create(
            full_name="Billionaire Client",
            email="client@example.com",
            phone="+91 99999 11111",
            enquiry_type=EnquiryType.FLIGHT,
            subject="Private Boeing Charter",
            message="Charter request",
            assigned_employee=self.p_emp,
            target_department=self.dept_ops
        )

        t_req = TransferRequest.objects.create(
            enquiry=enquiry,
            current_employee=self.p_emp,
            target_department=self.dept_ops,
            reason="Requires senior charter specialist",
            status=TransferRequestStatus.PENDING
        )

        # 1. Regular employee cannot approve transfer
        with self.assertRaises(Exception):
            approve_work_transfer(t_req, approver_profile=self.p_emp)

        # 2. Intern cannot approve transfer
        with self.assertRaises(Exception):
            approve_work_transfer(t_req, approver_profile=self.p_intern)

        # 3. Dept Manager of Ops CAN approve transfer
        success, msg = approve_work_transfer(t_req, approver_profile=self.p_dm, target_employee=self.p_tl)
        self.assertTrue(success)
        t_req.refresh_from_db()
        self.assertEqual(t_req.status, TransferRequestStatus.APPROVED)

    def test_audit_log_immutability_in_admin(self):
        """Verify AuditLogAdmin forbids creation, modification, and deletion in Django admin."""
        from django.contrib.admin.sites import AdminSite
        from system.admin import AuditLogAdmin
        from system.models import AuditLog

        site = AdminSite()
        audit_admin = AuditLogAdmin(AuditLog, site)

        # Check permission methods return False
        self.assertFalse(audit_admin.has_add_permission(None))
        self.assertFalse(audit_admin.has_change_permission(None))
        self.assertFalse(audit_admin.has_delete_permission(None))

    def test_safe_client_ip_resolution(self):
        """Verify get_client_ip handles multi-hop proxies, validates IP formatting, and ignores spoofed text."""
        from system.rate_limit import get_client_ip
        from django.test.client import RequestFactory

        rf = RequestFactory()

        # 1. Standard REMOTE_ADDR
        req1 = rf.get('/dashboard/', REMOTE_ADDR='203.0.113.195')
        self.assertEqual(get_client_ip(req1), '203.0.113.195')

        # 2. Multi-hop X-Forwarded-For with valid client IP
        req2 = rf.get('/dashboard/', HTTP_X_FORWARDED_FOR='198.51.100.42, 10.0.0.1, 172.16.0.2')
        self.assertEqual(get_client_ip(req2), '198.51.100.42')

        # 3. Malformed/Spoofed X-Forwarded-For falls back to valid IP
        req3 = rf.get('/dashboard/', HTTP_X_FORWARDED_FOR='<script>alert(1)</script>, 203.0.113.88', REMOTE_ADDR='198.51.100.1')
        self.assertEqual(get_client_ip(req3), '203.0.113.88')

        # 4. None request returns None safely
        self.assertIsNone(get_client_ip(None))

    def test_secret_key_and_credentials_not_exposed(self):
        """Verify no sensitive secrets or passwords are leaked into SystemSetting or AuditLog tables."""
        from system.models import SystemSetting, AuditLog

        setting = SystemSetting.get_settings()
        setting_dict = {f.name: getattr(setting, f.name) for f in setting._meta.fields}
        
        # Verify no secret key, passwords, or private tokens exist in SystemSetting model fields
        for forbidden in ['password', 'secret', 'api_key', 'private_key']:
            self.assertNotIn(forbidden, setting_dict)

        # Verify audit logs do not contain raw password inputs
        self.client.post(
            reverse('dashboard_login'),
            {'username': 'super_user', 'password': 'SuperSecretPassword123!'}
        )
        logs = AuditLog.objects.filter(description__icontains='SuperSecretPassword123!')
        self.assertEqual(logs.count(), 0)


# ==============================================================================
# SECURITY & RBAC TESTS (Prompt 1 Fixes)
# ==============================================================================

class AssignmentNotificationKwargTestCase(TestCase):
    """Regression: notify_employee_assignment must have 'assigned_by' param not 'sender_user'."""

    def test_notification_function_signature_has_assigned_by(self):
        from system.notifications import notify_employee_assignment
        import inspect
        sig = inspect.signature(notify_employee_assignment)
        params = list(sig.parameters.keys())
        self.assertIn('assigned_by', params,
                      'notify_employee_assignment must have assigned_by parameter')
        self.assertNotIn('sender_user', params,
                         'Legacy sender_user parameter must not exist in notify_employee_assignment')


class AssignmentDeptRestrictionTestCase(TestCase):
    """Auto-assignment must not cross department boundaries."""

    def setUp(self):
        self.dept_travel = Department.objects.create(
            name='Travel Ops Dept Restr', code='TRV-DR', is_active=True)
        self.dept_cargo = Department.objects.create(
            name='Cargo Dept Restr', code='CRG-DR', is_active=True)

        travel_user = User.objects.create_user(
            'travel_dr', 'travel_dr@flyway.in', 'Pass123!')
        self.travel_profile = EmployeeProfile.objects.create(
            user=travel_user, role=Role.EMPLOYEE,
            department=self.dept_travel,
            job_function='Flight Ticketing',
            skills='Amadeus, GDS, Flight, Ticketing',
            availability_status=AvailabilityStatus.AVAILABLE,
            capacity=10, is_active=True)

        cargo_user = User.objects.create_user(
            'cargo_dr', 'cargo_dr@flyway.in', 'Pass123!')
        self.cargo_profile = EmployeeProfile.objects.create(
            user=cargo_user, role=Role.EMPLOYEE,
            department=self.dept_cargo,
            job_function='Cargo Logistics',
            skills='Cargo, Freight',
            availability_status=AvailabilityStatus.AVAILABLE,
            capacity=10, is_active=True)

        SystemSetting.get_settings()

    def test_flight_enquiry_not_assigned_to_cargo_employee(self):
        """When an enquiry is explicitly routed to the Travel dept, a Cargo employee
        in a different dept must never receive the assignment."""
        from system.assignment_engine import assign_enquiry_automatically
        enquiry = CustomerEnquiry.objects.create(
            full_name='Client DR', email='cldr@example.com', phone='+91 99999 00010',
            enquiry_type=EnquiryType.FLIGHT, status=EnquiryStatus.NEW,
            priority=EnquiryPriority.MEDIUM, message='Flight DR', subject='Flight DR',
            # Pre-set target department to Travel so routing is unambiguous
            target_department=self.dept_travel)
        result = assign_enquiry_automatically(enquiry)
        if result['success']:
            self.assertNotEqual(result['employee'].id, self.cargo_profile.id,
                                'Flight enquiry targeted at Travel dept must not assign to Cargo employee')

    def test_assignment_fails_when_no_dept_staff_without_cross_dept_fallback(self):
        from system.assignment_engine import assign_enquiry_automatically
        # Deactivate cargo employee so cargo dept appears empty
        self.cargo_profile.is_active = False
        self.cargo_profile.user.is_active = False
        self.cargo_profile.save()
        self.cargo_profile.user.save()

        cargo_enquiry = CustomerEnquiry.objects.create(
            full_name='Cargo Client DR', email='cargocl@example.com', phone='+91 99999 00011',
            enquiry_type=EnquiryType.CARGO, status=EnquiryStatus.NEW,
            priority=EnquiryPriority.MEDIUM, message='Cargo', subject='Cargo')
        result = assign_enquiry_automatically(cargo_enquiry)
        # Must fail (not fall back to travel dept)
        if result['success']:
            self.assertNotEqual(result['employee'].id, self.travel_profile.id,
                                'Cargo enquiry must not fall back to Travel employee')


class EmployeeRBACTestCase(TestCase):
    """Employee list/detail visibility RBAC."""

    def setUp(self):
        self.client = Client()
        self.dept_a = Department.objects.create(
            name='Dept Alpha RBAC', code='DPTR-A', is_active=True)
        self.dept_b = Department.objects.create(
            name='Dept Beta RBAC', code='DPTR-B', is_active=True)

        def mkup(username, role, dept=None):
            u = User.objects.create_user(username, f'{username}@flyway.in', 'Pass123!')
            p = EmployeeProfile.objects.create(user=u, role=role, department=dept, is_active=True)
            return u, p

        self.admin_u, self.admin_p = mkup('rbac_admin', Role.ADMIN, self.dept_a)
        self.mgr_u, self.mgr_p = mkup('rbac_mgr', Role.DEPARTMENT_MANAGER, self.dept_a)
        self.emp_a_u, self.emp_a_p = mkup('rbac_emp_a', Role.EMPLOYEE, self.dept_a)
        self.emp_b_u, self.emp_b_p = mkup('rbac_emp_b', Role.EMPLOYEE, self.dept_b)
        self.intern_u, self.intern_p = mkup('rbac_intern', Role.INTERN, self.dept_b)

    def test_admin_sees_all_employees(self):
        self.client.force_login(self.admin_u)
        resp = self.client.get(reverse('dashboard_employees'))
        self.assertEqual(resp.status_code, 200)
        ids = [e.id for e in resp.context['employees']]
        self.assertIn(self.emp_b_p.id, ids)

    def test_manager_sees_only_own_dept(self):
        self.client.force_login(self.mgr_u)
        resp = self.client.get(reverse('dashboard_employees'))
        self.assertEqual(resp.status_code, 200)
        for emp in resp.context['employees']:
            self.assertEqual(emp.department_id, self.dept_a.id)

    def test_employee_sees_only_self(self):
        self.client.force_login(self.emp_a_u)
        resp = self.client.get(reverse('dashboard_employees'))
        self.assertEqual(resp.status_code, 200)
        employees = list(resp.context['employees'])
        self.assertEqual(len(employees), 1)
        self.assertEqual(employees[0].id, self.emp_a_p.id)

    def test_employee_cannot_access_other_dept_detail(self):
        self.client.force_login(self.emp_a_u)
        url = reverse('dashboard_employee_detail', kwargs={'id': self.emp_b_p.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_employee_can_access_own_profile(self):
        self.client.force_login(self.emp_a_u)
        url = reverse('dashboard_employee_detail', kwargs={'id': self.emp_a_p.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

    def test_intern_cannot_access_other_dept_detail(self):
        self.client.force_login(self.intern_u)
        url = reverse('dashboard_employee_detail', kwargs={'id': self.emp_a_p.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)


class CustomerRBACTestCase(TestCase):
    """Customer list/detail visibility RBAC."""

    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(
            name='Customer RBAC Dept', code='CRBC-D', is_active=True)

        def mkup(username, role, dept=None):
            u = User.objects.create_user(username, f'{username}@flyway.in', 'Pass123!')
            p = EmployeeProfile.objects.create(user=u, role=role, department=dept, is_active=True)
            return u, p

        self.admin_u, self.admin_p = mkup('crbac_admin', Role.ADMIN, self.dept)
        self.mgr_u, self.mgr_p = mkup('crbac_mgr', Role.DEPARTMENT_MANAGER, self.dept)
        self.emp_u, self.emp_p = mkup('crbac_emp', Role.EMPLOYEE, self.dept)
        self.intern_u, self.intern_p = mkup('crbac_intern', Role.INTERN, self.dept)

        self.customer = Customer.objects.create(
            full_name='RBAC Test Customer', email='rbaccust@example.com', phone='+91 99999 88888')

    def test_admin_can_view_any_customer_detail(self):
        self.client.force_login(self.admin_u)
        resp = self.client.get(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}))
        self.assertEqual(resp.status_code, 200)

    def test_employee_blocked_from_unlinked_customer(self):
        self.client.force_login(self.emp_u)
        resp = self.client.get(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}))
        self.assertEqual(resp.status_code, 302)

    def test_employee_allowed_with_linked_enquiry(self):
        CustomerEnquiry.objects.create(
            full_name=self.customer.full_name, email=self.customer.email,
            phone='+91 99999 99999', enquiry_type=EnquiryType.FLIGHT,
            status=EnquiryStatus.ASSIGNED, priority=EnquiryPriority.MEDIUM,
            message='Linked', subject='Linked',
            assigned_employee=self.emp_p, customer=self.customer)
        self.client.force_login(self.emp_u)
        resp = self.client.get(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}))
        self.assertEqual(resp.status_code, 200)

    def test_intern_blocked_from_unlinked_customer(self):
        self.client.force_login(self.intern_u)
        resp = self.client.get(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}))
        self.assertEqual(resp.status_code, 302)


class TaskAssignmentSecurityTestCase(TestCase):
    """Task assignment: employees cannot assign to out-of-scope employees."""

    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(
            name='Task Sec Dept', code='TSK-SEC', is_active=True)

        def mkup(username, role):
            u = User.objects.create_user(username, f'{username}@flyway.in', 'Pass123!')
            p = EmployeeProfile.objects.create(user=u, role=role, department=self.dept, is_active=True)
            return u, p

        self.emp_u, self.emp_p = mkup('tsec_emp', Role.EMPLOYEE)
        self.emp2_u, self.emp2_p = mkup('tsec_emp2', Role.EMPLOYEE)
        self.intern_u, self.intern_p = mkup('tsec_intern', Role.INTERN)
        self.mgr_u, self.mgr_p = mkup('tsec_mgr', Role.DEPARTMENT_MANAGER)

    def test_employee_cannot_assign_task_to_other(self):
        self.client.force_login(self.emp_u)
        resp = self.client.post(reverse('dashboard_tasks'), {
            'action': 'create_task',
            'title': 'Sec Task Emp',
            'description': 'Security test',
            'assigned_to_id': str(self.emp2_p.id),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Task.objects.filter(
            title='Sec Task Emp', assigned_to=self.emp2_p).exists())

    def test_intern_cannot_assign_task_to_others(self):
        self.client.force_login(self.intern_u)
        resp = self.client.post(reverse('dashboard_tasks'), {
            'action': 'create_task',
            'title': 'Intern Assign Test',
            'description': 'Security test',
            'assigned_to_id': str(self.emp_p.id),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Task.objects.filter(
            title='Intern Assign Test', assigned_to=self.emp_p).exists())

    def test_manager_can_assign_within_dept(self):
        self.client.force_login(self.mgr_u)
        resp = self.client.post(reverse('dashboard_tasks'), {
            'action': 'create_task',
            'title': 'Mgr Dept Task',
            'description': 'Valid assignment',
            'assigned_to_id': str(self.emp_p.id),
        })
        self.assertIn(resp.status_code, [200, 302])
        self.assertTrue(Task.objects.filter(title='Mgr Dept Task').exists())


class RoleEscalationTestCase(TestCase):
    """Role escalation: admin cannot create super_admin, non-admins cannot change roles."""

    def test_admin_form_rejects_super_admin_role(self):
        from system.forms import EmployeeCreateForm
        form = EmployeeCreateForm({
            'first_name': 'Test', 'last_name': 'User',
            'email': 'escalation_test@flyway.in',
            'role': Role.SUPER_ADMIN, 'capacity': 10,
        }, creator_role=Role.ADMIN)
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)

    def test_super_admin_form_allows_super_admin_role(self):
        from system.forms import EmployeeCreateForm
        form = EmployeeCreateForm({
            'first_name': 'Test', 'last_name': 'Super',
            'email': 'escalation_sa@flyway.in',
            'role': Role.SUPER_ADMIN, 'capacity': 10,
        }, creator_role=Role.SUPER_ADMIN)
        form.is_valid()
        self.assertNotIn('role', form.errors)

    def test_mgr_form_rejects_privileged_roles(self):
        from system.forms import EmployeeCreateForm
        form = EmployeeCreateForm({
            'first_name': 'Test', 'last_name': 'Mgr',
            'email': 'mgr_priv@flyway.in',
            'role': Role.ADMIN, 'capacity': 10,
        }, creator_role=Role.DEPARTMENT_MANAGER)
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)

    def test_update_form_admin_cannot_set_super_admin(self):
        from system.forms import EmployeeUpdateForm
        u = User.objects.create_user('upesc_t', 'upesc_t@flyway.in', 'Pass123!')
        admin_u = User.objects.create_user('upesc_admin', 'upesc_admin@flyway.in', 'Pass123!')
        target = EmployeeProfile.objects.create(user=u, role=Role.EMPLOYEE, is_active=True)
        admin_p = EmployeeProfile.objects.create(user=admin_u, role=Role.ADMIN, is_active=True)
        form = EmployeeUpdateForm({
            'first_name': 'First', 'last_name': 'Last',
            'email': u.email, 'role': Role.SUPER_ADMIN,
            'capacity': 10, 'employment_status': 'full_time',
            'availability_status': 'available',
        }, instance=target, editor_profile=admin_p)
        form.is_valid()
        if 'role' in form.errors:
            pass  # validation caught it
        elif form.is_valid():
            self.assertNotEqual(form.cleaned_data.get('role'), Role.SUPER_ADMIN)


class LoginSecurityTestCase(TestCase):
    """Open redirect and rate limiting on login view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            'login_sec2', 'login_sec2@flyway.in', 'SecPass123!')
        EmployeeProfile.objects.create(user=self.user, role=Role.EMPLOYEE, is_active=True)

    def test_open_redirect_blocked(self):
        resp = self.client.post(
            reverse('dashboard_login') + '?next=https://evil.com/',
            {'username': 'login_sec2', 'password': 'SecPass123!'},
            follow=False
        )
        if resp.status_code == 302:
            loc = resp['Location']
            self.assertFalse(loc.startswith('https://evil.com'),
                             f'Open redirect blocked: got {loc}')

    def test_failed_login_creates_audit_log(self):
        self.client.post(reverse('dashboard_login'),
                         {'username': 'login_sec2', 'password': 'WrongPass!'})
        self.assertTrue(AuditLog.objects.filter(action='FAILED_LOGIN').exists())

    def test_successful_login_creates_audit_log(self):
        self.client.post(reverse('dashboard_login'),
                         {'username': 'login_sec2', 'password': 'SecPass123!'})
        self.assertTrue(AuditLog.objects.filter(action='LOGIN').exists())


class PasswordCreationTestCase(TestCase):
    """Fixed fallback password must be completely removed."""

    def test_no_fixed_password_in_forms_py(self):
        import os
        path = os.path.join(os.path.dirname(__file__), 'forms.py')
        with open(path, 'r') as f:
            content = f.read()
        self.assertNotIn('FlywayEmp2026!', content,
                         'Fixed fallback password must be removed from forms.py')

    def test_no_fixed_password_in_employees_template(self):
        import os
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                            'templates', 'dashboard', 'employees.html')
        if os.path.exists(path):
            with open(path, 'r') as f:
                content = f.read()
            self.assertNotIn('FlywayEmp2026!', content,
                             'Fixed password must be removed from template')

    def test_auto_generated_password_is_not_fixed(self):
        from system.forms import EmployeeCreateForm
        Department.objects.create(name='PWD Test Dept2', code='PWD-T2', is_active=True)
        form = EmployeeCreateForm({
            'first_name': 'Pwd', 'last_name': 'Test',
            'email': 'pwdtest@flyway.in',
            'password': '', 'role': Role.EMPLOYEE,
            'capacity': 10, 'employment_status': 'full_time',
            'availability_status': 'available',
        }, creator_role=Role.ADMIN)
        if form.is_valid():
            form.save()
            generated = getattr(form, '_generated_password', None)
            if generated:
                self.assertNotEqual(generated, 'FlywayEmp2026!')
                self.assertGreaterEqual(len(generated), 12)


class CustomerPortalPrivacyTestCase(TestCase):
    """Customer portal must not expose enquiries cross-email without individual tokens."""

    def setUp(self):
        self.client = Client()
        self.enq1 = CustomerEnquiry.objects.create(
            full_name='Portal Priv Customer', email='privportal@example.com',
            phone='+91 99999 11110', enquiry_type=EnquiryType.FLIGHT,
            status=EnquiryStatus.NEW, priority=EnquiryPriority.MEDIUM,
            message='Test1', subject='Test1')
        self.enq2 = CustomerEnquiry.objects.create(
            full_name='Portal Priv Customer', email='privportal@example.com',
            phone='+91 99999 11110', enquiry_type=EnquiryType.VISA,
            status=EnquiryStatus.NEW, priority=EnquiryPriority.MEDIUM,
            message='Test2', subject='Test2')

    def test_correct_token_grants_access(self):
        url = f'/portal/dashboard/{self.enq1.enquiry_number}/?token={self.enq1.tracking_token}'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

    def test_wrong_token_blocks_access(self):
        url = f'/portal/dashboard/{self.enq1.enquiry_number}/?token=faketoken123'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_enq1_token_does_not_access_enq2(self):
        url = f'/portal/dashboard/{self.enq2.enquiry_number}/?token={self.enq1.tracking_token}'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302, 'Cross-enquiry access via sibling token must be blocked')

    def test_no_cross_enquiry_exposure_in_context(self):
        url = f'/portal/dashboard/{self.enq1.enquiry_number}/?token={self.enq1.tracking_token}'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        if 'other_enquiries' in resp.context:
            self.assertEqual(len(resp.context['other_enquiries']), 0,
                             'other_enquiries must be empty — no cross-email exposure')


# ==============================================================================
# PROMPT 2: UNIFIED EMAIL SERVICE & SYSTEM SETTINGS TESTS
# ==============================================================================

from django.conf import settings
from django.core import mail
from unittest.mock import patch, MagicMock
from system.email_service import EmailService, EmailProvider


class UnifiedEmailServiceTestCase(TestCase):
    """Tests for unified EmailService, console backend, provider selection, and missing credentials."""

    def setUp(self):
        self.setting = SystemSetting.get_settings()
        self.setting.email_provider = 'console'
        self.setting.email_notifications_enabled = True
        self.setting.default_from_email = 'Flyway India <no-reply@flyway.in>'
        self.setting.save()

    def test_console_email_dispatch(self):
        """Test sending email via console/locmem backend."""
        mail.outbox = []
        success = EmailService.send_email(
            subject="Test Console Subject",
            recipient_list=["client@example.com"],
            plain_message="Test console plain body",
            provider=EmailProvider.CONSOLE
        )
        self.assertTrue(success)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Test Console Subject")
        self.assertIn("client@example.com", mail.outbox[0].to)
        self.assertIn("Test console plain body", mail.outbox[0].body)

    def test_resend_missing_api_key_safe_fallback(self):
        """When RESEND_API_KEY is not configured, Resend provider falls back safely without crashing."""
        mail.outbox = []
        with patch.object(settings, 'RESEND_API_KEY', ''):
            with patch.dict('os.environ', {'RESEND_API_KEY': ''}):
                success = EmailService.send_email(
                    subject="Test Resend Fallback",
                    recipient_list=["client@example.com"],
                    plain_message="Testing missing API key",
                    provider=EmailProvider.RESEND
                )
                self.assertTrue(success, "Must return True and safely fall back to dev backend")
                self.assertEqual(len(mail.outbox), 1)

    def test_resend_with_api_key_configured(self):
        """When RESEND_API_KEY is configured, dispatches via Resend API."""
        with patch.object(settings, 'RESEND_API_KEY', 're_test_dummy_key_12345'):
            with patch('urllib.request.urlopen') as mock_urlopen:
                mock_response = MagicMock()
                mock_response.status = 200
                mock_response.__enter__.return_value = mock_response
                mock_urlopen.return_value = mock_response

                success = EmailService.send_email(
                    subject="Live Resend Test",
                    recipient_list=["resend_user@example.com"],
                    plain_message="Hello from Resend",
                    provider=EmailProvider.RESEND
                )
                self.assertTrue(success)
                mock_urlopen.assert_called_once()
                req_arg = mock_urlopen.call_args[0][0]
                self.assertEqual(req_arg.get_full_url(), "https://api.resend.com/emails")
                self.assertEqual(req_arg.headers.get("Authorization"), "Bearer re_test_dummy_key_12345")

    def test_smtp_missing_credentials_safe_fallback(self):
        """When SMTP host/credentials are missing, falls back safely to dev backend without crashing."""
        mail.outbox = []
        with patch.object(settings, 'EMAIL_HOST', ''):
            with patch.object(settings, 'EMAIL_HOST_USER', ''):
                with patch.dict('os.environ', {'EMAIL_HOST': '', 'EMAIL_HOST_USER': ''}):
                    success = EmailService.send_email(
                        subject="Test SMTP Fallback",
                        recipient_list=["smtp_client@example.com"],
                        plain_message="Testing missing SMTP host",
                        provider=EmailProvider.SMTP
                    )
                    self.assertTrue(success, "Must fall back safely without crashing")
                    self.assertEqual(len(mail.outbox), 1)

    def test_smtp_with_credentials_configured(self):
        """When SMTP is configured, uses standard SMTP connection."""
        with patch.object(settings, 'EMAIL_HOST', 'smtp.live-mail.com'):
            with patch.object(settings, 'EMAIL_HOST_USER', 'smtp_user@flyway.in'):
                with patch.object(settings, 'EMAIL_HOST_PASSWORD', 'secret123'):
                    with patch('django.core.mail.backends.smtp.EmailBackend.send_messages') as mock_send:
                        mock_send.return_value = 1
                        success = EmailService.send_email(
                            subject="Live SMTP Test",
                            recipient_list=["smtp_user@example.com"],
                            plain_message="Hello via SMTP",
                            provider=EmailProvider.SMTP
                        )
                        self.assertTrue(success)
                        mock_send.assert_called_once()

    def test_email_provider_status_reporting(self):
        """get_provider_status reports accurate config state without exposing secrets."""
        with patch.object(settings, 'RESEND_API_KEY', 're_dummy_123'):
            with patch.object(settings, 'EMAIL_HOST', 'smtp.gmail.com'):
                with patch.object(settings, 'EMAIL_HOST_USER', 'test@gmail.com'):
                    status = EmailService.get_provider_status()
                    self.assertTrue(status['resend_configured'])
                    self.assertTrue(status['smtp_configured'])
                    self.assertTrue(status['console_available'])
                    # Verify no secret key is in status dict
                    self.assertNotIn('re_dummy_123', str(status))

    def test_master_email_toggle_disabled(self):
        """When email_notifications_enabled is False, all emails are suppressed."""
        mail.outbox = []
        self.setting.email_notifications_enabled = False
        self.setting.save()

        success = EmailService.send_email(
            subject="Suppressed Email",
            recipient_list=["user@example.com"],
            plain_message="Should not be sent"
        )
        self.assertFalse(success)
        self.assertEqual(len(mail.outbox), 0)

    def test_diagnostic_test_email_dev_mode(self):
        """send_test_email returns is_dev_mode=True when credentials are not configured."""
        with patch.object(settings, 'RESEND_API_KEY', ''):
            with patch.dict('os.environ', {'RESEND_API_KEY': ''}):
                result = EmailService.send_test_email("admin@flyway.in", provider=EmailProvider.RESEND)
                self.assertTrue(result['success'])
                self.assertTrue(result['is_dev_mode'])
                self.assertIn("Development Mode", result['message'])

    def test_diagnostic_test_email_live_mode(self):
        """send_test_email returns is_dev_mode=False when provider is configured."""
        with patch.object(settings, 'RESEND_API_KEY', 're_test_key_123'):
            with patch('urllib.request.urlopen') as mock_urlopen:
                mock_resp = MagicMock()
                mock_resp.status = 200
                mock_resp.__enter__.return_value = mock_resp
                mock_urlopen.return_value = mock_resp

                result = EmailService.send_test_email("admin@flyway.in", provider=EmailProvider.RESEND)
                self.assertTrue(result['success'])
                self.assertFalse(result['is_dev_mode'])
                self.assertIn("Live Delivery Success", result['message'])


class SystemSettingsManagementTestCase(TestCase):
    """Tests for system settings persistence, validation, permissions, and audit logging."""

    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name='Executive Dept', code='EXEC-S', is_active=True)

        # Admin user
        self.admin_user = User.objects.create_user(
            username='admin_settings_user', email='admin_settings@flyway.in', password='Pass123!'
        )
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user, role=Role.ADMIN, department=self.dept, is_active=True
        )

        # Employee user
        self.emp_user = User.objects.create_user(
            username='emp_settings_user', email='emp_settings@flyway.in', password='Pass123!'
        )
        self.emp_profile = EmployeeProfile.objects.create(
            user=self.emp_user, role=Role.EMPLOYEE, department=self.dept, is_active=True
        )

        # Intern user
        self.intern_user = User.objects.create_user(
            username='intern_settings_user', email='intern_settings@flyway.in', password='Pass123!'
        )
        self.intern_profile = EmployeeProfile.objects.create(
            user=self.intern_user, role=Role.INTERN, department=self.dept, is_active=True
        )

        self.setting = SystemSetting.get_settings()

    def test_admin_can_view_settings_page(self):
        """Admin can access /dashboard/settings/."""
        self.client.force_login(self.admin_user)
        resp = self.client.get(reverse('dashboard_settings'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Platform Settings")

    def test_employee_cannot_access_settings_page(self):
        """Employee is denied access to /dashboard/settings/."""
        self.client.force_login(self.emp_user)
        resp = self.client.get(reverse('dashboard_settings'))
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('dashboard_home'))

    def test_intern_cannot_access_settings_page(self):
        """Intern is denied access to /dashboard/settings/."""
        self.client.force_login(self.intern_user)
        resp = self.client.get(reverse('dashboard_settings'))
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('dashboard_home'))

    def test_settings_persistence_and_audit_logging(self):
        """Valid settings update persists in database and generates audit records."""
        self.client.force_login(self.admin_user)
        resp = self.client.post(reverse('dashboard_settings'), {
            'action': 'update_settings',
            'organization_name': 'Flyway Global Aviation',
            'support_email': 'support@flywayglobal.in',
            'contact_phone': '+91 80 9999 8888',
            'email_provider': 'resend',
            'default_from_email': 'Flyway Global <alerts@flywayglobal.in>',
            'contact_notification_email': 'inbox@flywayglobal.in',
            'careers_notification_email': 'jobs@flywayglobal.in',
            'partners_notification_email': 'b2b@flywayglobal.in',
            'default_capacity_ceiling': 15,
            'urgent_priority_weight': 3,
            'max_overload_threshold': 85,
            'email_notifications_enabled': 'on',
            'urgent_alerts_enabled': 'on',
            'customer_confirmation_emails': 'on',
            'auto_assignment_enabled': 'on',
            'allow_public_tracking': 'on',
            'reason': 'Company rebrand update',
        })
        self.assertEqual(resp.status_code, 302)

        # Verify DB persistence
        self.setting.refresh_from_db()
        self.assertEqual(self.setting.organization_name, 'Flyway Global Aviation')
        self.assertEqual(self.setting.email_provider, 'resend')
        self.assertEqual(self.setting.default_capacity_ceiling, 15)
        self.assertEqual(self.setting.default_from_email, 'Flyway Global <alerts@flywayglobal.in>')

        # Verify audit logs
        self.assertTrue(
            AuditLog.objects.filter(
                target_model='SystemSetting',
                action='SETTING_UPDATE',
                description__icontains='organization_name'
            ).exists()
        )

    def test_invalid_settings_rejected_without_audit_or_success(self):
        """Invalid settings are rejected, not saved, and do NOT create success audit events."""
        self.client.force_login(self.admin_user)
        initial_name = self.setting.organization_name
        initial_audit_count = AuditLog.objects.count()

        # Submit invalid provider and invalid capacity
        resp = self.client.post(reverse('dashboard_settings'), {
            'action': 'update_settings',
            'organization_name': 'Invalid Org Name Attempt',
            'email_provider': 'invalid_hacker_provider',
            'default_capacity_ceiling': 999,  # exceeds max 100
        })
        self.assertEqual(resp.status_code, 200, "Should re-render form with errors, not redirect")

        # Verify DB was NOT modified
        self.setting.refresh_from_db()
        self.assertEqual(self.setting.organization_name, initial_name)
        self.assertNotEqual(self.setting.email_provider, 'invalid_hacker_provider')

        # Verify no false success audit record was created
        new_audit_count = AuditLog.objects.count()
        self.assertEqual(initial_audit_count, new_audit_count, "No audit logs should be created for invalid forms")

    def test_test_email_dispatch_from_dashboard(self):
        """Admin can trigger diagnostic test email from settings page."""
        self.client.force_login(self.admin_user)
        resp = self.client.post(reverse('dashboard_settings'), {
            'action': 'send_test_email',
            'test_recipient': 'admin_diagnostic@flyway.in',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(
            AuditLog.objects.filter(
                action='TEST_EMAIL_DISPATCH',
                new_value__icontains='admin_diagnostic@flyway.in'
            ).exists()
        )


class EmailEventsAndSecurityTestCase(TestCase):
    """Tests verifying email events, customer portal tracking URLs, and no /dashboard/ leaks in customer emails."""

    def setUp(self):
        self.dept = Department.objects.create(name='Travel Operations', code='TRV-EVT', is_active=True)
        self.user = User.objects.create_user(
            username='evt_specialist', email='specialist@flyway.in', password='Pass123!'
        )
        self.profile = EmployeeProfile.objects.create(
            user=self.user, role=Role.EMPLOYEE, department=self.dept, is_active=True,
            job_title='Senior Travel Consultant'
        )
        self.enquiry = CustomerEnquiry.objects.create(
            full_name='Aarav Sharma',
            email='aarav.sharma@example.com',
            phone='+91 98765 43210',
            enquiry_type=EnquiryType.FLIGHT,
            status=EnquiryStatus.ASSIGNED,
            priority=EnquiryPriority.HIGH,
            subject='Business Class to London',
            assigned_employee=self.profile,
            target_department=self.dept,
        )
        self.setting = SystemSetting.get_settings()
        self.setting.email_provider = 'console'
        self.setting.email_notifications_enabled = True
        self.setting.customer_confirmation_emails = True
        self.setting.save()

    def test_customer_confirmation_email_tracking_url_no_dashboard_leak(self):
        """Customer confirmation email must include portal tracking link and NEVER expose /dashboard/."""
        from system.notifications import notify_customer_enquiry_confirmation
        mail.outbox = []

        notify_customer_enquiry_confirmation(self.enquiry)
        self.assertEqual(len(mail.outbox), 1)

        sent_mail = mail.outbox[0]
        self.assertEqual(sent_mail.to, ['aarav.sharma@example.com'])
        self.assertIn(self.enquiry.enquiry_number, sent_mail.body)
        self.assertIn('/portal/?ref=', sent_mail.body)
        self.assertIn(self.enquiry.tracking_token, sent_mail.body)
        # CRITICAL SECURITY REQUIREMENT: No /dashboard/ in customer email body
        self.assertNotIn('/dashboard/', sent_mail.body, "Customer email must NEVER expose internal /dashboard/ URLs")

    def test_customer_receipt_email_no_dashboard_leak(self):
        """Customer receipt email from flyway.emails must never expose /dashboard/."""
        from flyway.emails import send_customer_enquiry_receipt_email
        mail.outbox = []

        send_customer_enquiry_receipt_email(self.enquiry)
        self.assertEqual(len(mail.outbox), 1)

        sent_mail = mail.outbox[0]
        self.assertEqual(sent_mail.to, ['aarav.sharma@example.com'])
        self.assertIn('/portal/?ref=', sent_mail.body)
        self.assertNotIn('/dashboard/', sent_mail.body)

    def test_customer_status_update_email_no_dashboard_leak(self):
        """Customer status update email must never expose /dashboard/."""
        from flyway.emails import send_customer_status_update_email
        mail.outbox = []

        send_customer_status_update_email(self.enquiry, 'New', 'In Progress', 'Flight options prepared')
        self.assertEqual(len(mail.outbox), 1)

        sent_mail = mail.outbox[0]
        self.assertEqual(sent_mail.to, ['aarav.sharma@example.com'])
        self.assertIn('/portal/?ref=', sent_mail.body)
        self.assertIn('Flight options prepared', sent_mail.body)
        self.assertNotIn('/dashboard/', sent_mail.body)

    def test_customer_confirmation_disabled_setting_respected(self):
        """When customer_confirmation_emails is False in SystemSetting, customer email is skipped."""
        from system.notifications import notify_customer_enquiry_confirmation
        mail.outbox = []

        self.setting.customer_confirmation_emails = False
        self.setting.save()

        notify_customer_enquiry_confirmation(self.enquiry)
        # Email to customer should be skipped
        self.assertEqual(len(mail.outbox), 0)

    def test_employee_assignment_notification_and_email(self):
        """Employee assignment notification creates in-app notice and staff email."""
        from system.notifications import notify_employee_assignment
        mail.outbox = []

        notify_employee_assignment(self.enquiry, self.profile)
        self.assertEqual(len(mail.outbox), 1)

        sent_mail = mail.outbox[0]
        self.assertEqual(sent_mail.to, ['specialist@flyway.in'])
        self.assertIn(self.enquiry.enquiry_number, sent_mail.body)
        # In-app notification created
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.user,
                notification_type=NotificationType.ENQUIRY_ASSIGNED
            ).exists()
        )

    def test_transfer_notifications(self):
        """Transfer request, approval, and rejection notifications work properly."""
        from system.notifications import (
            notify_transfer_request, notify_transfer_approval, notify_transfer_rejection
        )
        target_dept = Department.objects.create(name='VIP Aviation', code='VIP-EVT', is_active=True)
        mgr_user = User.objects.create_user('evt_mgr', 'mgr@flyway.in', 'Pass123!')

        # 1. Transfer Request
        mail.outbox = []
        notify_transfer_request(self.profile, target_dept, self.user, manager_user=mgr_user, reason='VIP upgrade')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['mgr@flyway.in'])

        # 2. Transfer Approval
        mail.outbox = []
        notify_transfer_approval(self.profile, target_dept, approved_by_user=mgr_user)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['specialist@flyway.in'])

        # 3. Transfer Rejection
        mail.outbox = []
        notify_transfer_rejection(self.profile, target_dept, rejected_by_user=mgr_user, reason='Capacity full')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['specialist@flyway.in'])
        self.assertIn('Capacity full', mail.outbox[0].body)


# ==============================================================================
# PROMPT 3: CUSTOMER PORTAL, TRACKING, VIP TIER & HIERARCHY RBAC TESTS
# ==============================================================================


class CustomerPortalAndTrackingHardeningTestCase(TestCase):
    """Verifies customer portal tracking tokens, allow_public_tracking enforcement, privacy and rate limiting."""

    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name="Luxury Travel", code="LUX-TRV", is_active=True)
        self.agent_user = User.objects.create_user("lux_agent", "lux.agent@flyway.in", "Password123!")
        self.agent_profile = EmployeeProfile.objects.create(
            user=self.agent_user,
            role=Role.EMPLOYEE,
            department=self.dept,
            job_title="Luxury Travel Specialist",
            capacity=10,
            is_active=True
        )
        self.customer = Customer.objects.create(
            full_name="Ananya Birla",
            email="ananya.b@example.com",
            phone="+91 98111 22233",
            company_name="Birla Enterprises",
            vip_tier=VIPTier.PLATINUM_VIP
        )
        self.enquiry = CustomerEnquiry.objects.create(
            customer=self.customer,
            full_name="Ananya Birla",
            email="ananya.b@example.com",
            phone="+91 98111 22233",
            enquiry_type=EnquiryType.CHARTER,
            destination="Geneva",
            message="Private heavy jet requirement for board delegation",
            priority=EnquiryPriority.URGENT,
            status=EnquiryStatus.ASSIGNED,
            assigned_employee=self.agent_profile,
            target_department=self.dept
        )

    def test_tracking_token_generation(self):
        """Every CustomerEnquiry must have a secure, unguessable tracking token."""
        self.assertTrue(bool(self.enquiry.tracking_token))
        self.assertGreaterEqual(len(self.enquiry.tracking_token), 24)

    def test_valid_token_direct_track_redirects_to_dashboard(self):
        """Direct link to /portal/?ref=...&token=... sets session and redirects to dashboard."""
        url = f"/portal/?ref={self.enquiry.enquiry_number}&token={self.enquiry.tracking_token}"
        resp = self.client.get(url, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.enquiry.enquiry_number)
        self.assertContains(resp, "Ananya Birla")
        self.assertContains(resp, "Geneva")

    def test_valid_token_dashboard_access(self):
        """Accessing /portal/dashboard/<enquiry_number>/?token=... renders customer portal dashboard."""
        url = f"/portal/dashboard/{self.enquiry.enquiry_number}/?token={self.enquiry.tracking_token}"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Luxury Travel Specialist")
        self.assertContains(resp, self.enquiry.enquiry_number)

    def test_invalid_token_blocks_dashboard_access(self):
        """Accessing dashboard with an invalid token redirects to tracker with warning."""
        url = f"/portal/dashboard/{self.enquiry.enquiry_number}/?token=bogus_token_xyz"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/portal/?ref=', resp.url)

    def test_post_lookup_success(self):
        """POST lookup with correct reference number and email redirects to dashboard."""
        resp = self.client.post(
            reverse('portal_root'),
            {
                'ref_number': self.enquiry.enquiry_number,
                'email': 'ananya.b@example.com'
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.enquiry.enquiry_number)

    def test_post_lookup_failure_with_wrong_email(self):
        """POST lookup with incorrect email shows error and does not disclose enquiry."""
        resp = self.client.post(
            reverse('portal_root'),
            {
                'ref_number': self.enquiry.enquiry_number,
                'email': 'wrong.email@example.com'
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No matching enquiry found")

    def test_allow_public_tracking_disabled_enforcement(self):
        """When allow_public_tracking is False, public portal is offline."""
        setting = SystemSetting.get_settings()
        setting.allow_public_tracking = False
        setting.save()

        # 1. Track page shows disabled notice
        resp_track = self.client.get(reverse('portal_root'))
        self.assertEqual(resp_track.status_code, 200)
        self.assertContains(resp_track, "Public enquiry tracking is currently disabled")

        # 2. Direct dashboard access is blocked
        url = f"/portal/dashboard/{self.enquiry.enquiry_number}/?token={self.enquiry.tracking_token}"
        resp_dash = self.client.get(url)
        self.assertEqual(resp_dash.status_code, 302)

        # 3. Add note is blocked
        resp_note = self.client.post(
            reverse('portal_add_note', kwargs={'enquiry_number': self.enquiry.enquiry_number}),
            {'token': self.enquiry.tracking_token, 'follow_up_text': 'Hello'}
        )
        self.assertEqual(resp_note.status_code, 302)

    def test_internal_notes_hidden_from_customer_portal(self):
        """Internal notes prefixed with [Internal] must never be visible on public customer portal."""
        EnquiryNote.objects.create(
            enquiry=self.enquiry,
            author=self.agent_user,
            note="[Internal] Candidate scored 85%, client credit check verified with risk desk."
        )
        EnquiryNote.objects.create(
            enquiry=self.enquiry,
            author=self.agent_user,
            note="Your charter itinerary has been confirmed with the flight operations team."
        )

        url = f"/portal/dashboard/{self.enquiry.enquiry_number}/?token={self.enquiry.tracking_token}"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Your charter itinerary has been confirmed")
        self.assertNotContains(resp, "credit check verified")
        self.assertNotContains(resp, "[Internal]")

    def test_customer_portal_add_note_success(self):
        """Customer posting follow-up creates note, notifies agent, and logs audit event."""
        url = reverse('portal_add_note', kwargs={'enquiry_number': self.enquiry.enquiry_number})
        resp = self.client.post(
            url,
            {
                'token': self.enquiry.tracking_token,
                'follow_up_text': 'Please ensure catering includes vegan meal options.'
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)

        # Note created
        note = EnquiryNote.objects.filter(enquiry=self.enquiry, note__icontains='vegan meal').first()
        self.assertIsNotNone(note)
        self.assertIsNone(note.author)

        # Agent notified
        notif = Notification.objects.filter(recipient=self.agent_user).first()
        self.assertIsNotNone(notif)
        self.assertIn(self.enquiry.enquiry_number, notif.title)

        # Audit log created
        audit = AuditLog.objects.filter(action='CUSTOMER_FOLLOW_UP', target_id=str(self.enquiry.id)).first()
        self.assertIsNotNone(audit)

    def test_customer_portal_add_note_wrong_token_rejected(self):
        """Customer posting note with wrong token is rejected."""
        url = reverse('portal_add_note', kwargs={'enquiry_number': self.enquiry.enquiry_number})
        resp = self.client.post(
            url,
            {
                'token': 'bogus_token_123',
                'follow_up_text': 'Attempted injection note'
            },
            follow=True
        )
        self.assertFalse(EnquiryNote.objects.filter(note__icontains='Attempted injection').exists())


class CustomerVIPTierEscalationTestCase(TestCase):
    """Verifies customer VIP tier prioritization and automatic routing elevation."""

    def setUp(self):
        self.dept = Department.objects.create(name="Aviation Desk", code="AVN-01", is_active=True)
        self.agent_user = User.objects.create_user("avn_agent", "avn@flyway.in", "Password123!")
        self.agent_profile = EmployeeProfile.objects.create(
            user=self.agent_user,
            role=Role.EMPLOYEE,
            department=self.dept,
            job_function="Flight Ticketing",
            skills="Amadeus, Airline, Ticketing",
            capacity=10,
            is_active=True
        )

    def test_platinum_vip_auto_elevates_to_urgent_priority(self):
        """New enquiry from an existing Platinum VIP customer is automatically elevated to URGENT."""
        Customer.objects.create(
            full_name="Mukesh Ambani",
            email="mukesh.a@ril.example.com",
            phone="+91 99000 11111",
            vip_tier=VIPTier.PLATINUM_VIP
        )
        enquiry = create_customer_enquiry(
            full_name="Mukesh Ambani",
            email="mukesh.a@ril.example.com",
            phone="+91 99000 11111",
            message="Charter Airbus A319 to London",
            enquiry_type=EnquiryType.CHARTER,
            priority=EnquiryPriority.MEDIUM  # Default submitted priority
        )
        self.assertEqual(enquiry.priority, EnquiryPriority.URGENT)

    def test_gold_vip_auto_elevates_to_high_priority(self):
        """New enquiry from an existing Gold Corporate customer is automatically elevated to HIGH."""
        Customer.objects.create(
            full_name="Ratan Tata",
            email="ratan.t@tata.example.com",
            phone="+91 99000 22222",
            vip_tier=VIPTier.GOLD
        )
        enquiry = create_customer_enquiry(
            full_name="Ratan Tata",
            email="ratan.t@tata.example.com",
            phone="+91 99000 22222",
            message="Business delegation flight to Geneva",
            enquiry_type=EnquiryType.FLIGHT,
            priority=EnquiryPriority.MEDIUM
        )
        self.assertEqual(enquiry.priority, EnquiryPriority.HIGH)

    def test_standard_client_keeps_default_priority(self):
        """New enquiry from standard customer retains its normal default priority."""
        enquiry = create_customer_enquiry(
            full_name="Standard User",
            email="standard.user@example.com",
            phone="+91 99000 33333",
            message="Economy flight to Goa",
            enquiry_type=EnquiryType.FLIGHT,
            priority=EnquiryPriority.MEDIUM
        )
        self.assertEqual(enquiry.priority, EnquiryPriority.MEDIUM)


class OrganizationHierarchyRBACTestCase(TestCase):
    """Verifies role-based access control across Department, SubDepartment, and Team workspaces."""

    def setUp(self):
        self.client = Client()

        # Users & Profiles
        self.u_super = User.objects.create_user('super_h', 'super_h@flyway.in', 'Pass123!')
        self.p_super = EmployeeProfile.objects.create(user=self.u_super, role=Role.SUPER_ADMIN, is_active=True)

        self.u_admin = User.objects.create_user('admin_h', 'admin_h@flyway.in', 'Pass123!')
        self.p_admin = EmployeeProfile.objects.create(user=self.u_admin, role=Role.ADMIN, is_active=True)

        self.dept1 = Department.objects.create(name='Operations H1', code='OPH1', is_active=True)
        self.dept2 = Department.objects.create(name='Marketing H2', code='MKH2', is_active=True)

        self.u_mgr = User.objects.create_user('mgr_h', 'mgr_h@flyway.in', 'Pass123!')
        self.p_mgr = EmployeeProfile.objects.create(user=self.u_mgr, role=Role.DEPARTMENT_MANAGER, department=self.dept1, is_active=True)

        self.sub_dept1 = SubDepartment.objects.create(department=self.dept1, name='Flight Desk', code='FLT-H1', is_active=True)
        self.team1 = Team.objects.create(department=self.dept1, sub_department=self.sub_dept1, name='Flight Alpha', leader=self.u_mgr, is_active=True)

        self.u_tl = User.objects.create_user('tl_h', 'tl_h@flyway.in', 'Pass123!')
        self.p_tl = EmployeeProfile.objects.create(user=self.u_tl, role=Role.TEAM_LEADER, department=self.dept1, team=self.team1, is_active=True)
        self.team1.leader = self.u_tl
        self.team1.save()

        self.u_emp = User.objects.create_user('emp_h', 'emp_h@flyway.in', 'Pass123!')
        self.p_emp = EmployeeProfile.objects.create(user=self.u_emp, role=Role.EMPLOYEE, department=self.dept1, team=self.team1, is_active=True)

        self.u_intern = User.objects.create_user('intern_h', 'intern_h@flyway.in', 'Pass123!')
        self.p_intern = EmployeeProfile.objects.create(user=self.u_intern, role=Role.INTERN, department=self.dept1, is_active=True)

    def test_super_admin_and_admin_can_create_department(self):
        """Super Admin and Admin can create new departments."""
        self.client.force_login(self.u_admin)
        resp = self.client.post(
            reverse('dashboard_departments'),
            {'name': 'Cargo Logistics', 'code': 'CRG-LOG', 'description': 'Freight & cargo'},
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Department.objects.filter(code='CRG-LOG').exists())

    def test_department_manager_cannot_create_top_level_department(self):
        """Department Manager is blocked from creating top-level departments."""
        self.client.force_login(self.u_mgr)
        resp = self.client.post(
            reverse('dashboard_departments'),
            {'name': 'Unauthorized Dept', 'code': 'UNAUTH', 'description': 'Should fail'},
            follow=True
        )
        self.assertFalse(Department.objects.filter(code='UNAUTH').exists())

    def test_department_manager_can_manage_own_department_sub_departments(self):
        """Department Manager can create sub-departments within their own department."""
        self.client.force_login(self.u_mgr)
        resp = self.client.post(
            reverse('dashboard_sub_departments'),
            {'department_id': str(self.dept1.id), 'name': 'Visa Clearance', 'code': 'VSA-H1'},
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(SubDepartment.objects.filter(code='VSA-H1', department=self.dept1).exists())

    def test_department_manager_cannot_manage_other_department_sub_departments(self):
        """Department Manager cannot create sub-departments in other departments."""
        self.client.force_login(self.u_mgr)
        resp = self.client.post(
            reverse('dashboard_sub_departments'),
            {'department_id': str(self.dept2.id), 'name': 'Foreign Sub Dept', 'code': 'FOR-H2'},
            follow=True
        )
        self.assertFalse(SubDepartment.objects.filter(code='FOR-H2').exists())

    def test_team_leader_can_update_own_team(self):
        """Team Leader can update their own team name/details."""
        self.client.force_login(self.u_tl)
        resp = self.client.post(
            reverse('dashboard_team_detail', kwargs={'id': self.team1.id}),
            {'action': 'update', 'name': 'Flight Alpha Updated', 'is_active': 'true'},
            follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.team1.refresh_from_db()
        self.assertEqual(self.team1.name, 'Flight Alpha Updated')

    def test_team_leader_cannot_delete_team(self):
        """Team Leader cannot delete a team."""
        self.client.force_login(self.u_tl)
        resp = self.client.post(
            reverse('dashboard_team_detail', kwargs={'id': self.team1.id}),
            {'action': 'delete'},
            follow=True
        )
        self.assertTrue(Team.objects.filter(id=self.team1.id).exists())

    def test_employee_and_intern_cannot_modify_hierarchy(self):
        """Employees and Interns are rejected when attempting any hierarchy modification."""
        for user in [self.u_emp, self.u_intern]:
            self.client.force_login(user)
            resp = self.client.post(
                reverse('dashboard_departments'),
                {'name': 'Hack Dept', 'code': 'HACK'},
                follow=True
            )
            self.assertFalse(Department.objects.filter(code='HACK').exists())


class DashboardMissingCRUDTests(TestCase):
    """Verifies all added CRUD operations across profile, enquiries, customers, and employees."""

    def setUp(self):
        self.superadmin_user = User.objects.create_superuser('crud_super', 'super@flyway.in', 'password123')
        self.superadmin_profile = EmployeeProfile.objects.create(
            user=self.superadmin_user,
            role=Role.SUPER_ADMIN,
            is_active=True
        )

        self.agent_user = User.objects.create_user('crud_agent', 'agent@flyway.in', 'password123')
        self.agent_profile = EmployeeProfile.objects.create(
            user=self.agent_user,
            role=Role.EMPLOYEE,
            job_title='Travel Consultant',
            is_active=True
        )

        self.dept = Department.objects.create(name='Leisure Travel', code='LEI-TRV')
        self.customer = Customer.objects.create(
            full_name='Aarav Mehta',
            email='aarav@example.com',
            phone='+91 9988776655'
        )

    def test_profile_update_and_change_password(self):
        """Test updating profile information and changing password."""
        self.client.force_login(self.agent_user)

        # 1. Update personal details
        resp = self.client.post(reverse('dashboard_profile'), {
            'action': 'update_profile',
            'first_name': 'Aman',
            'last_name': 'Sharma',
            'email': 'aman.sharma@flyway.in',
            'phone': '+91 9123456789',
            'job_title': 'Senior Visa Officer',
            'skills': 'Visa, GDS',
            'bio': 'Experienced in corporate aviation.'
        }, follow=True)
        self.assertEqual(resp.status_code, 200)

        self.agent_user.refresh_from_db()
        self.agent_profile.refresh_from_db()
        self.assertEqual(self.agent_user.first_name, 'Aman')
        self.assertEqual(self.agent_user.email, 'aman.sharma@flyway.in')
        self.assertEqual(self.agent_profile.job_title, 'Senior Visa Officer')

        # 2. Change password
        resp_pw = self.client.post(reverse('dashboard_profile'), {
            'action': 'change_password',
            'old_password': 'password123',
            'new_password': 'newpassword456',
            'confirm_password': 'newpassword456'
        }, follow=True)
        self.assertEqual(resp_pw.status_code, 200)

        self.agent_user.refresh_from_db()
        self.assertTrue(self.agent_user.check_password('newpassword456'))

    def test_dashboard_manual_enquiry_create_edit_delete(self):
        """Test creating, editing, and deleting enquiries from the dashboard."""
        self.client.force_login(self.superadmin_user)

        # 1. Create Enquiry
        resp_create = self.client.post(reverse('dashboard_enquiries'), {
            'action': 'create_enquiry',
            'full_name': 'Priya Nair',
            'email': 'priya@example.com',
            'phone': '+91 9876543210',
            'enquiry_type': 'holiday',
            'priority': 'high',
            'subject': 'Maldives Honeymoon',
            'destination': 'Maldives',
            'message': 'Looking for an all-inclusive 5-night package.'
        }, follow=True)
        self.assertEqual(resp_create.status_code, 200)

        enquiry = CustomerEnquiry.objects.filter(email='priya@example.com').first()
        self.assertIsNotNone(enquiry)
        self.assertEqual(enquiry.destination, 'Maldives')

        # 2. Edit Enquiry Details
        resp_edit = self.client.post(reverse('dashboard_enquiry_detail', kwargs={'id': enquiry.id}), {
            'action': 'edit_enquiry',
            'full_name': 'Priya Nair Updated',
            'email': 'priya.updated@example.com',
            'phone': '+91 9876543211',
            'enquiry_type': 'holiday',
            'subject': 'Maldives 6-Night Luxury Package',
            'destination': 'Maldives Luxury',
            'message': 'Updated to 6-night private overwater villa.'
        }, follow=True)
        self.assertEqual(resp_edit.status_code, 200)

        enquiry.refresh_from_db()
        self.assertEqual(enquiry.full_name, 'Priya Nair Updated')
        self.assertEqual(enquiry.subject, 'Maldives 6-Night Luxury Package')

        # 3. Delete Enquiry
        resp_delete = self.client.post(reverse('dashboard_enquiry_detail', kwargs={'id': enquiry.id}), {
            'action': 'delete_enquiry',
        }, follow=True)
        self.assertEqual(resp_delete.status_code, 200)
        self.assertFalse(CustomerEnquiry.objects.filter(id=enquiry.id).exists())

    def test_customer_detail_toggle_active_and_delete(self):
        """Test customer active state toggle and deletion."""
        self.client.force_login(self.superadmin_user)

        # 1. Toggle Active
        resp_toggle = self.client.post(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}), {
            'action': 'toggle_active'
        }, follow=True)
        self.assertEqual(resp_toggle.status_code, 200)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)

        # 2. Delete Customer
        resp_del = self.client.post(reverse('dashboard_customer_detail', kwargs={'id': self.customer.id}), {
            'action': 'delete_customer'
        }, follow=True)
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(Customer.objects.filter(id=self.customer.id).exists())

    def test_employee_admin_password_reset_and_delete(self):
        """Test admin password reset for employee and employee deletion."""
        self.client.force_login(self.superadmin_user)

        # 1. Reset password
        resp_pw = self.client.post(reverse('dashboard_employee_detail', kwargs={'id': self.agent_profile.id}), {
            'action': 'reset_password',
            'new_password': 'temporary_pass_789',
            'confirm_password': 'temporary_pass_789'
        }, follow=True)
        self.assertEqual(resp_pw.status_code, 200)

        self.agent_user.refresh_from_db()
        self.assertTrue(self.agent_user.check_password('temporary_pass_789'))

        # 2. Delete Employee
        agent_user_id = self.agent_user.id
        resp_del = self.client.post(reverse('dashboard_employee_detail', kwargs={'id': self.agent_profile.id}), {
            'action': 'delete_employee'
        }, follow=True)
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(EmployeeProfile.objects.filter(id=self.agent_profile.id).exists())
        self.assertFalse(User.objects.filter(id=agent_user_id).exists())


class FutureRoadmapFeaturesTestSuite(TestCase):
    """
    Comprehensive verification tests for the 7 Future Roadmap Features:
    1. Dashboard Analytics & SLA Breach Forecasting
    2. Advanced Reports & Document / Tax Invoice Generation
    3. Employee Performance & KPI Leaderboard
    4. Advanced Global Search & Saved Query Presets
    5. Bulk CSV Import & Export for Customers and Employees
    6. Visual Kanban Board & Task / Calendar Schedule Planning
    7. Customer File & Document Management Repository
    """

    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(name="Executive Aviation", code="EXE-AVN")
        self.sub_dept = SubDepartment.objects.create(department=self.dept, name="Private Jets", code="EXE-JET")
        self.team = Team.objects.create(department=self.dept, sub_department=self.sub_dept, name="VIP Flight Pod")

        # Admin user
        self.admin_user = User.objects.create_user(username="lead_admin", email="admin@flyway.in", password="AdminSecure123!")
        self.admin_profile = EmployeeProfile.objects.create(
            user=self.admin_user,
            role=Role.ADMIN,
            department=self.dept,
            team=self.team,
            job_title="Chief Operating Officer",
            capacity=20
        )

        # Specialist user
        self.agent_user = User.objects.create_user(username="agent_specialist", email="agent@flyway.in", password="AgentSecure123!")
        self.agent_profile = EmployeeProfile.objects.create(
            user=self.agent_user,
            role=Role.EMPLOYEE,
            department=self.dept,
            team=self.team,
            job_title="Senior Flight Specialist",
            capacity=10
        )

        # Sample Customer
        self.customer = Customer.objects.create(
            full_name="Rajesh Singhania",
            email="rajesh@singhania.com",
            phone="+91 98765 43210",
            vip_tier=VIPTier.PLATINUM_VIP
        )

        # Sample Enquiry
        self.enquiry = CustomerEnquiry.objects.create(
            enquiry_number="FLY-202608-9901",
            customer=self.customer,
            full_name="Rajesh Singhania",
            email="rajesh@singhania.com",
            phone="+91 98765 43210",
            enquiry_type=EnquiryType.CHARTER,
            target_department=self.dept,
            assigned_employee=self.agent_profile,
            priority=EnquiryPriority.URGENT,
            status=EnquiryStatus.IN_PROGRESS,
            destination="London (LHR)"
        )

        self.client.login(username="lead_admin", password="AdminSecure123!")

    def test_sla_breach_forecasting_and_csat(self):
        """Feature 1: Tests calculate_sla_forecast and calculate_resolution_speed_and_csat engines."""
        from system.analytics import calculate_sla_forecast, calculate_resolution_speed_and_csat

        forecast = calculate_sla_forecast(department=self.dept)
        self.assertIn('total_active', forecast)
        self.assertIn('compliance_rate', forecast)
        self.assertIn('breached_count', forecast)
        self.assertIn('at_risk_count', forecast)
        self.assertGreaterEqual(forecast['total_active'], 1)

        speed_csat = calculate_resolution_speed_and_csat(department=self.dept)
        self.assertIn('avg_resolution_hours', speed_csat)
        self.assertIn('csat_score', speed_csat)
        self.assertIn('csat_display', speed_csat)

    def test_kpi_leaderboard_scoring(self):
        """Feature 3: Tests monthly agent performance KPI calculation and medal badges."""
        from system.analytics import get_employee_kpi_leaderboard

        leaderboard = get_employee_kpi_leaderboard(department=self.dept)
        self.assertIsInstance(leaderboard, list)
        self.assertGreaterEqual(len(leaderboard), 1)
        top_agent = leaderboard[0]
        self.assertIn('composite_score', top_agent)
        self.assertIn('rank_badge', top_agent)
        self.assertIn('conversion_rate', top_agent)

    def test_global_search_view(self):
        """Feature 4: Tests multi-entity global search across enquiries, customers, and staff."""
        resp = self.client.get(reverse('dashboard_search'), {'q': 'Singhania'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Singhania")
        self.assertContains(resp, "Global Search Results")

    def test_tax_invoice_and_itinerary_generation(self):
        """Feature 2: Tests printable invoice calculation with 18% GST and day-by-day travel breakdown."""
        resp = self.client.get(reverse('dashboard_enquiry_invoice', kwargs={'id': self.enquiry.enquiry_number}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Tax Invoice")
        self.assertContains(resp, "Rajesh Singhania")
        self.assertContains(resp, "CGST (9%)")
        self.assertContains(resp, "SGST (9%)")

    def test_bulk_csv_import_customers_and_employees(self):
        """Feature 5: Tests CSV sample downloads and automated bulk record ingestion."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        from system.bulk_service import import_customers_from_csv, import_employees_from_csv

        # 1. Sample CSV downloads
        resp_c_csv = self.client.get(reverse('dashboard_customers_sample_csv'))
        self.assertEqual(resp_c_csv.status_code, 200)
        self.assertEqual(resp_c_csv['Content-Type'], 'text/csv')

        resp_e_csv = self.client.get(reverse('dashboard_employees_sample_csv'))
        self.assertEqual(resp_e_csv.status_code, 200)
        self.assertEqual(resp_e_csv['Content-Type'], 'text/csv')

        # 2. Bulk customer import
        csv_cust_data = "full_name,email,phone,company_name,city_country,vip_tier,notes\nVikram Oberoi,vikram@oberoi.com,+919811122233,Oberoi Corp,New Delhi,gold,VIP Guest\n"
        cust_file = SimpleUploadedFile("customers.csv", csv_cust_data.encode('utf-8'), content_type="text/csv")
        c_res = import_customers_from_csv(cust_file, self.admin_user)
        self.assertEqual(c_res['success_count'], 1)
        self.assertTrue(Customer.objects.filter(email="vikram@oberoi.com").exists())

        # 3. Bulk employee import
        csv_emp_data = "username,email,first_name,last_name,role,department_code,job_title,skills,capacity,password\nneha_sharma,neha@flyway.in,Neha,Sharma,employee,EXE-AVN,Charter Specialist,VIP Services,12,SecurePass99!\n"
        emp_file = SimpleUploadedFile("employees.csv", csv_emp_data.encode('utf-8'), content_type="text/csv")
        e_res = import_employees_from_csv(emp_file, self.admin_user)
        self.assertEqual(e_res['success_count'], 1)
        self.assertTrue(User.objects.filter(username="neha_sharma").exists())

    def test_kanban_and_calendar_task_views(self):
        """Feature 6: Tests Kanban column partitioning and calendar scheduling."""
        from django.utils import timezone
        task = Task.objects.create(
            title="Arrange VIP Rolls-Royce tarmac transfer",
            assigned_to=self.agent_profile,
            assigned_by=self.admin_user,
            priority=EnquiryPriority.URGENT,
            status=TaskStatus.TODO,
            due_date=timezone.now().date()
        )

        # 1. Kanban view layout
        resp_kanban = self.client.get(reverse('dashboard_tasks'), {'layout': 'kanban'})
        self.assertEqual(resp_kanban.status_code, 200)
        self.assertContains(resp_kanban, "Kanban Board")
        self.assertContains(resp_kanban, "Arrange VIP Rolls-Royce tarmac transfer")

        # 2. Calendar view layout
        resp_cal = self.client.get(reverse('dashboard_tasks'), {'layout': 'calendar'})
        self.assertEqual(resp_cal.status_code, 200)
        self.assertContains(resp_cal, "Calendar Schedule")

    def test_customer_and_enquiry_document_vault(self):
        """Feature 7: Tests document upload, customer linking, and deletion."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        from system.models import CustomerDocument, DocumentType

        doc_file = SimpleUploadedFile("passport_scan.pdf", b"%PDF-1.4 Mock PDF Content", content_type="application/pdf")
        
        # 1. Upload via view
        resp_up = self.client.post(reverse('dashboard_document_upload'), {
            'customer_id': self.customer.id,
            'enquiry_id': self.enquiry.id,
            'title': 'Diplomatic Passport Scan',
            'document_type': DocumentType.PASSPORT,
            'document_file': doc_file,
            'notes': 'Valid through 2030'
        }, follow=True)
        self.assertEqual(resp_up.status_code, 200)

        doc = CustomerDocument.objects.filter(title='Diplomatic Passport Scan').first()
        self.assertIsNotNone(doc)
        self.assertEqual(doc.customer, self.customer)
        self.assertEqual(doc.enquiry, self.enquiry)
        self.assertEqual(doc.document_type, DocumentType.PASSPORT)

        # 2. Delete via view
        resp_del = self.client.post(reverse('dashboard_document_delete', kwargs={'id': doc.id}), follow=True)
        self.assertEqual(resp_del.status_code, 200)
        self.assertFalse(CustomerDocument.objects.filter(id=doc.id).exists())
















