from django.urls import path

from .views import directory_view, health_check, home_view, navigate_view

app_name = 'core'

urlpatterns = [
    path('', home_view, name='home'),
    path('navigate/', navigate_view, name='navigate'),
    path('directory/', directory_view, name='directory'),
    path('health/', health_check, name='health_check'),
]
