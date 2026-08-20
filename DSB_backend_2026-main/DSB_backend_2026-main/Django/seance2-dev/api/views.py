from django.shortcuts import render,get_object_or_404
from rest_framework import viewsets
from .models import Produit, Order, User,OrderItem
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.permissions import *
from .serializers import ProduitSerializer, OrderItemSerializer, OrderSerializer


# # Create your views here.
# class ProduitViewSet(viewsets.ModelViewSet):
#     queryset = Produit.objects.all()
#     serializer_class = ProduitSerializer



@api_view(['GET'])
def produit_list(request):
    produits = Produit.objects.all()
    permissions_classes = [IsAuthenticated]
    serializer = ProduitSerializer(produits, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def produit_detail(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    serializer = ProduitSerializer(produit)
    return Response(serializer.data)


@api_view(['POST'])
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
    queryset = Order.objects.all()
    serializer_class = OrderSerializer


#views for OrderItem
class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer  