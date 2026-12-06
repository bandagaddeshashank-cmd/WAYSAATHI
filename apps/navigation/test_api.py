from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.hospital.demo_seed import seed_demo_hospital
from apps.hospital.models import Connection, Department, Location


class NavigationAPITests(APITestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)
        self.main_gate = Location.objects.get(hospital=self.hospital, code='G-MAIN-ENT')
        self.lab_dept = Department.objects.get(hospital=self.hospital, code='LAB')
        self.icu_dept = Department.objects.get(hospital=self.hospital, code='ICU')

    def test_route_calculate_normal_vs_wheelchair(self):
        url = reverse('navigation_api:route_calculate')

        normal_resp = self.client.post(
            url,
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': self.main_gate.pk,
                'destination_department_id': self.lab_dept.pk,
                'wheelchair': False,
            },
            format='json',
        )
        self.assertEqual(normal_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(normal_resp.data['mode'], 'NORMAL')
        self.assertEqual(normal_resp.data['total_distance_meters'], 68.0)
        self.assertEqual(normal_resp.data['floors_traversed'], [0, 1])
        self.assertEqual(len(normal_resp.data['segments_by_floor']), 2)
        self.assertEqual(normal_resp.data['data_status'], 'DEMO')

        wc_resp = self.client.post(
            url,
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': self.main_gate.pk,
                'destination_department_id': self.lab_dept.pk,
                'wheelchair': True,
            },
            format='json',
        )
        self.assertEqual(wc_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(wc_resp.data['mode'], 'WHEELCHAIR')
        self.assertEqual(wc_resp.data['total_distance_meters'], 75.0)
        node_codes = [n['code'] for n in wc_resp.data['path_nodes']]
        self.assertNotIn('G-STR-A', node_codes)
        self.assertIn('G-ELV-A', node_codes)

    def test_emergency_route_from_icu_returns_safety_notice(self):
        icu_loc = self.icu_dept.primary_location
        resp = self.client.post(
            reverse('navigation_api:route_emergency'),
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': icu_loc.pk,
                'wheelchair': True,
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data['emergency'])
        self.assertEqual(resp.data['destination_location']['code'], 'G-EMG')
        self.assertEqual(resp.data['floors_traversed'], [2, 1, 0])
        self.assertIn('does not replace official', resp.data['safety_notice'])

    def test_route_validation_and_unavailable_wheelchair_error(self):
        url = reverse('navigation_api:route_calculate')

        missing_dest = self.client.post(
            url,
            {'hospital_id': self.hospital.pk, 'start_location_id': self.main_gate.pk},
            format='json',
        )
        self.assertEqual(missing_dest.status_code, status.HTTP_400_BAD_REQUEST)

        ground = self.hospital.floors.get(floor_number=0)
        cor_c = Location.objects.get(hospital=self.hospital, code='G-COR-C')
        stairs_only = Location.objects.create(
            hospital=self.hospital,
            floor=ground,
            code='G-STAIRS-ONLY',
            name='Stairs Loft',
            x=640,
            y=230,
        )
        Connection.objects.create(
            hospital=self.hospital,
            source=cor_c,
            destination=stairs_only,
            distance_meters=9.0,
            connection_type=Connection.ConnectionType.STAIRS,
            is_wheelchair_accessible=False,
        )

        wc_blocked = self.client.post(
            url,
            {
                'hospital_id': self.hospital.pk,
                'start_location_id': self.main_gate.pk,
                'destination_location_id': stairs_only.pk,
                'wheelchair': True,
            },
            format='json',
        )
        self.assertEqual(wc_blocked.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(wc_blocked.data['code'], 'no_accessible_route')
