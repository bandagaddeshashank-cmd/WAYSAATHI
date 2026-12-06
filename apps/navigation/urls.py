from django.urls import path

from .views import EmergencyRouteView, RouteCalculateView

app_name = 'navigation_api'

urlpatterns = [
    path('navigation/route/', RouteCalculateView.as_view(), name='route_calculate'),
    path('navigation/emergency/', EmergencyRouteView.as_view(), name='route_emergency'),
]
