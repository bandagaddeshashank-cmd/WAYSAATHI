from rest_framework import serializers

from .models import Connection, Department, Floor, Hospital, Location


class HospitalSerializer(serializers.ModelSerializer):
    data_status_display = serializers.CharField(source='get_data_status_display', read_only=True)

    class Meta:
        model = Hospital
        fields = [
            'id',
            'name',
            'code',
            'address',
            'data_status',
            'data_status_display',
            'emergency_department_id',
        ]


class FloorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Floor
        fields = [
            'id',
            'hospital_id',
            'floor_number',
            'name',
            'svg_width',
            'svg_height',
            'layout_json',
        ]


class LocationSerializer(serializers.ModelSerializer):
    floor_number = serializers.IntegerField(source='floor.floor_number', read_only=True)
    floor_name = serializers.CharField(source='floor.name', read_only=True)
    node_type_display = serializers.CharField(source='get_node_type_display', read_only=True)

    class Meta:
        model = Location
        fields = [
            'id',
            'hospital_id',
            'floor_id',
            'floor_number',
            'floor_name',
            'code',
            'name',
            'node_type',
            'node_type_display',
            'x',
            'y',
            'is_wheelchair_accessible',
            'qr_token',
        ]


class ConnectionSerializer(serializers.ModelSerializer):
    source_code = serializers.CharField(source='source.code', read_only=True)
    destination_code = serializers.CharField(source='destination.code', read_only=True)

    class Meta:
        model = Connection
        fields = [
            'id',
            'source_id',
            'source_code',
            'destination_id',
            'destination_code',
            'distance_meters',
            'connection_type',
            'is_wheelchair_accessible',
            'is_bidirectional',
            'is_floor_transition',
            'transition_time_sec',
        ]


class DepartmentSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    location = LocationSerializer(source='primary_location', read_only=True)

    class Meta:
        model = Department
        fields = [
            'id',
            'hospital_id',
            'name',
            'code',
            'category',
            'category_display',
            'description',
            'opening_hours',
            'is_emergency',
            'primary_location_id',
            'location',
        ]
