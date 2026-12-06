from django.urls import path

from .views import (
    AdminConnectionDetailAPIView,
    AdminConnectionListCreateAPIView,
    AdminDepartmentDetailAPIView,
    AdminDepartmentListCreateAPIView,
    AdminFeedbackUpdateAPIView,
    AdminFloorDetailAPIView,
    AdminFloorListCreateAPIView,
    AdminGraphHealthAPIView,
    AdminHospitalDetailAPIView,
    AdminLocationDetailAPIView,
    AdminLocationListCreateAPIView,
)

app_name = 'dashboard_api'

urlpatterns = [
    path('admin/hospitals/<int:hospital_id>/', AdminHospitalDetailAPIView.as_view(), name='hospital_detail'),
    path('admin/hospitals/<int:hospital_id>/health/', AdminGraphHealthAPIView.as_view(), name='graph_health'),
    path('admin/floors/', AdminFloorListCreateAPIView.as_view(), name='floor_list_create'),
    path('admin/floors/<int:pk>/', AdminFloorDetailAPIView.as_view(), name='floor_detail'),
    path('admin/departments/', AdminDepartmentListCreateAPIView.as_view(), name='department_list_create'),
    path('admin/departments/<int:pk>/', AdminDepartmentDetailAPIView.as_view(), name='department_detail'),
    path('admin/locations/', AdminLocationListCreateAPIView.as_view(), name='location_list_create'),
    path('admin/locations/<int:pk>/', AdminLocationDetailAPIView.as_view(), name='location_detail'),
    path('admin/connections/', AdminConnectionListCreateAPIView.as_view(), name='connection_list_create'),
    path('admin/connections/<int:pk>/', AdminConnectionDetailAPIView.as_view(), name='connection_detail'),
    path('admin/feedback/<int:pk>/', AdminFeedbackUpdateAPIView.as_view(), name='feedback_update'),
]
