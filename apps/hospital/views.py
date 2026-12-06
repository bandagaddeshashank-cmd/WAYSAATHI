from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Connection, Department, Floor, Hospital, Location
from .serializers import (
    ConnectionSerializer,
    DepartmentSerializer,
    FloorSerializer,
    HospitalSerializer,
    LocationSerializer,
)


class HospitalListView(APIView):
    """List active hospitals with their demonstration vs verified data status."""

    def get(self, request):
        hospitals = Hospital.objects.filter(is_active=True).order_by('id')
        return Response(HospitalSerializer(hospitals, many=True).data)


class FloorListView(APIView):
    """List active floors for a hospital ordered by floor_number."""

    def get(self, request, hospital_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id, is_active=True)
        floors = Floor.objects.filter(hospital=hospital, is_active=True).order_by('floor_number')
        return Response(FloorSerializer(floors, many=True).data)


class FloorMapDetailView(APIView):
    """Return full SVG floor map payload: floor metadata, nodes, intra-floor edges, and departments."""

    def get(self, request, hospital_id: int, floor_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id, is_active=True)
        floor = get_object_or_404(Floor, pk=floor_id, hospital=hospital, is_active=True)

        locations = Location.objects.filter(
            hospital=hospital,
            floor=floor,
            is_active=True,
        ).select_related('floor')

        connections = Connection.objects.filter(
            hospital=hospital,
            is_active=True,
            source__floor=floor,
            destination__floor=floor,
            source__is_active=True,
            destination__is_active=True,
        ).select_related('source', 'destination')

        departments = Department.objects.filter(
            hospital=hospital,
            is_active=True,
            primary_location__floor=floor,
            primary_location__is_active=True,
        ).select_related('primary_location', 'primary_location__floor')

        return Response(
            {
                'hospital': HospitalSerializer(hospital).data,
                'floor': FloorSerializer(floor).data,
                'locations': LocationSerializer(locations, many=True).data,
                'connections': ConnectionSerializer(connections, many=True).data,
                'departments': DepartmentSerializer(departments, many=True).data,
            }
        )


class LocationSearchView(APIView):
    """Search or list active locations for start/destination selection."""

    def get(self, request, hospital_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id, is_active=True)
        qs = Location.objects.filter(
            hospital=hospital,
            is_active=True,
            floor__is_active=True,
        ).select_related('floor')

        query = request.query_params.get('q', '').strip()
        if query:
            qs = qs.filter(
                Q(name__icontains=query) | Q(code__icontains=query) | Q(qr_token__icontains=query)
            )

        node_type = request.query_params.get('node_type', '').strip().upper()
        if node_type:
            qs = qs.filter(node_type=node_type)

        floor_id = request.query_params.get('floor_id', '').strip()
        if floor_id.isdigit():
            qs = qs.filter(floor_id=int(floor_id))

        return Response(LocationSerializer(qs, many=True).data)


class DepartmentDirectoryView(APIView):
    """Searchable hospital department directory."""

    def get(self, request, hospital_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id, is_active=True)
        qs = Department.objects.filter(
            hospital=hospital,
            is_active=True,
        ).select_related('primary_location', 'primary_location__floor')

        query = request.query_params.get('q', '').strip()
        if query:
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(code__icontains=query)
                | Q(description__icontains=query)
            )

        category = request.query_params.get('category', '').strip().upper()
        if category:
            qs = qs.filter(category=category)

        floor_id = request.query_params.get('floor_id', '').strip()
        if floor_id.isdigit():
            qs = qs.filter(primary_location__floor_id=int(floor_id))

        return Response(DepartmentSerializer(qs, many=True).data)


class QRTokenLookupView(APIView):
    """Resolve an indoor QR code token to its exact hospital, floor, and location."""

    def get(self, request, qr_token: str):
        token = qr_token.strip().upper()
        location = (
            Location.objects.select_related('hospital', 'floor')
            .filter(
                qr_token__iexact=token,
                is_active=True,
                hospital__is_active=True,
                floor__is_active=True,
            )
            .first()
        )
        if not location:
            return Response(
                {'detail': f'No active hospital location matches QR code "{qr_token}".'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                'hospital': HospitalSerializer(location.hospital).data,
                'location': LocationSerializer(location).data,
            }
        )
