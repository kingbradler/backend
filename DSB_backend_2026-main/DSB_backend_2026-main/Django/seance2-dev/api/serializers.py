from rest_framework import serializers
from .models import Produit, Order, OrderItem   

class ProduitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Produit
        # fields = '__all__'
        fields = ( 'id', 'nom', 'description','prix', 'stock', 'is_in_stock')

    def validate_prix(self, value):
        if value < 0:
            raise serializers.ValidationError("Le prix ne peut pas être négatif.")
        return value



class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'order', 'produit', 'quantity', 'item_subtotal']


class OrderSerializer(serializers.ModelSerializer):
    elements = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['order_id', 'user', 'products', 'quantity', 'status', 'elements']