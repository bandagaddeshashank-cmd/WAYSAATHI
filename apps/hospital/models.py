import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Hospital(models.Model):
    """Represents a hospital facility with clearly marked demo vs verified layout status."""

    class DataStatus(models.TextChoices):
        DEMO = 'DEMO', 'Demonstration Data'
        VERIFIED = 'VERIFIED', 'Verified Hospital Layout'

    name = models.CharField(max_length=150)
    code = models.SlugField(max_length=50, unique=True)
    address = models.TextField(blank=True)
    data_status = models.CharField(
        max_length=16,
        choices=DataStatus.choices,
        default=DataStatus.DEMO,
        help_text='Distinguishes demonstration data from verified real-world layouts.',
    )
    emergency_department = models.ForeignKey(
        'Department',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='emergency_for_hospitals',
        help_text='Primary designated emergency department for emergency routing.',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def clean(self):
        super().clean()
        if self.emergency_department_id:
            if self.pk and self.emergency_department.hospital_id != self.pk:
                raise ValidationError(
                    {'emergency_department': 'Emergency department must belong to this hospital.'}
                )
            if not self.emergency_department.is_emergency:
                raise ValidationError(
                    {'emergency_department': 'Selected department must be marked as an emergency department.'}
                )

    def __str__(self) -> str:
        return f'{self.name} [{self.get_data_status_display()}]'


class Floor(models.Model):
    """Represents a single hospital floor and its logical SVG coordinate canvas."""

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='floors',
    )
    floor_number = models.IntegerField(
        help_text='Numeric floor index (e.g., -1 for Basement, 0 for Ground, 1 for First).',
    )
    name = models.CharField(max_length=80)
    svg_width = models.PositiveIntegerField(default=1000)
    svg_height = models.PositiveIntegerField(default=650)
    layout_json = models.JSONField(
        default=dict,
        blank=True,
        help_text='Decorative architectural rooms, walls, and labels for SVG rendering.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['hospital', 'floor_number']
        constraints = [
            models.UniqueConstraint(
                fields=['hospital', 'floor_number'],
                name='unique_floor_per_hospital',
            ),
            models.CheckConstraint(
                condition=Q(svg_width__gt=0),
                name='floor_positive_svg_width',
            ),
            models.CheckConstraint(
                condition=Q(svg_height__gt=0),
                name='floor_positive_svg_height',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.hospital.code} - Floor {self.floor_number} ({self.name})'


class Location(models.Model):
    """Represents a navigable graph node and SVG coordinate on a specific floor."""

    class NodeType(models.TextChoices):
        DEPARTMENT = 'DEPARTMENT', 'Department'
        CORRIDOR = 'CORRIDOR', 'Corridor Junction'
        ENTRANCE = 'ENTRANCE', 'Entrance / Gate'
        ELEVATOR = 'ELEVATOR', 'Elevator'
        STAIRS = 'STAIRS', 'Staircase'
        RAMP = 'RAMP', 'Accessible Ramp'
        LANDMARK = 'LANDMARK', 'Landmark / Kiosk'

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='locations',
    )
    floor = models.ForeignKey(
        Floor,
        on_delete=models.CASCADE,
        related_name='locations',
    )
    code = models.CharField(max_length=50)
    name = models.CharField(max_length=120)
    node_type = models.CharField(
        max_length=20,
        choices=NodeType.choices,
        default=NodeType.CORRIDOR,
    )
    x = models.FloatField(help_text='Horizontal coordinate within floor SVG viewBox.')
    y = models.FloatField(help_text='Vertical coordinate within floor SVG viewBox.')
    is_wheelchair_accessible = models.BooleanField(default=True)
    qr_token = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        help_text='Unique token encoded into QR signage for indoor location identification.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['hospital', 'floor__floor_number', 'code']
        constraints = [
            models.UniqueConstraint(
                fields=['hospital', 'code'],
                name='unique_location_code_per_hospital',
            ),
            models.CheckConstraint(
                condition=Q(x__gte=0),
                name='location_non_negative_x',
            ),
            models.CheckConstraint(
                condition=Q(y__gte=0),
                name='location_non_negative_y',
            ),
        ]

    def clean(self):
        super().clean()
        if self.floor_id and self.hospital_id and self.floor.hospital_id != self.hospital_id:
            raise ValidationError({'floor': 'Floor must belong to the selected hospital.'})
        if self.floor_id and self.x is not None and self.y is not None:
            if self.x < 0 or self.x > self.floor.svg_width:
                raise ValidationError(
                    {'x': f'X coordinate must be between 0 and {self.floor.svg_width}.'}
                )
            if self.y < 0 or self.y > self.floor.svg_height:
                raise ValidationError(
                    {'y': f'Y coordinate must be between 0 and {self.floor.svg_height}.'}
                )

    def save(self, *args, **kwargs):
        if not self.qr_token:
            self.qr_token = f'WS-{uuid.uuid4().hex[:10].upper()}'
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.code} - {self.name}'


