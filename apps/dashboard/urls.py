from django.urls import path

from .views import admin_dashboard_view, admin_verify_view

app_name = 'dashboard'

urlpatterns = [
    path('dashboard/', admin_dashboard_view, name='index'),
    path('dashboard/verify/', admin_verify_view, name='verify'),
]
