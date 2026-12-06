"""Configurable seed builder for the 3-floor demonstration hospital layout."""

from django.db import transaction

from apps.hospital.models import Connection, Department, Floor, Hospital, Location

DEMO_HOSPITAL_CODE = 'waysaathi-demo-general'


def _ground_layout_json() -> dict:
    return {
        'corridors': [
            {'x': 70, 'y': 295, 'w': 860, 'h': 50, 'label': 'Main Ground Corridor'},
            {'x': 215, 'y': 120, 'w': 50, 'h': 400},
            {'x': 475, 'y': 120, 'w': 50, 'h': 400},
            {'x': 735, 'y': 120, 'w': 50, 'h': 400},
        ],
        'rooms': [
            {'x': 155, 'y': 70, 'w': 170, 'h': 95, 'label': 'Reception', 'tone': 'support'},
            {'x': 415, 'y': 70, 'w': 170, 'h': 95, 'label': 'OPD Wing', 'tone': 'clinical'},
            {'x': 675, 'y': 70, 'w': 190, 'h': 95, 'label': 'Emergency', 'tone': 'emergency'},
            {'x': 155, 'y': 475, 'w': 170, 'h': 95, 'label': 'Pharmacy', 'tone': 'clinical'},
            {'x': 415, 'y': 475, 'w': 170, 'h': 95, 'label': 'Billing', 'tone': 'support'},
            {'x': 675, 'y': 475, 'w': 170, 'h': 95, 'label': 'Washroom', 'tone': 'amenity'},
            {'x': 125, 'y': 200, 'w': 70, 'h': 60, 'label': 'Ramp', 'tone': 'accessible'},
            {'x': 385, 'y': 200, 'w': 70, 'h': 60, 'label': 'Lift', 'tone': 'accessible'},
            {'x': 545, 'y': 200, 'w': 70, 'h': 60, 'label': 'Stairs', 'tone': 'neutral'},
        ],
    }


def _first_layout_json() -> dict:
    return {
        'corridors': [
            {'x': 140, 'y': 295, 'w': 700, 'h': 50, 'label': 'First Floor Diagnostics Corridor'},
            {'x': 215, 'y': 295, 'w': 50, 'h': 225},
            {'x': 475, 'y': 120, 'w': 50, 'h': 225},
            {'x': 735, 'y': 120, 'w': 50, 'h': 225},
        ],
        'rooms': [
            {'x': 415, 'y': 70, 'w': 170, 'h': 95, 'label': 'Laboratory', 'tone': 'diagnostic'},
            {'x': 675, 'y': 70, 'w': 170, 'h': 95, 'label': 'X-ray', 'tone': 'diagnostic'},
            {'x': 155, 'y': 475, 'w': 170, 'h': 95, 'label': 'Cafeteria', 'tone': 'amenity'},
            {'x': 125, 'y': 200, 'w': 70, 'h': 60, 'label': 'Ramp', 'tone': 'accessible'},
            {'x': 385, 'y': 200, 'w': 70, 'h': 60, 'label': 'Lift', 'tone': 'accessible'},
            {'x': 545, 'y': 200, 'w': 70, 'h': 60, 'label': 'Stairs', 'tone': 'neutral'},
        ],
    }


def _second_layout_json() -> dict:
    return {
        'corridors': [
            {'x': 380, 'y': 295, 'w': 440, 'h': 50, 'label': 'Second Floor Critical Care Corridor'},
            {'x': 475, 'y': 200, 'w': 50, 'h': 145},
            {'x': 735, 'y': 120, 'w': 50, 'h': 225},
        ],
        'rooms': [
            {'x': 675, 'y': 70, 'w': 190, 'h': 95, 'label': 'ICU', 'tone': 'clinical'},
            {'x': 385, 'y': 200, 'w': 70, 'h': 60, 'label': 'Lift', 'tone': 'accessible'},
            {'x': 545, 'y': 200, 'w': 70, 'h': 60, 'label': 'Stairs', 'tone': 'neutral'},
        ],
    }


