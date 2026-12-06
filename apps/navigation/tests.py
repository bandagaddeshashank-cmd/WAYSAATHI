from django.core.management import call_command
from django.test import TestCase

from apps.hospital.demo_seed import seed_demo_hospital
from apps.hospital.models import Connection, Department, Floor, Hospital, Location
from apps.navigation.engine import (
    EmergencyDepartmentNotConfiguredError,
    InvalidLocationError,
    NoAccessibleRouteError,
    RouteNotFoundError,
    build_hospital_graph,
    find_emergency_route,
    find_shortest_path,
)
from apps.navigation.engine.dijkstra import EMERGENCY_SAFETY_NOTICE


class DemoSeedAndDijkstraTests(TestCase):
    def setUp(self):
        self.hospital = seed_demo_hospital(reset=True)
        self.graph = build_hospital_graph(self.hospital.pk)
        self.nodes_by_code = {
            loc.code: loc for loc in Location.objects.filter(hospital=self.hospital)
        }

    def test_demo_seed_contains_all_ten_required_departments_and_three_floors(self):
        self.assertEqual(self.hospital.data_status, Hospital.DataStatus.DEMO)
        self.assertEqual(self.hospital.floors.count(), 3)

        expected_departments = {
            'OPD',
            'ICU',
            'Pharmacy',
            'Emergency',
            'Laboratory',
            'X-ray',
            'Billing',
            'Reception',
            'Cafeteria',
            'Washroom',
        }
        actual_names = set(
            Department.objects.filter(hospital=self.hospital).values_list('name', flat=True)
        )
        self.assertEqual(actual_names, expected_departments)
        self.assertIsNotNone(self.hospital.emergency_department)
        self.assertEqual(self.hospital.emergency_department.name, 'Emergency')

    def test_seed_management_command_is_idempotent(self):
        call_command('seed_demo_hospital')
        self.assertEqual(Hospital.objects.filter(code=self.hospital.code).count(), 1)
        self.assertEqual(Department.objects.filter(hospital=self.hospital).count(), 10)

    def test_normal_shortest_path_uses_stairs_when_shorter_and_wheelchair_excludes_stairs(self):
        start_id = self.nodes_by_code['G-MAIN-ENT'].pk
        lab_id = self.nodes_by_code['F1-LAB'].pk

        normal_route = find_shortest_path(self.graph, start_id, lab_id, wheelchair=False)
        normal_codes = [n.code for n in normal_route.nodes]
        self.assertEqual(normal_route.mode, 'NORMAL')
        self.assertIn('G-STR-A', normal_codes)
        self.assertIn('F1-STR-A', normal_codes)
        self.assertEqual(normal_route.total_distance_meters, 68.0)
        self.assertEqual(normal_route.floors_traversed, (0, 1))

        wheelchair_route = find_shortest_path(self.graph, start_id, lab_id, wheelchair=True)
        wc_codes = [n.code for n in wheelchair_route.nodes]
        self.assertEqual(wheelchair_route.mode, 'WHEELCHAIR')
        self.assertNotIn('G-STR-A', wc_codes)
        self.assertNotIn('F1-STR-A', wc_codes)
        self.assertIn('G-ELV-A', wc_codes)
        self.assertIn('F1-ELV-A', wc_codes)
        self.assertEqual(wheelchair_route.total_distance_meters, 75.0)

    def test_wheelchair_route_uses_accessible_ramp_when_optimal(self):
        recep_id = self.nodes_by_code['G-RECEP'].pk
        cafe_id = self.nodes_by_code['F1-CAFE'].pk

        wc_route = find_shortest_path(self.graph, recep_id, cafe_id, wheelchair=True)
        wc_codes = [n.code for n in wc_route.nodes]
        self.assertIn('G-RMP-A', wc_codes)
        self.assertIn('F1-RMP-A', wc_codes)
        self.assertEqual(wc_route.total_distance_meters, 62.0)
        self.assertTrue(
            any('ramp' in step.instruction_text.lower() for step in wc_route.instructions)
        )

    def test_multi_floor_three_floor_routing_to_icu(self):
        start_id = self.nodes_by_code['G-MAIN-ENT'].pk
        icu_id = self.nodes_by_code['F2-ICU'].pk

        wc_route = find_shortest_path(self.graph, start_id, icu_id, wheelchair=True)
        self.assertEqual(wc_route.floors_traversed, (0, 1, 2))
        self.assertEqual(wc_route.nodes[-1].code, 'F2-ICU')
        self.assertGreater(wc_route.estimated_time_seconds, 0)
        self.assertEqual(wc_route.instructions[-1].direction_icon, 'arrive')

    def test_turn_instructions_detect_left_right_and_coalesce_straight(self):
        # G-MAIN-ENT (80,320) -> G-COR-W (240,320) -> G-RECEP (240,140)
        # Moving East (+x), turning North (-y) is a LEFT turn in SVG screen coordinates.
        start_id = self.nodes_by_code['G-MAIN-ENT'].pk
        recep_id = self.nodes_by_code['G-RECEP'].pk

        route = find_shortest_path(self.graph, start_id, recep_id, wheelchair=True)
        icons = [step.direction_icon for step in route.instructions]
        self.assertEqual(icons, ['straight', 'left', 'arrive'])
        self.assertIn('Turn left', route.instructions[1].instruction_text)

        # G-MAIN-ENT (80,320) -> G-COR-W (240,320) -> G-PHARM (240,500)
        # Moving East (+x), turning South (+y) is a RIGHT turn in SVG screen coordinates.
        pharm_id = self.nodes_by_code['G-PHARM'].pk
        pharm_route = find_shortest_path(self.graph, start_id, pharm_id, wheelchair=True)
        self.assertEqual(
            [step.direction_icon for step in pharm_route.instructions],
            ['straight', 'right', 'arrive'],
        )
        self.assertIn('Turn right', pharm_route.instructions[1].instruction_text)

    def test_same_start_and_destination_returns_single_arrival_step(self):
        recep_id = self.nodes_by_code['G-RECEP'].pk
        route = find_shortest_path(self.graph, recep_id, recep_id)
        self.assertEqual(route.total_distance_meters, 0.0)
        self.assertEqual(len(route.instructions), 1)
        self.assertIn('already at', route.instructions[0].instruction_text.lower())

    def test_emergency_routing_from_second_floor_includes_safety_notice(self):
        icu_id = self.nodes_by_code['F2-ICU'].pk
        route = find_emergency_route(self.hospital.pk, icu_id, wheelchair=True)
        self.assertTrue(route.emergency)
        self.assertEqual(route.mode, 'EMERGENCY_WHEELCHAIR')
        self.assertEqual(route.end_node.code, 'G-EMG')
        self.assertEqual(route.floors_traversed, (2, 1, 0))
        self.assertEqual(route.safety_notice, EMERGENCY_SAFETY_NOTICE)

    def test_disconnected_and_inaccessible_routes_raise_explicit_errors(self):
        ground = self.hospital.floors.get(floor_number=0)
        isolated = Location.objects.create(
            hospital=self.hospital,
            floor=ground,
            code='G-ISO',
            name='Isolated Annex',
            x=950,
            y=600,
        )
        stairs_only_room = Location.objects.create(
            hospital=self.hospital,
            floor=ground,
            code='G-STAIRS-ROOM',
            name='Stairs-Only Mezzanine',
            x=620,
            y=230,
            is_wheelchair_accessible=True,
        )
        Connection.objects.create(
            hospital=self.hospital,
            source=self.nodes_by_code['G-COR-C'],
            destination=stairs_only_room,
            distance_meters=10.0,
            connection_type=Connection.ConnectionType.STAIRS,
            is_wheelchair_accessible=False,
        )

        refreshed_graph = build_hospital_graph(self.hospital.pk)
        start_id = self.nodes_by_code['G-MAIN-ENT'].pk

        with self.assertRaises(RouteNotFoundError):
            find_shortest_path(refreshed_graph, start_id, isolated.pk)

        # Normal path works, but wheelchair must fail cleanly rather than invent a path
        normal = find_shortest_path(refreshed_graph, start_id, stairs_only_room.pk, wheelchair=False)
        self.assertEqual(normal.end_node.code, 'G-STAIRS-ROOM')

        with self.assertRaises(NoAccessibleRouteError):
            find_shortest_path(refreshed_graph, start_id, stairs_only_room.pk, wheelchair=True)

        with self.assertRaises(InvalidLocationError):
            find_shortest_path(refreshed_graph, start_id, 999999)

    def test_missing_emergency_department_raises_error(self):
        empty_hosp = Hospital.objects.create(name='No Emergency', code='no-emg')
        f0 = Floor.objects.create(hospital=empty_hosp, floor_number=0, name='Ground')
        loc = Location.objects.create(
            hospital=empty_hosp, floor=f0, code='G-ENT', name='Gate', x=50, y=50
        )
        with self.assertRaises(EmergencyDepartmentNotConfiguredError):
            find_emergency_route(empty_hosp.pk, loc.pk)
