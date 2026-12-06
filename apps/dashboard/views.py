from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.cache import never_cache
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import _get_safe_redirect_url
from apps.core.views import _get_active_hospital
from apps.engagement.models import Feedback
from apps.engagement.serializers import FeedbackSerializer
from apps.hospital.models import Connection, Department, Floor, Hospital, Location

from .health import analyze_graph_health
from .permissions import HasHospitalStaffPermission, IsHospitalAdminOnly
from .serializers import (
    AdminConnectionSerializer,
    AdminDepartmentSerializer,
    AdminFeedbackStatusSerializer,
    AdminFloorSerializer,
    AdminHospitalSerializer,
    AdminLocationSerializer,
)


def _apply_no_cache_headers(response):
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


@never_cache
def admin_verify_view(request):
    """Dedicated Administrator Verification & re-authentication page."""
    dashboard_url = reverse('dashboard:index')
    raw_next = request.GET.get('next') or request.POST.get('next') or dashboard_url
    safe_next = _get_safe_redirect_url(request, raw_next, default=dashboard_url)

    error = None
    identifier = ''
    status_code = 200

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not identifier or not password:
            error = 'Please enter your administrator username or email and password.'
            status_code = 400
        else:
            user = authenticate(request, username=identifier, password=password)
            if user is None:
                error = 'Invalid administrator credentials. Verification failed.'
                status_code = 401
            elif not getattr(user, 'has_dashboard_access', False):
                error = (
                    'Access denied. This portal is restricted to authorized Hospital '
                    'Administrator accounts.'
                )
                status_code = 403
            else:
                login(request, user)
                return redirect(safe_next)

    response = render(
        request,
        'dashboard/verify.html',
        {
            'error': error,
            'identifier': identifier,
            'next_url': safe_next,
            'active_nav': 'dashboard',
        },
        status=status_code,
    )
    return _apply_no_cache_headers(response)


@never_cache
@login_required(login_url=reverse_lazy('dashboard:verify'))
def admin_dashboard_view(request):
    """Role- and permission-aware hospital staff/administrator dashboard."""
    user = request.user
    if not getattr(user, 'has_dashboard_access', False):
        return HttpResponseForbidden('Hospital administrator or authorized staff privileges are required.')

    # Require fresh authentication whenever /dashboard/ is loaded/refreshed.
    if not request.session.pop('dashboard_fresh_auth', False):
        logout(request)
        messages.warning(
            request,
            'For security, please verify your administrator credentials to reload the dashboard.',
        )
        return redirect(f"{reverse('dashboard:verify')}?next={request.path}")

    perms_ctx = {
        'can_verify_layout': bool(getattr(user, 'is_hospital_admin', False)),
        'can_view_health': user.has_hospital_perm('hospital.view_location'),
        'can_manage_floors': user.has_hospital_perm('hospital.add_floor')
        or user.has_hospital_perm('hospital.change_floor'),
        'can_view_floors': user.has_hospital_perm('hospital.view_floor'),
        'can_add_department': user.has_hospital_perm('hospital.add_department'),
        'can_view_departments': user.has_hospital_perm('hospital.view_department'),
        'can_add_location': user.has_hospital_perm('hospital.add_location'),
        'can_view_locations': user.has_hospital_perm('hospital.view_location'),
        'can_add_connection': user.has_hospital_perm('hospital.add_connection'),
        'can_view_feedback': user.has_hospital_perm('engagement.view_feedback'),
        'can_change_feedback': user.has_hospital_perm('engagement.change_feedback'),
    }

    hospital = _get_active_hospital()
    floors = []
    departments = []
    locations = []
    connections = []
    feedback_list = []
    health = None

    if hospital:
        floors = list(Floor.objects.filter(hospital=hospital).order_by('floor_number'))
        departments = list(
            Department.objects.filter(hospital=hospital)
            .select_related('primary_location', 'primary_location__floor')
            .order_by('name')
        )
        locations = list(
            Location.objects.filter(hospital=hospital)
            .select_related('floor')
            .order_by('floor__floor_number', 'code')
        )
        connections = list(
            Connection.objects.filter(hospital=hospital)
            .select_related('source', 'destination')
            .order_by('source__code', 'destination__code')
        )
        if perms_ctx['can_view_feedback'] or perms_ctx['can_change_feedback']:
            feedback_list = list(
                Feedback.objects.filter(hospital=hospital)
                .select_related('user', 'related_location')[:30]
            )
        if perms_ctx['can_view_health']:
            health = analyze_graph_health(hospital)

    response = render(
        request,
        'dashboard/index.html',
        {
            'hospital': hospital,
            'floors': floors,
            'departments': departments,
            'locations': locations,
            'connections': connections,
            'feedback_list': feedback_list,
            'health': health,
            'perms_ctx': perms_ctx,
            'department_categories': Department.Category.choices,
            'location_types': Location.NodeType.choices,
            'connection_types': Connection.ConnectionType.choices,
            'feedback_statuses': Feedback.Status.choices,
            'data_statuses': Hospital.DataStatus.choices,
            'active_nav': 'dashboard',
        },
    )
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