@transaction.atomic
def seed_demo_hospital(reset: bool = False) -> Hospital:
    """Create or refresh the 3-floor demonstration hospital with all 10 initial departments."""
    if reset:
        Hospital.objects.filter(code=DEMO_HOSPITAL_CODE).delete()

    existing = Hospital.objects.filter(code=DEMO_HOSPITAL_CODE).first()
    if existing and not reset:
        return existing

    hospital = Hospital.objects.create(
        name='WAYSAATHI City General Hospital (Demo)',
        code=DEMO_HOSPITAL_CODE,
        address='Demonstration Campus — Configurable Indoor Map Layout',
        data_status=Hospital.DataStatus.DEMO,
        is_active=True,
    )

    f0 = Floor.objects.create(
        hospital=hospital,
        floor_number=0,
        name='Ground Floor',
        svg_width=1000,
        svg_height=650,
        layout_json=_ground_layout_json(),
    )
    f1 = Floor.objects.create(
        hospital=hospital,
        floor_number=1,
        name='First Floor',
        svg_width=1000,
        svg_height=650,
        layout_json=_first_layout_json(),
    )
    f2 = Floor.objects.create(
        hospital=hospital,
        floor_number=2,
        name='Second Floor',
        svg_width=1000,
        svg_height=650,
        layout_json=_second_layout_json(),
    )

    node_specs = [
        # Ground Floor (Floor 0)
        (f0, 'G-MAIN-ENT', 'Main Entrance Gate', Location.NodeType.ENTRANCE, 80, 320, True, 'WS-DEMO-MAIN'),
        (f0, 'G-COR-W', 'West Atrium Junction', Location.NodeType.CORRIDOR, 240, 320, True, 'WS-DEMO-GCW'),
        (f0, 'G-COR-C', 'Central Lobby Junction', Location.NodeType.CORRIDOR, 500, 320, True, 'WS-DEMO-GCC'),
        (f0, 'G-COR-E', 'East Wing Junction', Location.NodeType.CORRIDOR, 760, 320, True, 'WS-DEMO-GCE'),
        (f0, 'G-EMG-ENT', 'Emergency Ambulance Gate', Location.NodeType.ENTRANCE, 920, 320, True, 'WS-DEMO-EMGGATE'),
        (f0, 'G-RECEP', 'Reception Desk', Location.NodeType.DEPARTMENT, 240, 140, True, 'WS-DEMO-RECEP'),
        (f0, 'G-OPD', 'OPD (Outpatient Dept)', Location.NodeType.DEPARTMENT, 500, 140, True, 'WS-DEMO-OPD'),
        (f0, 'G-EMG', 'Emergency Department', Location.NodeType.DEPARTMENT, 760, 140, True, 'WS-DEMO-EMG'),
        (f0, 'G-PHARM', 'Pharmacy', Location.NodeType.DEPARTMENT, 240, 500, True, 'WS-DEMO-PHARM'),
        (f0, 'G-BILL', 'Billing Counter', Location.NodeType.DEPARTMENT, 500, 500, True, 'WS-DEMO-BILL'),
        (f0, 'G-WASH', 'Ground Washroom', Location.NodeType.DEPARTMENT, 760, 500, True, 'WS-DEMO-WASH'),
        (f0, 'G-RMP-A', 'West Accessible Ramp', Location.NodeType.RAMP, 160, 230, True, 'WS-DEMO-GRAMP'),
        (f0, 'G-ELV-A', 'Central Elevator A', Location.NodeType.ELEVATOR, 420, 230, True, 'WS-DEMO-GELV'),
        (f0, 'G-STR-A', 'Central Staircase', Location.NodeType.STAIRS, 580, 230, False, 'WS-DEMO-GSTR'),
        # First Floor (Floor 1)
        (f1, 'F1-COR-W', 'First Floor West Junction', Location.NodeType.CORRIDOR, 240, 320, True, 'WS-DEMO-F1CW'),
        (f1, 'F1-COR-C', 'First Floor Central Junction', Location.NodeType.CORRIDOR, 500, 320, True, 'WS-DEMO-F1CC'),
        (f1, 'F1-COR-E', 'First Floor East Junction', Location.NodeType.CORRIDOR, 760, 320, True, 'WS-DEMO-F1CE'),
        (f1, 'F1-RMP-A', 'West Accessible Ramp (F1)', Location.NodeType.RAMP, 160, 230, True, 'WS-DEMO-F1RAMP'),
        (f1, 'F1-ELV-A', 'Central Elevator A (F1)', Location.NodeType.ELEVATOR, 420, 230, True, 'WS-DEMO-F1ELV'),
        (f1, 'F1-STR-A', 'Central Staircase (F1)', Location.NodeType.STAIRS, 580, 230, False, 'WS-DEMO-F1STR'),
        (f1, 'F1-LAB', 'Laboratory', Location.NodeType.DEPARTMENT, 500, 140, True, 'WS-DEMO-LAB'),
        (f1, 'F1-XRAY', 'X-ray & Imaging', Location.NodeType.DEPARTMENT, 760, 140, True, 'WS-DEMO-XRAY'),
        (f1, 'F1-CAFE', 'Cafeteria', Location.NodeType.DEPARTMENT, 240, 500, True, 'WS-DEMO-CAFE'),
        # Second Floor (Floor 2)
        (f2, 'F2-COR-C', 'Second Floor Central Junction', Location.NodeType.CORRIDOR, 500, 320, True, 'WS-DEMO-F2CC'),
        (f2, 'F2-COR-E', 'Second Floor East Junction', Location.NodeType.CORRIDOR, 760, 320, True, 'WS-DEMO-F2CE'),
        (f2, 'F2-ELV-A', 'Central Elevator A (F2)', Location.NodeType.ELEVATOR, 420, 230, True, 'WS-DEMO-F2ELV'),
        (f2, 'F2-STR-A', 'Central Staircase (F2)', Location.NodeType.STAIRS, 580, 230, False, 'WS-DEMO-F2STR'),
        (f2, 'F2-ICU', 'ICU (Intensive Care Unit)', Location.NodeType.DEPARTMENT, 760, 140, True, 'WS-DEMO-ICU'),
    ]

    nodes: dict[str, Location] = {}
    for floor, code, name, node_type, x, y, accessible, qr_token in node_specs:
        loc = Location(
            hospital=hospital,
            floor=floor,
            code=code,
            name=name,
            node_type=node_type,
            x=x,
            y=y,
            is_wheelchair_accessible=accessible,
            qr_token=qr_token,
        )
        loc.full_clean()
        loc.save()
        nodes[code] = loc

    edge_specs = [
        # Ground Floor horizontal & room corridors
        ('G-MAIN-ENT', 'G-COR-W', 15.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-W', 'G-COR-C', 20.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-C', 'G-COR-E', 20.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-E', 'G-EMG-ENT', 15.0, Connection.ConnectionType.DOOR, True, False, 0),
        ('G-COR-W', 'G-RECEP', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-W', 'G-PHARM', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-C', 'G-OPD', 14.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-C', 'G-BILL', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-E', 'G-EMG', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-E', 'G-WASH', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-EMG-ENT', 'G-EMG', 14.0, Connection.ConnectionType.DOOR, True, False, 0),
        # Ground Floor connector approaches
        ('G-COR-W', 'G-RMP-A', 10.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-C', 'G-ELV-A', 11.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('G-COR-C', 'G-STR-A', 7.0, Connection.ConnectionType.CORRIDOR, False, False, 0),
        # First Floor corridors
        ('F1-COR-W', 'F1-COR-C', 20.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-C', 'F1-COR-E', 20.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-W', 'F1-CAFE', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-C', 'F1-LAB', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-E', 'F1-XRAY', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-W', 'F1-RMP-A', 10.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-C', 'F1-ELV-A', 11.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F1-COR-C', 'F1-STR-A', 7.0, Connection.ConnectionType.CORRIDOR, False, False, 0),
        # Second Floor corridors
        ('F2-COR-C', 'F2-COR-E', 20.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F2-COR-E', 'F2-ICU', 12.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F2-COR-C', 'F2-ELV-A', 11.0, Connection.ConnectionType.CORRIDOR, True, False, 0),
        ('F2-COR-C', 'F2-STR-A', 7.0, Connection.ConnectionType.CORRIDOR, False, False, 0),
        # Vertical transitions (Ground <-> First)
        ('G-RMP-A', 'F1-RMP-A', 18.0, Connection.ConnectionType.RAMP, True, True, 0),
        ('G-ELV-A', 'F1-ELV-A', 6.0, Connection.ConnectionType.ELEVATOR, True, True, 15),
        ('G-STR-A', 'F1-STR-A', 7.0, Connection.ConnectionType.STAIRS, False, True, 0),
        # Vertical transitions (First <-> Second)
        ('F1-ELV-A', 'F2-ELV-A', 6.0, Connection.ConnectionType.ELEVATOR, True, True, 15),
        ('F1-STR-A', 'F2-STR-A', 7.0, Connection.ConnectionType.STAIRS, False, True, 0),
    ]

    for src_code, dst_code, dist, conn_type, accessible, is_trans, trans_sec in edge_specs:
        conn = Connection(
            hospital=hospital,
            source=nodes[src_code],
            destination=nodes[dst_code],
            distance_meters=dist,
            connection_type=conn_type,
            is_wheelchair_accessible=accessible,
            is_bidirectional=True,
            is_floor_transition=is_trans,
            transition_time_sec=trans_sec,
        )
        conn.full_clean()
        conn.save()

    department_specs = [
        (
            'OPD',
            'OPD',
            Department.Category.CLINICAL,
            'Outpatient consultation clinics and general physician desks.',
            '08:00 AM - 06:00 PM',
            False,
            'G-OPD',
        ),
        (
            'ICU',
            'ICU',
            Department.Category.CLINICAL,
            'Intensive Care Unit for critical care monitoring and family waiting.',
            '24 Hours',
            False,
            'F2-ICU',
        ),
        (
            'Pharmacy',
            'PHARM',
            Department.Category.CLINICAL,
            'In-house dispensary for prescriptions and medical supplies.',
            '24 Hours',
            False,
            'G-PHARM',
        ),
        (
            'Emergency',
            'EMG',
            Department.Category.EMERGENCY,
            '24/7 Trauma and Acute Emergency Care Unit.',
            '24 Hours',
            True,
            'G-EMG',
        ),
        (
            'Laboratory',
            'LAB',
            Department.Category.DIAGNOSTIC,
            'Pathology, blood collection, and diagnostic lab services.',
            '07:00 AM - 08:00 PM',
            False,
            'F1-LAB',
        ),
        (
            'X-ray',
            'XRAY',
            Department.Category.DIAGNOSTIC,
            'Digital X-ray, ultrasound, and radiology imaging wing.',
            '08:00 AM - 08:00 PM',
            False,
            'F1-XRAY',
        ),
        (
            'Billing',
            'BILL',
            Department.Category.SUPPORT,
            'Patient billing, insurance claims, and discharge clearance.',
            '08:00 AM - 08:00 PM',
            False,
            'G-BILL',
        ),
        (
            'Reception',
            'RECEP',
            Department.Category.SUPPORT,
            'Main patient registration, helpdesk, and visitor passes.',
            '24 Hours',
            False,
            'G-RECEP',
        ),
        (
            'Cafeteria',
            'CAFE',
            Department.Category.AMENITY,
            'Patient and visitor dining hall and refreshments.',
            '07:00 AM - 10:00 PM',
            False,
            'F1-CAFE',
        ),
        (
            'Washroom',
            'WASH',
            Department.Category.AMENITY,
            'Accessible public washroom facility on the Ground Floor.',
            '24 Hours',
            False,
            'G-WASH',
        ),
    ]

    emergency_dept = None
    for name, code, category, desc, hours, is_emg, loc_code in department_specs:
        dept = Department(
            hospital=hospital,
            name=name,
            code=code,
            category=category,
            description=desc,
            opening_hours=hours,
            is_emergency=is_emg,
            primary_location=nodes[loc_code],
        )
        dept.full_clean()
        dept.save()
        if is_emg:
            emergency_dept = dept

    hospital.emergency_department = emergency_dept
    hospital.full_clean()
    hospital.save()
    return hospital
