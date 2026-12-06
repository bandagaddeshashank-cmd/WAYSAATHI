from django.http import JsonResponse
from django.shortcuts import render

from apps.hospital.models import Department, Floor, Hospital, Location


def health_check(request):
    """Lightweight health endpoint confirming the application is running."""
    return JsonResponse({'status': 'ok', 'service': 'waysaathi'})


def _get_active_hospital():
    return (
        Hospital.objects.filter(is_active=True)
        .select_related('emergency_department')
        .order_by('id')
        .first()
    )


def _resolve_qr_token(hospital, qr_token: str):
    if not hospital or not qr_token:
        return None
    return (
        Location.objects.select_related('floor')
        .filter(
            hospital=hospital,
            qr_token__iexact=qr_token.strip(),
            is_active=True,
            floor__is_active=True,
        )
        .first()
    )


def home_view(request):
    """User home page with destination search, QR start identification, and emergency launch."""
    hospital = _get_active_hospital()
    qr_token = request.GET.get('qr', '').strip()
    qr_location = _resolve_qr_token(hospital, qr_token)

    departments = []
    start_locations = []
    if hospital:
        departments = list(
            Department.objects.filter(hospital=hospital, is_active=True)
            .select_related('primary_location', 'primary_location__floor')
            .order_by('-is_emergency', 'name')
        )
        start_locations = list(
            Location.objects.filter(hospital=hospital, is_active=True, floor__is_active=True)
            .select_related('floor')
            .order_by('floor__floor_number', 'node_type', 'name')
        )

    return render(
        request,
        'home.html',
        {
            'hospital': hospital,
            'departments': departments,
            'start_locations': start_locations,
            'qr_token': qr_token,
            'qr_location': qr_location,
            'active_nav': 'home',
        },
    )


def directory_view(request):
    """Searchable and filterable hospital department directory."""
    hospital = _get_active_hospital()
    floors = []
    departments = []
    if hospital:
        floors = list(Floor.objects.filter(hospital=hospital, is_active=True).order_by('floor_number'))
        departments = list(
            Department.objects.filter(hospital=hospital, is_active=True)
            .select_related('primary_location', 'primary_location__floor')
            .order_by('name')
        )

    return render(
        request,
        'directory.html',
        {
            'hospital': hospital,
            'floors': floors,
            'departments': departments,
            'categories': Department.Category.choices,
            'active_nav': 'directory',
        },
    )


def navigate_view(request):
    """Interactive multi-floor SVG map and route navigation workspace."""
    hospital = _get_active_hospital()
    qr_token = request.GET.get('qr', '').strip()
    qr_location = _resolve_qr_token(hospital, qr_token)

    floors = []
    locations = []
    departments = []
    if hospital:
        floors = list(Floor.objects.filter(hospital=hospital, is_active=True).order_by('floor_number'))
        locations = list(
            Location.objects.filter(hospital=hospital, is_active=True, floor__is_active=True)
            .select_related('floor')
            .order_by('floor__floor_number', 'name')
        )
        departments = list(
            Department.objects.filter(hospital=hospital, is_active=True)
            .select_related('primary_location', 'primary_location__floor')
            .order_by('name')
        )

    initial_start_id = request.GET.get('start', '').strip()
    if not initial_start_id and qr_location:
        initial_start_id = str(qr_location.pk)
    elif not initial_start_id and locations:
        entrance = next(
            (loc for loc in locations if loc.node_type == Location.NodeType.ENTRANCE),
            locations[0],
        )
        initial_start_id = str(entrance.pk)

    user_prefers_wc = bool(
        request.user.is_authenticated and getattr(request.user, 'prefers_wheelchair', False)
    )
    user_prefers_voice = bool(
        request.user.is_authenticated and getattr(request.user, 'prefers_voice', False)
    )

    wheelchair_param = request.GET.get('wheelchair')
    if wheelchair_param is not None:
        initial_wheelchair = wheelchair_param in ('1', 'true', 'True', 'yes')
    else:
        initial_wheelchair = user_prefers_wc

    return render(
        request,
        'navigate.html',
        {
            'hospital': hospital,
            'floors': floors,
            'locations': locations,
            'departments': departments,
            'initial_start_id': initial_start_id,
            'initial_dest_dept_id': request.GET.get('dest_dept', '').strip(),
            'initial_dest_loc_id': request.GET.get('dest_loc', '').strip(),
            'initial_wheelchair': initial_wheelchair,
            'initial_emergency': request.GET.get('emergency', '') in ('1', 'true', 'True'),
            'initial_voice_enabled': user_prefers_voice,
            'qr_token': qr_token,
            'qr_location': qr_location,
            'active_nav': 'navigate',
        },
    )
