from django.contrib import admin

from .models import Favourite, Feedback, SearchHistory


@admin.register(Favourite)
class FavouriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'label', 'created_at')
    search_fields = ('user__username', 'department__name')


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'session_key', 'start_location', 'destination_department', 'route_mode', 'created_at')
    list_filter = ('route_mode', 'hospital')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('hospital', 'category', 'rating', 'status', 'user', 'created_at')
    list_filter = ('status', 'category', 'rating', 'hospital')
    search_fields = ('message', 'user__username')
