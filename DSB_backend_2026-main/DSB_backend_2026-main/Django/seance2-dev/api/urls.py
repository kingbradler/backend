from django.urls import path, include

from .views import produit_list, produit_detail, produit_create, produit_update, produit_delete, OrderViewSet, OrderItemViewSet


urlpatterns = [
    path('produits/', produit_list, name='produit-list'),
    path('produits/<int:pk>/', produit_detail, name='produit-detail'),
    path('produits/create/', produit_create, name='produit-create'),
    path('produits/<int:pk>/update/', produit_update, name='produit-update'),
    path('produits/<int:pk>/delete/', produit_delete, name='produit-delete'),

    path('orders/', OrderViewSet.as_view({'get': 'list', 'post': 'create'}), name='order-list'),
    path('orders/<int:pk>/', OrderViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='order-detail'),

    path('order-items/<int:pk>/', OrderItemViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), name='orderitem-detail'),
    path('order-items/', OrderItemViewSet.as_view({'get': 'list', 'post': 'create'}), name='orderitem-list'),

]

# localhost:8000/api/v1/produits/
# localhost:8000/api/v1/orders/ ===(GET(lire tout) ou POST(ajouter un order))===
# localhost:8000/api/v1/orders/<int:pk>/ ===(GET(lire un order) ou PUT(modifier un order) ou DELETE(supprimer un order))===