from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.hospital.demo_seed import seed_demo_hospital


class HospitalAPITests(APITestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)

    def test_list_hospitals_and_floors(self):
        h_resp = self.client.get(reverse('hospital_api:hospital_list'))
        self.assertEqual(h_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(h_resp.data), 1)
        self.assertEqual(h_resp.data[0]['data_status'], 'DEMO')

        f_resp = self.client.get(
            reverse('hospital_api:floor_list', kwargs={'hospital_id': self.hospital.pk})
        )
        self.assertEqual(f_resp.status_code, status.HTTP_200_OK)
        self.assertEqual([f['floor_number'] for f in f_resp.data], [0, 1, 2])

    def test_floor_map_payload_returns_nodes_edges_and_layout(self):
        ground = self.hospital.floors.get(floor_number=0)
        resp = self.client.get(
            reverse(
                'hospital_api:floor_map_detail',
                kwargs={'hospital_id': self.hospital.pk, 'floor_id': ground.pk},
            )
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['floor']['floor_number'], 0)
        self.assertGreater(len(resp.data['locations']), 0)
        self.assertGreater(len(resp.data['connections']), 0)
        self.assertIn('rooms', resp.data['floor']['layout_json'])

    def test_department_directory_search_and_filter(self):
        url = reverse('hospital_api:department_directory', kwargs={'hospital_id': self.hospital.pk})
        all_resp = self.client.get(url)
        self.assertEqual(all_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(all_resp.data), 10)

        q_resp = self.client.get(url, {'q': 'x-ray'})
        self.assertEqual(q_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(q_resp.data), 1)
        self.assertEqual(q_resp.data[0]['code'], 'XRAY')

        diag_resp = self.client.get(url, {'category': 'DIAGNOSTIC'})
        self.assertEqual(diag_resp.status_code, status.HTTP_200_OK)
        self.assertEqual({d['code'] for d in diag_resp.data}, {'LAB', 'XRAY'})

    def test_qr_token_lookup_case_insensitive_and_404_when_unknown(self):
        resp = self.client.get(
            reverse('hospital_api:qr_lookup', kwargs={'qr_token': 'ws-demo-main'})
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['location']['code'], 'G-MAIN-ENT')
        self.assertEqual(resp.data['hospital']['id'], self.hospital.pk)

        missing = self.client.get(
            reverse('hospital_api:qr_lookup', kwargs={'qr_token': 'WS-INVALID-999'})
        )
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)