class AdminHospitalDetailAPIView(APIView):
    """Only full Hospital Administrators may modify hospital settings or layout verification status."""

    permission_classes = [IsHospitalAdminOnly]

    def patch(self, request, hospital_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id)
        serializer = AdminHospitalSerializer(hospital, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AdminGraphHealthAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    required_perm = 'hospital.view_location'

    def get(self, request, hospital_id: int):
        hospital = get_object_or_404(Hospital, pk=hospital_id)
        return Response(analyze_graph_health(hospital))


class AdminFloorListCreateAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'GET': 'hospital.view_floor',
        'POST': 'hospital.add_floor',
    }

    def get(self, request):
        qs = Floor.objects.all().order_by('hospital_id', 'floor_number')
        hospital_id = request.query_params.get('hospital_id')
        if hospital_id and hospital_id.isdigit():
            qs = qs.filter(hospital_id=int(hospital_id))
        return Response(AdminFloorSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminFloorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        floor = serializer.save()
        return Response(AdminFloorSerializer(floor).data, status=status.HTTP_201_CREATED)


class AdminFloorDetailAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'PATCH': 'hospital.change_floor',
        'DELETE': 'hospital.delete_floor',
    }

    def patch(self, request, pk: int):
        floor = get_object_or_404(Floor, pk=pk)
        serializer = AdminFloorSerializer(floor, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk: int):
        floor = get_object_or_404(Floor, pk=pk)
        floor.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminDepartmentListCreateAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'GET': 'hospital.view_department',
        'POST': 'hospital.add_department',
    }

    def get(self, request):
        qs = Department.objects.select_related('primary_location').all()
        hospital_id = request.query_params.get('hospital_id')
        if hospital_id and hospital_id.isdigit():
            qs = qs.filter(hospital_id=int(hospital_id))
        return Response(AdminDepartmentSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminDepartmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dept = serializer.save()
        return Response(AdminDepartmentSerializer(dept).data, status=status.HTTP_201_CREATED)


class AdminDepartmentDetailAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'PATCH': 'hospital.change_department',
        'DELETE': 'hospital.delete_department',
    }

    def patch(self, request, pk: int):
        dept = get_object_or_404(Department, pk=pk)
        serializer = AdminDepartmentSerializer(dept, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk: int):
        dept = get_object_or_404(Department, pk=pk)
        dept.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminLocationListCreateAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'GET': 'hospital.view_location',
        'POST': 'hospital.add_location',
    }

    def get(self, request):
        qs = Location.objects.select_related('floor').all()
        hospital_id = request.query_params.get('hospital_id')
        if hospital_id and hospital_id.isdigit():
            qs = qs.filter(hospital_id=int(hospital_id))
        return Response(AdminLocationSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        loc = serializer.save()
        return Response(AdminLocationSerializer(loc).data, status=status.HTTP_201_CREATED)


class AdminLocationDetailAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'PATCH': 'hospital.change_location',
        'DELETE': 'hospital.delete_location',
    }

    def patch(self, request, pk: int):
        loc = get_object_or_404(Location, pk=pk)
        serializer = AdminLocationSerializer(loc, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk: int):
        loc = get_object_or_404(Location, pk=pk)
        loc.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminConnectionListCreateAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'GET': 'hospital.view_connection',
        'POST': 'hospital.add_connection',
    }

    def get(self, request):
        qs = Connection.objects.select_related('source', 'destination').all()
        hospital_id = request.query_params.get('hospital_id')
        if hospital_id and hospital_id.isdigit():
            qs = qs.filter(hospital_id=int(hospital_id))
        return Response(AdminConnectionSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminConnectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conn = serializer.save()
        return Response(AdminConnectionSerializer(conn).data, status=status.HTTP_201_CREATED)


class AdminConnectionDetailAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    perm_map = {
        'PATCH': 'hospital.change_connection',
        'DELETE': 'hospital.delete_connection',
    }

    def patch(self, request, pk: int):
        conn = get_object_or_404(Connection, pk=pk)
        serializer = AdminConnectionSerializer(conn, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk: int):
        conn = get_object_or_404(Connection, pk=pk)
        conn.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminFeedbackUpdateAPIView(APIView):
    permission_classes = [HasHospitalStaffPermission]
    required_perm = 'engagement.change_feedback'

    def patch(self, request, pk: int):
        fb = get_object_or_404(Feedback, pk=pk)
        serializer = AdminFeedbackStatusSerializer(fb, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(FeedbackSerializer(fb).data)
