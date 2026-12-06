from django.urls import path

from .views import (
    DepartmentDirectoryView,
    FloorListView,
    FloorMapDetailView,
    HospitalListView,
    LocationSearchView,
    QRTokenLookupView,
)

app_name = 'hospital_api'

urlpatterns = [
    path('hospitals/', HospitalListView.as_view(), name='hospital_list'),
    path('hospitals/<int:hospital_id>/floors/', FloorListView.as_view(), name='floor_list'),
    path(
        'hospitals/<int:hospital_id>/floors/<int:floor_id>/map/',
        FloorMapDetailView.as_view(),
        name='floor_map_detail',
    ),
    path(
        'hospitals/<int:hospital_id>/locations/',
        LocationSearchView.as_view(),
        name='location_search',
    ),
    path(
        'hospitals/<int:hospital_id>/departments/',
        DepartmentDirectoryView.as_view(),
        name='department_directory',
    ),
    path('locations/qr/<str:qr_token>/', QRTokenLookupView.as_view(), name='qr_lookup'),
]
