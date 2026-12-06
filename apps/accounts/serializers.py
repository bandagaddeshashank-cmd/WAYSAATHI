from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    is_hospital_admin = serializers.BooleanField(read_only=True)
    is_hospital_staff = serializers.BooleanField(read_only=True)
    has_dashboard_access = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'role',
            'prefers_wheelchair',
            'prefers_voice',
            'is_hospital_admin',
            'is_hospital_staff',
            'has_dashboard_access',
        ]
        read_only_fields = [
            'id',
            'username',
            'role',
            'is_hospital_admin',
            'is_hospital_staff',
            'has_dashboard_access',
        ]
