from django.urls import path

from .views import feedback_page_view, saved_page_view

app_name = 'engagement'

urlpatterns = [
    path('saved/', saved_page_view, name='saved'),
    path('feedback/', feedback_page_view, name='feedback'),
]
