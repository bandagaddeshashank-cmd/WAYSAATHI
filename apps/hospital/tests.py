from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.hospital.models import Connection, Department, Floor, Hospital, Location


class HospitalModelTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='City Care Demo Hospital',
            code='city-care-demo',
            data_status=Hospital.DataStatus.DEMO,
        )
        self.other_hospital = Hospital.objects.create(
            name='Other Hospital',
            code='other-hosp',
        )
        self.ground = Floor.objects.create(
            hospital=self.hospital,
            floor_number=0,
            name='Ground Floor',
            svg_width=1000,
            svg_height=650,
        )
        self.first = Floor.objects.create(
            hospital=self.hospital,
            floor_number=1,
            name='First Floor',
            svg_width=1000,
            svg_height=650,
        )
        self.other_floor = Floor.objects.create(
            hospital=self.other_hospital,
            floor_number=0,
            name='Ground Floor',
        )

    def test_location_auto_generates_qr_token_and_validates_bounds(self):
        loc = Location(
            hospital=self.hospital,
            floor=self.ground,
            code='G-RECEP',
            name='Main Reception',
            node_type=Location.NodeType.DEPARTMENT,
            x=150,
            y=200,
        )
        loc.full_clean()
        loc.save()
        self.assertTrue(loc.qr_token.startswith('WS-'))

        out_of_bounds = Location(
            hospital=self.hospital,
            floor=self.ground,
            code='G-OOB',
            name='Out of Bounds',
            x=1200,
            y=100,
        )
        with self.assertRaises(ValidationError):
            out_of_bounds.full_clean()

    def test_location_rejects_mismatched_hospital_floor(self):
        bad_loc = Location(
            hospital=self.hospital,
            floor=self.other_floor,
            code='G-BAD',
            name='Cross Hospital Node',
            x=100,
            y=100,
        )
        with self.assertRaises(ValidationError):
            bad_loc.full_clean()

    def test_connection_validation_and_constraints(self):
        loc_a = Location.objects.create(
            hospital=self.hospital,
            floor=self.ground,
            code='G-ELV',
            name='Ground Elevator',
            node_type=Location.NodeType.ELEVATOR,
            x=300,
            y=300,
        )
        loc_b = Location.objects.create(
            hospital=self.hospital,
            floor=self.first,
            code='F1-ELV',
            name='First Floor Elevator',
            node_type=Location.NodeType.ELEVATOR,
            x=300,
            y=300,
        )

        # Valid cross-floor elevator
        elv = Connection(
            hospital=self.hospital,
            source=loc_a,
            destination=loc_b,
            distance_meters=5.0,
            connection_type=Connection.ConnectionType.ELEVATOR,
            is_wheelchair_accessible=True,
            is_floor_transition=True,
        )
        elv.full_clean()
        elv.save()

        # Cross-floor corridor is invalid
        bad_corridor = Connection(
            hospital=self.hospital,
            source=loc_a,
            destination=loc_b,
            distance_meters=5.0,
            connection_type=Connection.ConnectionType.CORRIDOR,
            is_floor_transition=True,
        )
        with self.assertRaises(ValidationError):
            bad_corridor.full_clean()

        # Stairs cannot be wheelchair accessible
        bad_stairs = Connection(
            hospital=self.hospital,
            source=loc_a,
            destination=loc_b,
            distance_meters=8.0,
            connection_type=Connection.ConnectionType.STAIRS,
            is_wheelchair_accessible=True,
            is_floor_transition=True,
        )
        with self.assertRaises(ValidationError):
            bad_stairs.full_clean()

        # DB constraint prevents self-loop
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Connection.objects.create(
                    hospital=self.hospital,
                    source=loc_a,
                    destination=loc_a,
                    distance_meters=1.0,
                )

        # DB constraint prevents non-positive distance
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Connection.objects.create(
                    hospital=self.hospital,
                    source=loc_a,
                    destination=loc_b,
                    distance_meters=0.0,
                    connection_type=Connection.ConnectionType.RAMP,
                    is_floor_transition=True,
                )

    def test_hospital_emergency_department_validation(self):
        emg_loc = Location.objects.create(
            hospital=self.hospital,
            floor=self.ground,
            code='G-EMG',
            name='Emergency Entrance',
            node_type=Location.NodeType.DEPARTMENT,
            x=50,
            y=50,
        )
        opd = Department.objects.create(
            hospital=self.hospital,
            name='OPD',
            code='OPD',
            is_emergency=False,
        )
        emg = Department.objects.create(
            hospital=self.hospital,
            name='Emergency',
            code='EMG',
            category=Department.Category.EMERGENCY,
            is_emergency=True,
            primary_location=emg_loc,
        )

        self.hospital.emergency_department = opd
        with self.assertRaises(ValidationError):
            self.hospital.full_clean()

        self.hospital.emergency_department = emg
        self.hospital.full_clean()
        self.hospital.save()
