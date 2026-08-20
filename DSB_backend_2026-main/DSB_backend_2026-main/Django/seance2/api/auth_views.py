from django.conf import settings
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .tokens import email_verification_token

# En dev (DEBUG=True) le cookie n'est pas marque "secure" pour fonctionner en http://localhost.
# En production, il doit toujours passer par https, d'ou secure=not DEBUG.
COOKIE_KWARGS = {
    "httponly": True,
    "secure": not settings.DEBUG,
    "samesite": "Lax",
}


def _set_auth_cookies(response, refresh_token):
    response.set_cookie(
        settings.SIMPLE_JWT_ACCESS_COOKIE,
        str(refresh_token.access_token),
        max_age=settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(),
        **COOKIE_KWARGS,
    )
    response.set_cookie(
        settings.SIMPLE_JWT_REFRESH_COOKIE,
        str(refresh_token),
        max_age=settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds(),
        **COOKIE_KWARGS,
    )


class LoginView(APIView):
    """POST {username, password} -> pose les cookies access_token/refresh_token HTTPOnly."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response({"detail": "Identifiants invalides."}, status=401)

        if not user.is_verified:
            return Response({"detail": "Veuillez vérifier votre adresse email avant de vous connecter."}, status=403)

        refresh = RefreshToken.for_user(user)
        response = Response({"id": user.id, "username": user.username, "email": user.email})
        _set_auth_cookies(response, refresh)
        return response


class LogoutView(APIView):
    """POST -> blackliste le refresh token et supprime les cookies."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.SIMPLE_JWT_REFRESH_COOKIE)
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass

        response = Response(status=204)
        response.delete_cookie(settings.SIMPLE_JWT_ACCESS_COOKIE)
        response.delete_cookie(settings.SIMPLE_JWT_REFRESH_COOKIE)
        return response


class RefreshView(APIView):
    """POST -> lit le refresh_token en cookie et repose un nouveau access_token."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.SIMPLE_JWT_REFRESH_COOKIE)
        if refresh_token is None:
            return Response({"detail": "Refresh token manquant."}, status=401)

        try:
            refresh = RefreshToken(refresh_token)
        except TokenError:
            return Response({"detail": "Refresh token invalide ou expire."}, status=401)

        response = Response({"detail": "Token rafraichi."})
        _set_auth_cookies(response, refresh)
        return response


def send_verification_email(user):
    """Envoie l'email de vérification avec un lien signé (uid + token) vers l'utilisateur."""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    verify_url = f"{settings.BACKEND_BASE_URL}/api/v1/auth/verify-email/{uidb64}/{token}/"

    send_mail(
        subject="Vérifiez votre adresse email",
        message=(
            f"Bonjour {user.username},\n\n"
            f"Cliquez sur ce lien pour vérifier votre adresse email :\n{verify_url}\n\n"
            "Ce lien expire après un certain délai."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


class VerifyEmailView(APIView):
    """GET /auth/verify-email/<uidb64>/<token>/ -> marque l'utilisateur comme vérifié."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        if user is None or not email_verification_token.check_token(user, token):
            return Response({"detail": "Lien de vérification invalide ou expiré."}, status=400)

        user.is_verified = True
        user.save(update_fields=["is_verified"])
        return Response({"detail": "Email vérifié avec succès."})


class MeView(APIView):
    """GET -> renvoie l'utilisateur courant, prouve que l'auth par cookie fonctionne."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({"id": user.id, "username": user.username, "email": user.email})
