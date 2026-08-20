import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.core.validators import MaxValueValidator, MinValueValidator
# Create your models here.


class User(AbstractUser):
    groups = models.ManyToManyField(
        Group,
        related_name="api_user_set",
        related_query_name="user",
        blank=True,
        help_text="The groups this user belongs to.",
        verbose_name="groups",
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name="api_user_permissions",
        related_query_name="user",
        blank=True,
        help_text="Specific permissions for this user.",
        verbose_name="user permissions",
    )


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.nom


class Produit(models.Model):
    
    nom = models.CharField(max_length=100)
    description = models.TextField()
    prix = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField()
    image = models.ImageField(upload_to="produits/", null=True, blank=True)

    def __str__(self):
        return self.nom
    
    @property
    def is_in_stock(self):
        return self.stock > 0



class Order(models.Model):
    class StatusChoices(models.TextChoices):
        PENDING = "pending", "En Attente"
        COMPLETED = "completed", "Complete"
        CANCELED = "canceled", "Annulé"

    order_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    products = models.ManyToManyField(Produit, through="OrderItem", related_name="orders")
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=30, 
        choices=StatusChoices.choices, 
        default=StatusChoices.PENDING
    )


    def __str__(self):
        return f"Order {self.order_id} by {self.user.username}"



class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="elements")
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()

    @property
    def item_subtotal(self):
        return self.produit.prix * self.quantity

    def __str__(self):
        return f"{self.quantity} x {self.produit.nom} in Order {self.order.order_id}"
        




class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews")
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="reviews")
    note = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    commentaire = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "produit")
        ordering = ["-date_creation"]

    def __str__(self):
        return f"Avis de {self.user.username} sur {self.produit.nom} ({self.note}/5)"