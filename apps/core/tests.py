from django.test import TestCase
from django.urls import reverse

from apps.hospital.demo_seed import seed_demo_hospital


class HealthCheckTests(TestCase):
    def test_health_check_returns_ok(self):
        response = self.client.get(reverse('core:health_check'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'service': 'waysaathi'})


class FrontendPageTests(TestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)

    def test_home_page_renders_with_demo_badge_and_qr_resolution(self):
        resp = self.client.get(reverse('core:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Demonstration Layout Data')
        self.assertContains(resp, 'Emergency')

        qr_resp = self.client.get(reverse('core:home'), {'qr': 'WS-DEMO-RECEP'})
        self.assertEqual(qr_resp.status_code, 200)
        self.assertContains(qr_resp, 'QR Location Identified')
        self.assertContains(qr_resp, 'Reception Desk')

        bad_qr = self.client.get(reverse('core:home'), {'qr': 'INVALID-QR'})
        self.assertEqual(bad_qr.status_code, 200)
        self.assertContains(bad_qr, 'QR Code Not Recognized')

    def test_directory_page_renders_all_departments(self):
        resp = self.client.get(reverse('core:directory'))
        self.assertEqual(resp.status_code, 200)
        for name in ('OPD', 'ICU', 'Pharmacy', 'Emergency', 'Laboratory', 'X-ray', 'Billing', 'Reception', 'Cafeteria', 'Washroom'):
            self.assertContains(resp, name)

    def test_navigate_page_renders_svg_and_floor_tabs(self):
        resp = self.client.get(reverse('core:navigate'), {'qr': 'WS-DEMO-MAIN', 'wheelchair': '1'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'id="hospital-svg-map"')
        self.assertContains(resp, 'id="voice-controls-slot"')
        self.assertContains(resp, 'js/voice.js')
        self.assertContains(resp, 'Ground Floor')
        self.assertContains(resp, 'First Floor')
        self.assertContains(resp, 'Second Floor')
