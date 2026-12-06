from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.engagement.models import Favourite, Feedback, SearchHistory
from apps.hospital.demo_seed import seed_demo_hospital
from apps.hospital.models import Department, Location

User = get_user_model()


class EngagementAndAccountsTests(APITestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)
        self.main_gate = Location.objects.get(hospital=self.hospital, code='G-MAIN-ENT')
        self.opd_dept = Department.objects.get(hospital=self.hospital, code='OPD')
        self.lab_dept = Department.objects.get(hospital=self.hospital, code='LAB')

        self.user_a = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='strong-password-123',
            prefers_wheelchair=True,
        )
        self.user_b = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='strong-password-123',
        )
        self.admin_user = User.objects.create_user(
            username='admin_staff',
            email='admin@example.com',
            password='strong-password-123',
            role=User.Role.ADMIN,
            is_staff=True,
        )

    def test_register_and_login_pages_and_preferences_api(self):
        reg_resp = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'charlie',
                'email': 'charlie@example.com',
                'password': 'StrongPassword!99',
                'password_confirm': 'StrongPassword!99',
                'prefers_wheelchair': '1',
                'prefers_voice': '1',
            },
        )
        self.assertEqual(reg_resp.status_code, 302)
        charlie = User.objects.get(username='charlie')
        self.assertTrue(charlie.prefers_wheelchair)
        self.assertTrue(charlie.prefers_voice)

        me_url = reverse('accounts_api:me')
        me_resp = self.client.get(me_url)
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['username'], 'charlie')

        patch_resp = self.client.patch(me_url, {'prefers_voice': False}, format='json')
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        charlie.refresh_from_db()
        self.assertFalse(charlie.prefers_voice)

    def test_favourites_require_auth_and_enforce_owner_isolation(self):
        fav_url = reverse('engagement_api:favourite_list_create')
        unauth = self.client.get(fav_url)
        self.assertEqual(unauth.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_login(self.user_a)
        created = self.client.post(fav_url, {'department': self.opd_dept.pk}, format='json')
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        fav_id = created.data['id']

        listed = self.client.get(fav_url)
        self.assertEqual(len(listed.data), 1)

        # User B cannot delete User A's favourite
        self.client.force_login(self.user_b)
        forbidden_del = self.client.delete(
            reverse('engagement_api:favourite_delete', kwargs={'pk': fav_id})
        )
        self.assertEqual(forbidden_del.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Favourite.objects.filter(pk=fav_id).exists())

        # User A can delete their own favourite
        self.client.force_login(self.user_a)
        ok_del = self.client.delete(
            reverse('engagement_api:favourite_delete', kwargs={'pk': fav_id})
        )
        self.assertEqual(ok_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Favourite.objects.filter(pk=fav_id).exists())

    def test_route_calculation_records_history_and_clear_works(self):
        # Anonymous session route calculation
        route_resp = self.client.post(
            reverse('navigation_api:route_calculate'),
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': self.main_gate.pk,
                'destination_department_id': self.lab_dept.pk,
                'wheelchair': True,
            },
            format='json',
        )
        self.assertEqual(route_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(SearchHistory.objects.count(), 1)

        hist_url = reverse('engagement_api:history')
        hist_resp = self.client.get(hist_url)
        self.assertEqual(hist_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(hist_resp.data), 1)
        self.assertEqual(hist_resp.data[0]['route_mode'], 'WHEELCHAIR')

        del_resp = self.client.delete(hist_url)
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(SearchHistory.objects.count(), 0)

    def test_feedback_submission_validation_and_admin_listing(self):
        fb_url = reverse('engagement_api:feedback')

        # Anonymous user cannot list feedback
        self.assertEqual(self.client.get(fb_url).status_code, status.HTTP_403_FORBIDDEN)

        # Invalid rating rejected
        bad = self.client.post(
            fb_url,
            {
                'hospital': self.hospital.pk,
                'category': Feedback.Category.ACCESSIBILITY,
                'rating': 9,
                'message': 'Test',
            },
            format='json',
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid submission succeeds
        ok = self.client.post(
            fb_url,
            {
                'hospital': self.hospital.pk,
                'category': Feedback.Category.ACCESSIBILITY,
                'rating': 5,
                'related_location': self.main_gate.pk,
                'message': 'Ramp signage at main entrance was very clear.',
            },
            format='json',
        )
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)

        # Admin can list feedback
        self.client.force_login(self.admin_user)
        admin_list = self.client.get(fb_url)
        self.assertEqual(admin_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(admin_list.data), 1)

    def test_saved_and_feedback_pages_render(self):
        self.assertEqual(self.client.get(reverse('engagement:saved')).status_code, 200)
        self.assertEqual(self.client.get(reverse('engagement:feedback')).status_code, 200)

        fb = Feedback(hospital=self.hospital, rating=5, message='')
        with self.assertRaises(ValidationError):
            fb.full_clean()
