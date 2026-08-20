from rest_framework.permissions import BasePermission


class CanCreateProduct(BasePermission):
    """Autorise uniquement les utilisateurs connectés ayant la permission Django 'api.add_produit'."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_perm("api.add_produit")
        )


class IsAuthenticatedUnlessCreating(BasePermission):
    """Inscription (POST) ouverte à tous ; toute autre action requiert d'être connecté."""

    def has_permission(self, request, view):
        if request.method == "POST":
            return True
        return bool(request.user and request.user.is_authenticated)
