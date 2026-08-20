from django.urls import path, include

from .views import (
    produit_list, produit_detail, produit_create, produit_update, produit_delete,
    UserViewSet, OrderViewSet, OrderItemViewSet, CategorieViewSet, ReviewViewSet, AdresseViewSet,
)
from .auth_views import LoginView, LogoutView, RefreshView, MeView, VerifyEmailView


urlpatterns = [
    path('produits/', produit_list, name='produit-list'),
    path('produits/<int:pk>/', produit_detail, name='produit-detail'),
    path('produits/create/', produit_create, name='produit-create'),
    path('produits/<int:pk>/update/', produit_update, name='produit-update'),
    path('produits/<int:pk>/delete/', produit_delete, name='produit-delete'),

    path('users/', UserViewSet.as_view({'get': 'list', 'post': 'create'}), name='user-list'),
    path('users/<int:pk>/', UserViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='user-detail'),

    path('orders/', OrderViewSet.as_view({'get': 'list', 'post': 'create'}), name='order-list'),
    path('orders/<int:pk>/', OrderViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='order-detail'),

    path('order-items/<int:pk>/', OrderItemViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='orderitem-detail'),
    path('order-items/', OrderItemViewSet.as_view({'get': 'list', 'post': 'create'}), name='orderitem-list'),

    path('categories/', CategorieViewSet.as_view({'get': 'list', 'post': 'create'}), name='categorie-list'),
    path('categories/<int:pk>/', CategorieViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='categorie-detail'),

    path('reviews/', ReviewViewSet.as_view({'get': 'list', 'post': 'create'}), name='review-list'),
    path('reviews/<int:pk>/', ReviewViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='review-detail'),

    path('adresses/', AdresseViewSet.as_view({'get': 'list', 'post': 'create'}), name='adresse-list'),
    path('adresses/<int:pk>/', AdresseViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='adresse-detail'),

    # Authentification par cookies HTTPOnly (JWT)
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/refresh/', RefreshView.as_view(), name='auth-refresh'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('auth/verify-email/<str:uidb64>/<str:token>/', VerifyEmailView.as_view(), name='auth-verify-email'),
]

# localhost:8000/api/v1/produits/
# localhost:8000/api/v1/orders/ ===(GET(lire tout) ou POST(ajouter un order))===
# localhost:8000/api/v1/orders/<int:pk>/ ===(GET(lire un order) ou PUT(modifier un order) ou DELETE(supprimer un order))===