class Department(models.Model):
    """Represents a searchable hospital department or essential facility."""

    class Category(models.TextChoices):
        CLINICAL = 'CLINICAL', 'Clinical Care'
        DIAGNOSTIC = 'DIAGNOSTIC', 'Diagnostics & Imaging'
        EMERGENCY = 'EMERGENCY', 'Emergency'
        SUPPORT = 'SUPPORT', 'Billing & Reception'
        AMENITY = 'AMENITY', 'Patient Amenities'

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='departments',
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=40)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.CLINICAL,
    )
    description = models.TextField(blank=True)
    opening_hours = models.CharField(max_length=100, default='24 Hours')
    is_emergency = models.BooleanField(default=False)
    primary_location = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='departments',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['hospital', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['hospital', 'code'],
                name='unique_department_code_per_hospital',
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.primary_location_id
            and self.hospital_id
            and self.primary_location.hospital_id != self.hospital_id
        ):
            raise ValidationError(
                {'primary_location': 'Primary location must belong to the same hospital.'}
            )

    def __str__(self) -> str:
        return f'{self.name} ({self.code})'


class Connection(models.Model):
    """Represents a weighted edge between two Location nodes in the navigation graph."""

    class ConnectionType(models.TextChoices):
        CORRIDOR = 'CORRIDOR', 'Corridor'
        ELEVATOR = 'ELEVATOR', 'Elevator'
        STAIRS = 'STAIRS', 'Stairs'
        RAMP = 'RAMP', 'Accessible Ramp'
        DOOR = 'DOOR', 'Doorway / Entrance'

    VERTICAL_TYPES = {ConnectionType.ELEVATOR, ConnectionType.STAIRS, ConnectionType.RAMP}

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='connections',
    )
    source = models.ForeignKey(
        Location,
        on_delete=models.CASCADE,
        related_name='outgoing_connections',
    )
    destination = models.ForeignKey(
        Location,
        on_delete=models.CASCADE,
        related_name='incoming_connections',
    )
    distance_meters = models.FloatField()
    connection_type = models.CharField(
        max_length=20,
        choices=ConnectionType.choices,
        default=ConnectionType.CORRIDOR,
    )
    is_wheelchair_accessible = models.BooleanField(default=True)
    is_bidirectional = models.BooleanField(default=True)
    is_floor_transition = models.BooleanField(default=False)
    transition_time_sec = models.PositiveIntegerField(
        default=0,
        help_text='Optional extra transition time in seconds (e.g., elevator wait).',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['hospital', 'source__code', 'destination__code']
        constraints = [
            models.CheckConstraint(
                condition=~Q(source=F('destination')),
                name='connection_no_self_loop',
            ),
            models.CheckConstraint(
                condition=Q(distance_meters__gt=0),
                name='connection_positive_distance',
            ),
            models.UniqueConstraint(
                fields=['source', 'destination', 'connection_type'],
                name='unique_connection_edge',
            ),
        ]

    def clean(self):
        super().clean()
        if self.distance_meters is not None and self.distance_meters <= 0:
            raise ValidationError({'distance_meters': 'Distance must be greater than zero.'})

        if self.source_id and self.destination_id:
            if self.source_id == self.destination_id:
                raise ValidationError('Source and destination locations must be different.')

            if self.hospital_id and (
                self.source.hospital_id != self.hospital_id
                or self.destination.hospital_id != self.hospital_id
            ):
                raise ValidationError('Both connected locations must belong to the selected hospital.')

            cross_floor = self.source.floor_id != self.destination.floor_id
            if cross_floor:
                if self.connection_type not in self.VERTICAL_TYPES:
                    raise ValidationError(
                        {
                            'connection_type': (
                                'Cross-floor connections must use ELEVATOR, STAIRS, or RAMP.'
                            )
                        }
                    )
                if not self.is_floor_transition:
                    raise ValidationError(
                        {'is_floor_transition': 'Cross-floor connections must mark is_floor_transition=True.'}
                    )
            elif self.is_floor_transition:
                raise ValidationError(
                    {'is_floor_transition': 'Same-floor connections cannot be marked as floor transitions.'}
                )

        if self.connection_type == self.ConnectionType.STAIRS and self.is_wheelchair_accessible:
            raise ValidationError(
                {'is_wheelchair_accessible': 'Stairs connections cannot be marked wheelchair accessible.'}
            )

    def __str__(self) -> str:
        arrow = '<->' if self.is_bidirectional else '->'
        return f'{self.source.code} {arrow} {self.destination.code} ({self.connection_type}, {self.distance_meters}m)'
