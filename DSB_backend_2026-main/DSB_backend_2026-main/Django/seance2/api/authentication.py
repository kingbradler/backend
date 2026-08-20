from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieJWTAuthentication(JWTAuthentication):
    """Authentifie via le token JWT stocke dans un cookie HTTPOnly plutot
    que dans l'en-tete Authorization (utilise par le SimpleJWT par defaut)."""

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.SIMPLE_JWT_ACCESS_COOKIE)
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token
