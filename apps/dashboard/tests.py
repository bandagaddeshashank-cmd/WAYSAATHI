from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.engagement.models import Feedback
from apps.hospital.demo_seed import seed_demo_hospital
from apps.hospital.models import Connection, Department, Hospital, Location

User = get_user_model()


class AdminDashboardTests(APITestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)
        self.ground = self.hospital.floors.get(floor_number=0)
        self.first = self.hospital.floors.get(floor_number=1)
        self.main_gate = Location.objects.get(hospital=self.hospital, code='G-MAIN-ENT')
        self.f1_cor_e = Location.objects.get(hospital=self.hospital, code='F1-COR-E')

        self.patient = User.objects.create_user(
            username='patient1',
            email='patient1@example.com',
            password='strong-password-123',
            role=User.Role.PATIENT,
        )
        self.unpermitted_staff = User.objects.create_user(
            username='staff_none',
            email='staff_none@example.com',
            password='strong-password-123',
            role=User.Role.STAFF,
        )
        self.dept_staff = User.objects.create_user(
            username='staff_dept',
            email='staff_dept@example.com',
            password='strong-password-123',
            role=User.Role.STAFF,
        )
        perms = Permission.objects.filter(
            codename__in=['view_department', 'add_department', 'view_feedback', 'change_feedback']
        )
        self.dept_staff.user_permissions.add(*perms)

        self.admin = User.objects.create_user(
            username='admin1',
            email='admin1@example.com',
            password='strong-password-123',
            role=User.Role.ADMIN,
        )

    def test_public_visitor_and_patient_cannot_access_dashboard_or_admin_apis(self):
        # Anonymous public visitor redirected to dedicated admin verification page (not patient login)
        anon_page = self.client.get(reverse('dashboard:index'))
        self.assertRedirects(anon_page, '/dashboard/verify/?next=/dashboard/', fetch_redirect_response=False)

        anon_api = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertEqual(anon_api.status_code, status.HTTP_403_FORBIDDEN)

        # Authenticated PATIENT is denied (403)
        self.client.force_login(self.patient)
        patient_page = self.client.get(reverse('dashboard:index'))
        self.assertEqual(patient_page.status_code, 403)

        patient_api = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertEqual(patient_api.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_permissions_are_strictly_scoped_and_cannot_verify_hospital_layout(self):
        # Staff with zero permissions is denied
        self.client.force_login(self.unpermitted_staff)
        self.assertEqual(self.client.get(reverse('dashboard:index')).status_code, 403)
        self.assertEqual(
            self.client.get(reverse('dashboard_api:department_list_create')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Staff with department & feedback perms can access dashboard and add department
        self.client.force_login(self.dept_staff)
        dash_resp = self.client.get(reverse('dashboard:index'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Add Department / Facility')
        self.assertNotContains(dash_resp, 'id="admin-data-status"')

        add_dept = self.client.post(
            reverse('dashboard_api:department_list_create'),
            {
                'hospital': self.hospital.pk,
                'name': 'Physiotherapy',
                'code': 'PHYSIO',
                'category': Department.Category.CLINICAL,
                'primary_location': self.f1_cor_e.pk,
            },
            format='json',
        )
        self.assertEqual(add_dept.status_code, status.HTTP_201_CREATED)

        # Staff WITHOUT location/floor permissions gets 403 on location & floor endpoints
        denied_loc = self.client.post(
            reverse('dashboard_api:location_list_create'),
            {
                'hospital': self.hospital.pk,
                'floor': self.first.pk,
                'code': 'F1-DENIED',
                'name': 'Denied Node',
                'x': 800,
                'y': 140,
            },
            format='json',
        )
        self.assertEqual(denied_loc.status_code, status.HTTP_403_FORBIDDEN)

        denied_floor = self.client.post(
            reverse('dashboard_api:floor_list_create'),
            {'hospital': self.hospital.pk, 'floor_number': 3, 'name': 'Third Floor'},
            format='json',
        )
        self.assertEqual(denied_floor.status_code, status.HTTP_403_FORBIDDEN)

        # Staff CANNOT change hospital layout verification status (admin-only)
        denied_verify = self.client.patch(
            reverse('dashboard_api:hospital_detail', kwargs={'hospital_id': self.hospital.pk}),
            {'data_status': Hospital.DataStatus.VERIFIED},
            format='json',
        )
        self.assertEqual(denied_verify.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_add_floor_location_connection_department_and_route_to_it(self):
        self.client.force_login(self.admin)

        dash_resp = self.client.get(reverse('dashboard:index'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Hospital Staff &amp; Administrator Dashboard')
        self.assertContains(dash_resp, 'id="admin-data-status"')

        # 0. Admin can add a new floor
        floor_resp = self.client.post(
            reverse('dashboard_api:floor_list_create'),
            {'hospital': self.hospital.pk, 'floor_number': 3, 'name': 'Third Floor'},
            format='json',
        )
        self.assertEqual(floor_resp.status_code, status.HTTP_201_CREATED)

        # 1. Create new map location on Floor 1
        loc_resp = self.client.post(
            reverse('dashboard_api:location_list_create'),
            {
                'hospital': self.hospital.pk,
                'floor': self.first.pk,
                'code': 'F1-CARDIO',
                'name': 'Cardiology Clinic',
                'node_type': Location.NodeType.DEPARTMENT,
                'x': 880,
                'y': 140,
                'is_wheelchair_accessible': True,
            },
            format='json',
        )
        self.assertEqual(loc_resp.status_code, status.HTTP_201_CREATED)
        cardio_loc_id = loc_resp.data['id']

        # Health check immediately flags isolated node until connected
        unhealthy = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertFalse(unhealthy.data['healthy'])
        self.assertEqual(len(unhealthy.data['isolated_nodes']), 1)

        # 2. Connect F1-COR-E <-> F1-CARDIO
        conn_resp = self.client.post(
            reverse('dashboard_api:connection_list_create'),
            {
                'hospital': self.hospital.pk,
                'source': self.f1_cor_e.pk,
                'destination': cardio_loc_id,
                'distance_meters': 12.0,
                'connection_type': Connection.ConnectionType.CORRIDOR,
                'is_wheelchair_accessible': True,
                'is_bidirectional': True,
            },
            format='json',
        )
        self.assertEqual(conn_resp.status_code, status.HTTP_201_CREATED)

        # 3. Create Cardiology department mapped to F1-CARDIO
        dept_resp = self.client.post(
            reverse('dashboard_api:department_list_create'),
            {
                'hospital': self.hospital.pk,
                'name': 'Cardiology',
                'code': 'CARDIO',
                'category': Department.Category.CLINICAL,
                'opening_hours': '09:00 AM - 05:00 PM',
                'primary_location': cardio_loc_id,
            },
            format='json',
        )
        self.assertEqual(dept_resp.status_code, status.HTTP_201_CREATED)
        cardio_dept_id = dept_resp.data['id']

        # Health check is now healthy again
        healthy = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertTrue(healthy.data['healthy'])

        # 4. Calculate wheelchair route to the newly added Cardiology department
        route_resp = self.client.post(
            reverse('navigation_api:route_calculate'),
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': self.main_gate.pk,
                'destination_department_id': cardio_dept_id,
                'wheelchair': True,
            },
            format='json',
        )
        self.assertEqual(route_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(route_resp.data['destination_location']['code'], 'F1-CARDIO')
        self.assertEqual(route_resp.data['floors_traversed'], [0, 1])

    def test_admin_can_toggle_data_status_and_triage_feedback(self):
        self.client.force_login(self.admin)

        fb = Feedback.objects.create(
            hospital=self.hospital,
            category=Feedback.Category.MAP_ERROR,
            rating=3,
            message='Check elevator signage on F1.',
        )

        fb_resp = self.client.patch(
            reverse('dashboard_api:feedback_update', kwargs={'pk': fb.pk}),
            {'status': Feedback.Status.RESOLVED},
            format='json',
        )
        self.assertEqual(fb_resp.status_code, status.HTTP_200_OK)
        fb.refresh_from_db()
        self.assertEqual(fb.status, Feedback.Status.RESOLVED)

        hosp_resp = self.client.patch(
            reverse('dashboard_api:hospital_detail', kwargs={'hospital_id': self.hospital.pk}),
            {'data_status': Hospital.DataStatus.VERIFIED},
            format='json',
        )
        self.assertEqual(hosp_resp.status_code, status.HTTP_200_OK)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.data_status, Hospital.DataStatus.VERIFIED)

    def test_admin_verify_page_ui_and_strict_authorization(self):
        verify_url = reverse('dashboard:verify')
        get_resp = self.client.get(verify_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'Administrator Verification')
        self.assertContains(get_resp, 'Secure Hospital Management Access')
        self.assertContains(get_resp, 'ADMINISTRATOR ONLY')
        self.assertContains(get_resp, 'Administrator Username or Email')
        self.assertContains(get_resp, 'Administrator Password')
        self.assertContains(get_resp, 'Verify Administrator Identity')
        self.assertContains(get_resp, 'data-password-toggle="admin_password"')
        self.assertContains(get_resp, 'js/password_toggle.js')
        # Must NOT contain patient registration links
        self.assertNotContains(get_resp, reverse('accounts:register'))
        self.assertNotContains(get_resp, 'Create a patient account')

        # Scenario B: Valid PATIENT credentials on admin verification -> 403 Access Denied
        patient_attempt = self.client.post(
            verify_url,
            {'username': 'patient1@example.com', 'password': 'strong-password-123'},
        )
        self.assertEqual(patient_attempt.status_code, 403)
        self.assertContains(patient_attempt, 'Access denied', status_code=403)
        self.assertEqual(self.client.get(reverse('dashboard:index')).status_code, 302)

        # Scenario D: Ordinary STAFF without permissions on admin verification -> 403 Access Denied
        staff_attempt = self.client.post(
            verify_url,
            {'username': 'staff_none', 'password': 'strong-password-123'},
        )
        self.assertEqual(staff_attempt.status_code, 403)
        self.assertContains(staff_attempt, 'Access denied', status_code=403)

        # Scenario F: Incorrect administrator password -> 401 rejected
        bad_pw = self.client.post(
            verify_url,
            {'username': 'admin1@example.com', 'password': 'wrong-password'},
        )
        self.assertEqual(bad_pw.status_code, 401)
        self.assertContains(bad_pw, 'Invalid administrator credentials', status_code=401)

        # Scenario C: Valid ADMIN credentials on admin verification -> granted access
        ok_resp = self.client.post(
            verify_url,
            {'username': 'admin1@example.com', 'password': 'strong-password-123', 'next': '/dashboard/'},
            follow=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertContains(ok_resp, 'Hospital Staff &amp; Administrator Dashboard')

    def test_admin_logout_button_no_cache_and_back_navigation_prevention(self):
        # Log in via dedicated Administrator Verification endpoint targeting /dashboard/
        login_resp = self.client.post(
            reverse('dashboard:verify'),
            {'username': 'admin1@example.com', 'password': 'strong-password-123', 'next': '/dashboard/'},
            follow=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'id="admin-logout-form"')
        self.assertContains(login_resp, 'Logout')
        self.assertIn('no-store', login_resp['Cache-Control'])
        self.assertEqual(login_resp['Pragma'], 'no-cache')

        # Click Dashboard Logout button (POST with CSRF -> redirects to admin verify with success message)
        logout_resp = self.client.post(
            reverse('accounts:logout'),
            {'next': reverse('dashboard:verify')},
            follow=True,
        )
        self.assertRedirects(logout_resp, reverse('dashboard:verify'))
        self.assertContains(logout_resp, 'You have been securely logged out.')

        # Scenario I: Simulated back navigation / reload after logout cannot access dashboard
        back_resp = self.client.get(reverse('dashboard:index'))
        self.assertRedirects(back_resp, '/dashboard/verify/?next=/dashboard/', fetch_redirect_response=False)

    def test_dashboard_refresh_requires_reauthentication_while_apis_work_normally(self):
        # 1. Admin verifies identity and accesses dashboard
        self.client.post(
            reverse('dashboard:verify'),
            {'username': 'admin1', 'password': 'strong-password-123', 'next': '/dashboard/'},
        )
        first_load = self.client.get(reverse('dashboard:index'))
        self.assertEqual(first_load.status_code, 200)

        # 2. Dashboard API operations work normally during the session
        health_ok = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertEqual(health_ok.status_code, status.HTTP_200_OK)

        # 3. Scenario E: Refreshing /dashboard/ displays dedicated Administrator Verification page
        refresh_resp = self.client.get(reverse('dashboard:index'), follow=True)
        self.assertRedirects(refresh_resp, '/dashboard/verify/?next=/dashboard/')
        self.assertContains(refresh_resp, 'Administrator Verification')
        self.assertContains(refresh_resp, 'ADMINISTRATOR ONLY')
        self.assertContains(refresh_resp, 'verify your administrator credentials to reload the dashboard')
        self.assertNotContains(refresh_resp, 'Create a patient account')

        # 4. Admin APIs are now blocked until admin verifies identity again
        health_blocked = self.client.get(
            reverse('dashboard_api:graph_health', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertEqual(health_blocked.status_code, status.HTTP_403_FORBIDDEN)

        # 5. Re-verifying grants access back to /dashboard/
        reverify = self.client.post(
            reverse('dashboard:verify'),
            {'username': 'admin1', 'password': 'strong-password-123', 'next': '/dashboard/'},
            follow=True,
        )
        self.assertEqual(reverify.status_code, 200)
        self.assertContains(reverify, 'Hospital Staff &amp; Administrator Dashboard')
