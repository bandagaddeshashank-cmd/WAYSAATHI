from django.urls import path

from .views import login_page_view, logout_page_view, register_page_view

app_name = 'accounts'

urlpatterns = [
    path('login/', login_page_view, name='login'),
    path('register/', register_page_view, name='register'),
    path('logout/', logout_page_view, name='logout'),
]
