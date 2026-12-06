from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.engagement.models import SearchHistory
from apps.hospital.models import Department
from apps.navigation.engine import (
    EmergencyDepartmentNotConfiguredError,
    InvalidLocationError,
    NoAccessibleRouteError,
    RouteNotFoundError,
    build_hospital_graph,
    find_emergency_route,
    find_shortest_path,
)

from .serializers import (
    EmergencyRouteRequestSerializer,
    RouteRequestSerializer,
    serialize_route_result,
)


def _record_search_history(request, result, destination_dept=None):
    user = request.user if request.user.is_authenticated else None
    session_key = ''
    if user is None:
        if not request.session.session_key:
            request.session.save()
        session_key = request.session.session_key or ''

    SearchHistory.objects.create(
        user=user,
        session_key=session_key,
        hospital_id=result.hospital_id,
        start_location_id=result.start_node.id,
        destination_department=destination_dept,
        destination_location_id=result.end_node.id,
        route_mode=result.mode,
    )


def _error_response_for_exception(exc: Exception) -> Response:
    if isinstance(exc, InvalidLocationError):
        return Response(
            {'detail': str(exc), 'code': 'invalid_location'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, NoAccessibleRouteError):
        return Response(
            {'detail': str(exc), 'code': 'no_accessible_route'},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    if isinstance(exc, RouteNotFoundError):
        return Response(
            {'detail': str(exc), 'code': 'route_not_found'},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    if isinstance(exc, EmergencyDepartmentNotConfiguredError):
        return Response(
            {'detail': str(exc), 'code': 'emergency_not_configured'},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    raise exc


class RouteCalculateView(APIView):
    """Calculate shortest normal or wheelchair-accessible multi-floor route."""

    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        hospital_id = data['hospital_id']
        start_id = data['start_location_id']
        wheelchair = data['wheelchair']

        destination_dept = None
        dest_location_id = data.get('destination_location_id')
        if data.get('destination_department_id'):
            destination_dept = Department.objects.filter(
                pk=data['destination_department_id'],
                hospital_id=hospital_id,
                is_active=True,
            ).first()
            if not destination_dept:
                return Response(
                    {
                        'detail': 'Selected destination department was not found in this hospital.',
                        'code': 'invalid_department',
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            if not destination_dept.primary_location_id:
                return Response(
                    {
                        'detail': f'Department "{destination_dept.name}" does not have a mapped location yet.',
                        'code': 'department_unmapped',
                    },
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            dest_location_id = destination_dept.primary_location_id

        try:
            graph = build_hospital_graph(hospital_id)
            result = find_shortest_path(
                graph,
                start_id=start_id,
                end_id=dest_location_id,
                wheelchair=wheelchair,
            )
        except (InvalidLocationError, RouteNotFoundError) as exc:
            return _error_response_for_exception(exc)

        _record_search_history(request, result, destination_dept=destination_dept)
        return Response(serialize_route_result(result, destination_department=destination_dept))


class EmergencyRouteView(APIView):
    """Calculate route from start location to the hospital's emergency department."""

    def post(self, request):
        serializer = EmergencyRouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        hospital_id = data['hospital_id']
        start_id = data['start_location_id']
        wheelchair = data['wheelchair']

        try:
            result = find_emergency_route(
                hospital_id=hospital_id,
                start_id=start_id,
                wheelchair=wheelchair,
            )
        except (
            InvalidLocationError,
            RouteNotFoundError,
            EmergencyDepartmentNotConfiguredError,
        ) as exc:
            return _error_response_for_exception(exc)

        emergency_dept = Department.objects.filter(
            hospital_id=hospital_id,
            primary_location_id=result.end_node.id,
            is_emergency=True,
            is_active=True,
        ).first()

        _record_search_history(request, result, destination_dept=emergency_dept)
        return Response(serialize_route_result(result, destination_department=emergency_dept))
