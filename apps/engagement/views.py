from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.views import _get_active_hospital
from apps.dashboard.permissions import HasHospitalStaffPermission
from apps.hospital.models import Department, Location

from .models import Favourite, Feedback, SearchHistory
from .serializers import FavouriteSerializer, FeedbackSerializer, SearchHistorySerializer


def _ensure_session_key(request) -> str:
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key or ''


def saved_page_view(request):
    """Display saved favourites (for signed-in users) and recent route search history."""
    hospital = _get_active_hospital()
    favourites = []
    if request.user.is_authenticated:
        favourites = list(
            Favourite.objects.filter(user=request.user)
            .select_related('department', 'department__primary_location', 'department__primary_location__floor')
        )

    if request.user.is_authenticated:
        history = list(
            SearchHistory.objects.filter(user=request.user)
            .select_related('start_location', 'destination_department', 'destination_location')[:20]
        )
    else:
        session_key = request.session.session_key
        history = (
            list(
                SearchHistory.objects.filter(session_key=session_key)
                .select_related('start_location', 'destination_department', 'destination_location')[:20]
            )
            if session_key
            else []
        )

    return render(
        request,
        'saved.html',
        {
            'hospital': hospital,
            'favourites': favourites,
            'history': history,
            'active_nav': 'saved',
        },
    )


def feedback_page_view(request):
    """Visitor feedback submission page."""
    hospital = _get_active_hospital()
    locations = []
    if hospital:
        locations = list(
            Location.objects.filter(hospital=hospital, is_active=True, floor__is_active=True)
            .select_related('floor')
            .order_by('floor__floor_number', 'name')
        )
    return render(
        request,
        'feedback.html',
        {
            'hospital': hospital,
            'locations': locations,
            'categories': Feedback.Category.choices,
            'active_nav': 'feedback',
        },
    )


class FavouriteListCreateAPIView(APIView):
    """List or add favourite departments for the signed-in user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        favs = Favourite.objects.filter(user=request.user).select_related(
            'department', 'department__primary_location', 'department__primary_location__floor'
        )
        return Response(FavouriteSerializer(favs, many=True).data)

    def post(self, request):
        department_id = request.data.get('department')
        department = get_object_or_404(Department, pk=department_id, is_active=True)
        label = (request.data.get('label') or '').strip()

        fav, created = Favourite.objects.get_or_create(
            user=request.user,
            department=department,
            defaults={'label': label},
        )
        if not created and label:
            fav.label = label
            fav.save(update_fields=['label'])
        return Response(
            FavouriteSerializer(fav).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class FavouriteDeleteAPIView(APIView):
    """Delete a user's own favourite department."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk: int):
        fav = get_object_or_404(Favourite, pk=pk, user=request.user)
        fav.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SearchHistoryAPIView(APIView):
    """View or clear search history for the current authenticated user or anonymous session."""

    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            qs = SearchHistory.objects.filter(user=request.user)
        else:
            session_key = request.session.session_key
            qs = SearchHistory.objects.filter(session_key=session_key) if session_key else SearchHistory.objects.none()

        qs = qs.select_related(
            'start_location',
            'start_location__floor',
            'destination_department',
            'destination_department__primary_location',
            'destination_department__primary_location__floor',
            'destination_location',
            'destination_location__floor',
        )[:20]
        return Response(SearchHistorySerializer(qs, many=True).data)

    def delete(self, request):
        if request.user.is_authenticated:
            SearchHistory.objects.filter(user=request.user).delete()
        elif request.session.session_key:
            SearchHistory.objects.filter(session_key=request.session.session_key).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FeedbackListCreateAPIView(APIView):
    """Allow anyone to submit feedback; restrict listing to admins or permitted staff."""

    required_perm = 'engagement.view_feedback'

    def get_permissions(self):
        if self.request.method == 'GET':
            return [HasHospitalStaffPermission()]
        return [AllowAny()]

    def get(self, request):
        qs = Feedback.objects.select_related('user', 'related_location', 'hospital').all()
        status_filter = request.query_params.get('status', '').strip().upper()
        if status_filter:
            qs = qs.filter(status=status_filter)
        return Response(FeedbackSerializer(qs, many=True).data)

    def post(self, request):
        serializer = FeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        feedback = serializer.save(
            user=request.user if request.user.is_authenticated else None,
        )
        return Response(FeedbackSerializer(feedback).data, status=status.HTTP_201_CREATED)
