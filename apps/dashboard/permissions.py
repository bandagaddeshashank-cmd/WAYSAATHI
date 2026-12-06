from rest_framework.permissions import BasePermission


class IsHospitalAdminOnly(BasePermission):
    """Allow access strictly to full Hospital Administrators or superusers."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, 'is_hospital_admin', False))


class HasHospitalStaffPermission(BasePermission):
    """
    Role-based + Django-permission check for Hospital Admins and permitted Hospital Staff.

    - Hospital Administrators (`ADMIN` / superuser) are permitted for all operations.
    - Hospital Staff (`STAFF`) are permitted only if they hold the view's required permission.
    - Patients and public visitors are always denied.
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False

        perm_map = getattr(view, 'perm_map', None)
        if perm_map is not None:
            required_perm = perm_map.get(request.method)
        else:
            required_perm = getattr(view, 'required_perm', None)

        if not required_perm:
            return bool(getattr(user, 'is_hospital_admin', False))

        has_hosp_perm = getattr(user, 'has_hospital_perm', None)
        if callable(has_hosp_perm):
            return has_hosp_perm(required_perm)
        return False


# Backwards-compatible alias
IsHospitalAdmin = IsHospitalAdminOnly
