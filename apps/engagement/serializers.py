from rest_framework import serializers

from apps.hospital.serializers import DepartmentSerializer, LocationSerializer

from .models import Favourite, Feedback, SearchHistory


class FavouriteSerializer(serializers.ModelSerializer):
    department_detail = DepartmentSerializer(source='department', read_only=True)

    class Meta:
        model = Favourite
        fields = ['id', 'department', 'department_detail', 'label', 'created_at']
        read_only_fields = ['id', 'created_at']


class SearchHistorySerializer(serializers.ModelSerializer):
    start_location_detail = LocationSerializer(source='start_location', read_only=True)
    destination_department_detail = DepartmentSerializer(
        source='destination_department', read_only=True
    )
    destination_location_detail = LocationSerializer(source='destination_location', read_only=True)
    route_mode_display = serializers.CharField(source='get_route_mode_display', read_only=True)

    class Meta:
        model = SearchHistory
        fields = [
            'id',
            'hospital_id',
            'start_location_id',
            'start_location_detail',
            'destination_department_id',
            'destination_department_detail',
            'destination_location_id',
            'destination_location_detail',
            'route_mode',
            'route_mode_display',
            'created_at',
        ]


class FeedbackSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    location_name = serializers.CharField(source='related_location.name', read_only=True, default=None)
    username = serializers.CharField(source='user.username', read_only=True, default='Anonymous')

    class Meta:
        model = Feedback
        fields = [
            'id',
            'hospital',
            'category',
            'category_display',
            'rating',
            'message',
            'related_location',
            'location_name',
            'status',
            'status_display',
            'username',
            'created_at',
        ]
        read_only_fields = ['id', 'status', 'created_at']

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value

    def validate_message(self, value):
        cleaned = (value or '').strip()
        if not cleaned:
            raise serializers.ValidationError('Feedback message cannot be empty.')
        return cleaned

    def validate(self, attrs):
        hospital = attrs.get('hospital')
        location = attrs.get('related_location')
        if hospital and location and location.hospital_id != hospital.pk:
            raise serializers.ValidationError(
                {'related_location': 'Selected location does not belong to this hospital.'}
            )
        return attrs
