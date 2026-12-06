from django.urls import path

from .views import (
    FavouriteDeleteAPIView,
    FavouriteListCreateAPIView,
    FeedbackListCreateAPIView,
    SearchHistoryAPIView,
)

app_name = 'engagement_api'

urlpatterns = [
    path('favourites/', FavouriteListCreateAPIView.as_view(), name='favourite_list_create'),
    path('favourites/<int:pk>/', FavouriteDeleteAPIView.as_view(), name='favourite_delete'),
    path('history/', SearchHistoryAPIView.as_view(), name='history'),
    path('feedback/', FeedbackListCreateAPIView.as_view(), name='feedback'),
]
