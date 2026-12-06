from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver


@receiver(user_logged_in)
def grant_fresh_dashboard_ticket(sender, request, user, **kwargs):
    """Issue a one-time session ticket so /dashboard/ opens after login and requires re-auth on refresh."""
    if request is not None and hasattr(request, 'session'):
        request.session['dashboard_fresh_auth'] = True
