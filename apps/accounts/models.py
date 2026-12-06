from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with hospital role and accessibility preferences."""

    class Role(models.TextChoices):
        PATIENT = 'PATIENT', 'Patient'
        STAFF = 'STAFF', 'Hospital Staff'
        ADMIN = 'ADMIN', 'Hospital Administrator'

    email = models.EmailField('email address', unique=True, null=True, blank=True)
    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.PATIENT,
    )
    prefers_wheelchair = models.BooleanField(
        default=False,
        help_text='Default to wheelchair-accessible routes when navigating.',
    )
    prefers_voice = models.BooleanField(
        default=False,
        help_text='Enable voice navigation guidance by default.',
    )

    DASHBOARD_PERMISSIONS = (
        'hospital.view_floor',
        'hospital.add_floor',
        'hospital.change_floor',
        'hospital.delete_floor',
        'hospital.view_department',
        'hospital.add_department',
        'hospital.change_department',
        'hospital.delete_department',
        'hospital.view_location',
        'hospital.add_location',
        'hospital.change_location',
        'hospital.delete_location',
        'hospital.view_connection',
        'hospital.add_connection',
        'hospital.change_connection',
        'hospital.delete_connection',
        'engagement.view_feedback',
        'engagement.change_feedback',
    )

    def clean(self):
        super().clean()
        # Normalize blank emails to None so unique constraint permits users without email.
        if self.email == '':
            self.email = None

    def save(self, *args, **kwargs):
        if self.email == '':
            self.email = None
        super().save(*args, **kwargs)

    @property
    def is_hospital_admin(self) -> bool:
        return bool(self.is_superuser or self.role == self.Role.ADMIN)

    @property
    def is_hospital_staff(self) -> bool:
        return self.role == self.Role.STAFF

    def has_hospital_perm(self, perm_codename: str) -> bool:
        """Check whether this user can perform a specific hospital admin/staff action."""
        if not self.is_active:
            return False
        if self.is_hospital_admin:
            return True
        if self.role == self.Role.STAFF:
            return self.has_perm(perm_codename)
        return False

    @property
    def has_dashboard_access(self) -> bool:
        if not self.is_active:
            return False
        if self.is_hospital_admin:
            return True
        if self.role == self.Role.STAFF:
            return any(self.has_perm(p) for p in self.DASHBOARD_PERMISSIONS)
        return False

    def __str__(self) -> str:
        return f'{self.username} ({self.get_role_display()})'
