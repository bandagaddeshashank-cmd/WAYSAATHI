from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_patient_staff_and_admin_roles(self):
        patient = User.objects.create_user(
            username='patient1',
            email='patient1@example.com',
            password='secure-password-123',
            prefers_wheelchair=True,
        )
        self.assertEqual(patient.role, User.Role.PATIENT)
        self.assertTrue(patient.prefers_wheelchair)
        self.assertFalse(patient.is_hospital_admin)
        self.assertFalse(patient.has_dashboard_access)

        staff_user = User.objects.create_user(
            username='hosp_staff',
            email='staff@example.com',
            password='secure-password-123',
            role=User.Role.STAFF,
            is_staff=True,
        )
        # is_staff alone does NOT elevate STAFF to full hospital admin
        self.assertFalse(staff_user.is_hospital_admin)
        self.assertFalse(staff_user.has_dashboard_access)

        admin_user = User.objects.create_user(
            username='hosp_admin',
            email='admin@example.com',
            password='secure-password-123',
            role=User.Role.ADMIN,
        )
        self.assertTrue(admin_user.is_hospital_admin)
        self.assertTrue(admin_user.has_dashboard_access)

    def test_blank_emails_normalize_to_none_and_do_not_conflict(self):
        u1 = User(username='anon1', email='')
        u1.set_password('pw12345678')
        u1.full_clean()
        u1.save()

        u2 = User(username='anon2', email='')
        u2.set_password('pw12345678')
        u2.full_clean()
        u2.save()

        self.assertIsNone(u1.email)
        self.assertIsNone(u2.email)

    def test_duplicate_non_null_email_raises_integrity_error(self):
        User.objects.create_user(username='u1', email='dup@example.com', password='pw12345678')
        with self.assertRaises(IntegrityError):
            User.objects.create_user(username='u2', email='dup@example.com', password='pw12345678')


class AuthenticationSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='PatientMaya',
            email='Maya.Patel@Example.com',
            password='StrongPassword!2026',
            role=User.Role.PATIENT,
        )
        self.inactive_user = User.objects.create_user(
            username='inactive_user',
            email='inactive@example.com',
            password='StrongPassword!2026',
            is_active=False,
        )

    def test_authenticate_with_username_or_email_case_insensitive(self):
        self.assertEqual(
            authenticate(username='patientmaya', password='StrongPassword!2026'),
            self.user,
        )
        self.assertEqual(
            authenticate(username='maya.patel@example.com', password='StrongPassword!2026'),
            self.user,
        )
        self.assertIsNone(
            authenticate(username='maya.patel@example.com', password='WrongPassword')
        )
        self.assertIsNone(
            authenticate(username='inactive@example.com', password='StrongPassword!2026')
        )

    def test_login_redirect_to_originally_requested_local_url_and_blocks_open_redirect(self):
        login_url = reverse('accounts:login')

        # Valid local ?next=/saved/ redirects cleanly after email login
        ok_resp = self.client.post(
            f'{login_url}?next=/saved/',
            {'username': 'maya.patel@example.com', 'password': 'StrongPassword!2026', 'next': '/saved/'},
        )
        self.assertRedirects(ok_resp, '/saved/', fetch_redirect_response=False)

        # Logout via POST clears session
        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, '/', fetch_redirect_response=False)

        # Open redirect attempts (//evil.com and https://evil.com) fall back safely to /
        evil_protocol_rel = self.client.post(
            login_url,
            {'username': 'PatientMaya', 'password': 'StrongPassword!2026', 'next': '//evil.com'},
        )
        self.assertRedirects(evil_protocol_rel, '/', fetch_redirect_response=False)

        self.client.post(reverse('accounts:logout'))
        evil_external = self.client.post(
            login_url,
            {'username': 'PatientMaya', 'password': 'StrongPassword!2026', 'next': 'https://evil.com/phish'},
        )
        self.assertRedirects(evil_external, '/', fetch_redirect_response=False)

    def test_failed_login_shows_error_message_and_preserves_identifier(self):
        get_resp = self.client.get(reverse('accounts:login'))
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'data-password-toggle="id_password"')
        self.assertContains(get_resp, 'aria-label="Show password"')
        self.assertContains(get_resp, 'js/password_toggle.js')

        resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'maya.patel@example.com', 'password': 'WrongPassword'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid username/email or password')
        self.assertContains(resp, 'maya.patel@example.com')
