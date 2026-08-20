from django.db.models import Q
from django.shortcuts import render,get_object_or_404
from rest_framework import viewsets
from .models import Produit, Order, User,OrderItem, Categorie, Review, Adresse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from .serializers import (
    UserSerializer,
    ProduitSerializer,
    OrderItemSerializer,
    OrderSerializer,
    CategorieSerializer,
    ReviewSerializer,
    AdresseSerializer,
)
from rest_framework.permissions import IsAuthenticated
from .permissions import CanCreateProduct, IsAuthenticatedUnlessCreating
from .filters import ReviewFilter
from .auth_views import send_verification_email


#Views for User
class UserViewSet(viewsets.ModelViewSet):
    """
    Retrieve, update, and delete users is open to authenticated users only.
    User creation is open to all (POST)
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticatedUnlessCreating] 

    def perform_create(self, serializer):
        user = serializer.save()
        send_verification_email(user)

# # Create your views here.
# class ProduitViewSet(viewsets.ModelViewSet):
#     queryset = Produit.objects.all()
#     serializer_class = ProduitSerializer



# Champs sur lesquels le tri est autorise : jamais accepter un ?ordering=... arbitraire
# venant du client, sinon on peut trier sur des champs sensibles ou inexistants.
PRODUIT_ORDERING_FIELDS = {"nom", "-nom", "prix", "-prix", "stock", "-stock"}


@api_view(['GET'])
def produit_list(request):
    """
    Filtrage "a la main" (sans django-filter), pour montrer ce que fait
    DjangoFilterBackend/SearchFilter/OrderingFilter en coulisses sur les ModelViewSet :
      ?categorie=2         -> filtre exact sur la categorie
      ?is_in_stock=true    -> filtre calcule (stock > 0)
      ?search=clavier      -> recherche texte libre sur nom/description
      ?ordering=-prix       -> tri, uniquement sur une liste blanche de champs
    """
    produits = Produit.objects.select_related('categorie').all()

    categorie_id = request.query_params.get('categorie')
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)

    is_in_stock = request.query_params.get('is_in_stock')
    if is_in_stock is not None:
        if is_in_stock.lower() in ('true', '1'):
            produits = produits.filter(stock__gt=0)
        elif is_in_stock.lower() in ('false', '0'):
            produits = produits.filter(stock=0)

    search = request.query_params.get('search')
    if search:
        produits = produits.filter(Q(nom__icontains=search) | Q(description__icontains=search))

    ordering = request.query_params.get('ordering')
    if ordering in PRODUIT_ORDERING_FIELDS:
        produits = produits.order_by(ordering)

    paginator = PageNumberPagination()
    paginator.page_size = 10
    page = paginator.paginate_queryset(produits, request)
    serializer = ProduitSerializer(page, many=True)
    return paginator.get_paginated_response(serializer.data)

@api_view(['GET'])
def produit_detail(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    serializer = ProduitSerializer(produit)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([CanCreateProduct])
def produit_create(request):
    serializer = ProduitSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)

@api_view(['PUT'])
def produit_update(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    serializer = ProduitSerializer(produit, data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=400)


@api_view(['DELETE'])
def produit_delete(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    produit.delete()
    return Response(status=204)



#Views for Order

class OrderViewSet(viewsets.ModelViewSet):
    """
    ?status=pending          -> filtre declaratif (DjangoFilterBackend)
    ?ordering=-order_id       -> tri (OrderingFilter)
    get_queryset() restreint chaque utilisateur a SES commandes (sauf staff) :
    filtres/tri et permissions se superposent, ils ne s'excluent pas.
    """
    serializer_class = OrderSerializer
    filterset_fields = ['status']
    ordering_fields = ['order_id', 'quantity', 'status']
    ordering = ['-order_id']

    def get_queryset(self):
        queryset = Order.objects.select_related('user').prefetch_related('elements__produit')
        user = self.request.user
        if user.is_authenticated and not user.is_staff:
            queryset = queryset.filter(user=user)
        return queryset


#views for OrderItem
class OrderItemViewSet(viewsets.ModelViewSet):
    """?order=3 -> tous les elements d'une commande donnee."""
    serializer_class = OrderItemSerializer
    filterset_fields = ['order']

    def get_queryset(self):
        queryset = OrderItem.objects.select_related('order', 'produit')
        user = self.request.user
        if user.is_authenticated and not user.is_staff:
            queryset = queryset.filter(order__user=user)
        return queryset


#Views for Categorie
class CategorieViewSet(viewsets.ModelViewSet):
    """?nom=Informatique / ?search=info / ?ordering=nom"""
    queryset = Categorie.objects.all()
    serializer_class = CategorieSerializer
    filterset_fields = ['nom']
    search_fields = ['nom', 'description']
    ordering_fields = ['nom']


#Views for Review
class ReviewViewSet(viewsets.ModelViewSet):
    """
    ?produit=1&note_min=4&note_max=5 -> filtre range via ReviewFilter (api/filters.py)
    ?search=lent                     -> recherche sur le commentaire et le nom du produit
    """
    serializer_class = ReviewSerializer
    filterset_class = ReviewFilter
    search_fields = ['commentaire', 'produit__nom']
    ordering_fields = ['note', 'date_creation']

    def get_queryset(self):
        return Review.objects.select_related('user', 'produit')


#Views for Adresse
class AdresseViewSet(viewsets.ModelViewSet):
    """?ville=Abidjan&pays=Cote d'Ivoire ; restreint aux adresses de l'utilisateur (sauf staff)."""
    serializer_class = AdresseSerializer
    filterset_fields = ['ville', 'pays']
    search_fields = ['ville', 'rue']
    ordering_fields = ['ville']

    def get_queryset(self):
        queryset = Adresse.objects.select_related('user')
        user = self.request.user
        if user.is_authenticated and not user.is_staff:
            queryset = queryset.filter(user=user)
        return queryset