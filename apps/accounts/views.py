from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import UserProfileSerializer

User = get_user_model()


def _get_safe_redirect_url(request, candidate: str | None, default: str = '/') -> str:
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return default


def login_page_view(request):
    next_url = request.GET.get('next') or request.POST.get('next') or '/'
    safe_next = _get_safe_redirect_url(request, next_url)

    if request.user.is_authenticated:
        return redirect(safe_next)

    error = None
    identifier = ''

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if not identifier or not password:
            error = 'Please enter both your username or email and your password.'
        else:
            user = authenticate(request, username=identifier, password=password)
            if user is not None:
                login(request, user)
                return redirect(safe_next)
            error = 'Invalid username/email or password. Please check your credentials and try again.'

    return render(
        request,
        'auth/login.html',
        {
            'error': error,
            'identifier': identifier,
            'next_url': safe_next,
            'active_nav': 'login',
        },
    )


def register_page_view(request):
    if request.user.is_authenticated:
        return redirect('core:home')

    error = None
    next_url = request.GET.get('next') or request.POST.get('next') or '/'
    safe_next = _get_safe_redirect_url(request, next_url)
    form_data = {'username': '', 'email': '', 'prefers_wheelchair': False, 'prefers_voice': False}

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip() or None
        password = request.POST.get('password', '')
        confirm = request.POST.get('password_confirm', '')
        prefers_wheelchair = request.POST.get('prefers_wheelchair') == '1'
        prefers_voice = request.POST.get('prefers_voice') == '1'

        form_data = {
            'username': username,
            'email': email or '',
            'prefers_wheelchair': prefers_wheelchair,
            'prefers_voice': prefers_voice,
        }

        if not username:
            error = 'Username is required.'
        elif User.objects.filter(username__iexact=username).exists():
            error = 'This username is already taken.'
        elif email and User.objects.filter(email__iexact=email).exists():
            error = 'An account with this email already exists.'
        elif password != confirm:
            error = 'Passwords do not match.'
        else:
            try:
                validate_password(password)
            except ValidationError as exc:
                error = ' '.join(exc.messages)

        if not error:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=User.Role.PATIENT,
                prefers_wheelchair=prefers_wheelchair,
                prefers_voice=prefers_voice,
            )
            login(request, user)
            messages.success(request, 'Patient account created and signed in.')
            return redirect(safe_next)

    return render(
        request,
        'auth/register.html',
        {
            'error': error,
            'form_data': form_data,
            'next_url': safe_next,
            'active_nav': 'register',
        },
    )


@require_POST
def logout_page_view(request):
    next_url = request.POST.get('next') or request.GET.get('next') or '/'
    safe_next = _get_safe_redirect_url(request, next_url)
    logout(request)
    messages.success(request, 'You have been securely logged out.')
    return redirect(safe_next)


class CurrentUserProfileAPIView(APIView):
    """Get or update the signed-in user's accessibility preferences."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
