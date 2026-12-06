from django.contrib import admin

from .models import Connection, Department, Floor, Hospital, Location


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'data_status', 'emergency_department', 'is_active')
    list_filter = ('data_status', 'is_active')
    search_fields = ('name', 'code')


@admin.register(Floor)
class FloorAdmin(admin.ModelAdmin):
    list_display = ('hospital', 'floor_number', 'name', 'svg_width', 'svg_height', 'is_active')
    list_filter = ('hospital', 'is_active')
    ordering = ('hospital', 'floor_number')


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = (
        'code',
        'name',
        'hospital',
        'floor',
        'node_type',
        'is_wheelchair_accessible',
        'qr_token',
        'is_active',
    )
    list_filter = ('hospital', 'floor', 'node_type', 'is_wheelchair_accessible', 'is_active')
    search_fields = ('code', 'name', 'qr_token')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'code',
        'hospital',
        'category',
        'is_emergency',
        'primary_location',
        'is_active',
    )
    list_filter = ('hospital', 'category', 'is_emergency', 'is_active')
    search_fields = ('name', 'code')


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        'source',
        'destination',
        'connection_type',
        'distance_meters',
        'is_wheelchair_accessible',
        'is_bidirectional',
        'is_floor_transition',
        'is_active',
    )
    list_filter = (
        'hospital',
        'connection_type',
        'is_wheelchair_accessible',
        'is_floor_transition',
        'is_active',
    )
    search_fields = ('source__code', 'destination__code')
