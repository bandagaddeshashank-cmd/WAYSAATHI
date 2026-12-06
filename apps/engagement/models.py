from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.hospital.models import Department, Hospital, Location


class Favourite(models.Model):
    """User-bookmarked hospital department for quick repeat navigation."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favourites',
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='favourited_by',
    )
    label = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'department'],
                name='unique_favourite_per_user_department',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.user.username} -> {self.department.name}'


class SearchHistory(models.Model):
    """Recent route calculations stored for authenticated users or active anonymous sessions."""

    class RouteMode(models.TextChoices):
        NORMAL = 'NORMAL', 'Shortest Route'
        WHEELCHAIR = 'WHEELCHAIR', 'Wheelchair Accessible'
        EMERGENCY = 'EMERGENCY', 'Emergency'
        EMERGENCY_WHEELCHAIR = 'EMERGENCY_WHEELCHAIR', 'Emergency (Wheelchair)'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='search_history',
    )
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='search_history',
    )
    start_location = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='history_starts',
    )
    destination_department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='history_destinations',
    )
    destination_location = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='history_dest_locations',
    )
    route_mode = models.CharField(
        max_length=24,
        choices=RouteMode.choices,
        default=RouteMode.NORMAL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Search histories'

    def __str__(self) -> str:
        dest = (
            self.destination_department.name
            if self.destination_department
            else (self.destination_location.name if self.destination_location else 'Unknown')
        )
        return f'{dest} ({self.route_mode})'


class Feedback(models.Model):
    """Visitor or staff feedback on map accuracy, accessibility, or usability."""

    class Category(models.TextChoices):
        ROUTE_ISSUE = 'ROUTE_ISSUE', 'Route / Blocked Corridor'
        MAP_ERROR = 'MAP_ERROR', 'Map / Location Error'
        ACCESSIBILITY = 'ACCESSIBILITY', 'Wheelchair / Accessibility'
        UI_UX = 'UI_UX', 'Ease of Use / Voice'
        GENERAL = 'GENERAL', 'General Feedback'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        REVIEWED = 'REVIEWED', 'Reviewed'
        RESOLVED = 'RESOLVED', 'Resolved'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='feedback_entries',
    )
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name='feedback_entries',
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.GENERAL,
    )
    rating = models.PositiveSmallIntegerField(default=5)
    message = models.TextField()
    related_location = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='feedback_entries',
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name='feedback_rating_1_to_5',
            ),
        ]

    def clean(self):
        super().clean()
        if self.rating < 1 or self.rating > 5:
            raise ValidationError({'rating': 'Rating must be between 1 and 5.'})
        if not (self.message or '').strip():
            raise ValidationError({'message': 'Feedback message cannot be empty.'})
        if self.related_location_id and self.hospital_id:
            if self.related_location.hospital_id != self.hospital_id:
                raise ValidationError(
                    {'related_location': 'Related location must belong to the selected hospital.'}
                )

    def __str__(self) -> str:
        return f'[{self.get_status_display()}] {self.get_category_display()} ({self.rating}/5)'
