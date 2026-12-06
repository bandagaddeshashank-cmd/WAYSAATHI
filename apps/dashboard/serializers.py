from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.engagement.models import Feedback
from apps.hospital.models import Connection, Department, Floor, Hospital, Location


def _validate_model_instance(instance):
    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        if hasattr(exc, 'message_dict'):
            raise serializers.ValidationError(exc.message_dict) from exc
        raise serializers.ValidationError(exc.messages) from exc


class AdminHospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = ['id', 'name', 'code', 'address', 'data_status', 'emergency_department', 'is_active']

    def validate(self, attrs):
        instance = self.instance or Hospital()
        for field, val in attrs.items():
            setattr(instance, field, val)
        _validate_model_instance(instance)
        return attrs


class AdminFloorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Floor
        fields = [
            'id',
            'hospital',
            'floor_number',
            'name',
            'svg_width',
            'svg_height',
            'layout_json',
            'is_active',
        ]

    def validate(self, attrs):
        instance = self.instance or Floor()
        for field, val in attrs.items():
            setattr(instance, field, val)
        _validate_model_instance(instance)
        return attrs


class AdminDepartmentSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    location_name = serializers.CharField(source='primary_location.name', read_only=True, default=None)

    class Meta:
        model = Department
        fields = [
            'id',
            'hospital',
            'name',
            'code',
            'category',
            'category_display',
            'description',
            'opening_hours',
            'is_emergency',
            'primary_location',
            'location_name',
            'is_active',
        ]

    def validate(self, attrs):
        instance = self.instance or Department()
        for field, val in attrs.items():
            setattr(instance, field, val)
        _validate_model_instance(instance)
        return attrs


class AdminLocationSerializer(serializers.ModelSerializer):
    floor_number = serializers.IntegerField(source='floor.floor_number', read_only=True)
    floor_name = serializers.CharField(source='floor.name', read_only=True)

    class Meta:
        model = Location
        fields = [
            'id',
            'hospital',
            'floor',
            'floor_number',
            'floor_name',
            'code',
            'name',
            'node_type',
            'x',
            'y',
            'is_wheelchair_accessible',
            'qr_token',
            'is_active',
        ]

    def validate(self, attrs):
        instance = self.instance or Location()
        for field, val in attrs.items():
            setattr(instance, field, val)
        _validate_model_instance(instance)
        return attrs


class AdminConnectionSerializer(serializers.ModelSerializer):
    source_code = serializers.CharField(source='source.code', read_only=True)
    destination_code = serializers.CharField(source='destination.code', read_only=True)

    class Meta:
        model = Connection
        fields = [
            'id',
            'hospital',
            'source',
            'source_code',
            'destination',
            'destination_code',
            'distance_meters',
            'connection_type',
            'is_wheelchair_accessible',
            'is_bidirectional',
            'is_floor_transition',
            'transition_time_sec',
            'is_active',
        ]

    def validate(self, attrs):
        instance = self.instance or Connection()
        for field, val in attrs.items():
            setattr(instance, field, val)
        # Automatically sync is_floor_transition if source & destination floors differ
        if instance.source_id and instance.destination_id:
            instance.is_floor_transition = instance.source.floor_id != instance.destination.floor_id
            attrs['is_floor_transition'] = instance.is_floor_transition
        _validate_model_instance(instance)
        return attrs


class AdminFeedbackStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ['id', 'status']
