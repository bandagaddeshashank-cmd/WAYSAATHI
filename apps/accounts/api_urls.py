from django.urls import path

from .views import CurrentUserProfileAPIView

app_name = 'accounts_api'

urlpatterns = [
    path('auth/me/', CurrentUserProfileAPIView.as_view(), name='me'),
]
