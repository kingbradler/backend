from rest_framework import serializers
from .models import User, Produit, Order, OrderItem, Categorie, Review, Adresse


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'password',
            'phone_number', 'date_naissance', 'avatar', 'is_verified',
        )
        read_only_fields = ('is_verified',)
        extra_kwargs = {'email': {'required': True}}

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password) # Permet de hacher le mot de passe avant de le stocker dans la base de données
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = ('id', 'nom', 'description')


class ProduitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Produit
        # fields = '__all__'
        fields = ('id', 'nom', 'description', 'prix', 'stock', 'is_in_stock', 'categorie')

    def validate_prix(self, value):
        if value < 0:
            raise serializers.ValidationError("Le prix ne peut pas être négatif.")
        return value


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ('id', 'user', 'produit', 'note', 'commentaire', 'date_creation')
        read_only_fields = ('date_creation',)

    def validate_note(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("La note doit être comprise entre 1 et 5.")
        return value


class AdresseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Adresse
        fields = ('id', 'user', 'rue', 'ville', 'code_postal', 'pays')



class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'order', 'produit', 'quantity', 'item_subtotal']


class OrderSerializer(serializers.ModelSerializer):
    elements = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['order_id', 'user', 'products', 'quantity', 'status', 'elements']