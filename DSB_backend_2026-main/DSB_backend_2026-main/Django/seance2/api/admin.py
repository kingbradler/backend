from django.contrib import admin
from .models import Produit, Order, User, OrderItem, Categorie, Review, Adresse


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1  # Number of extra forms to display


class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]


admin.site.register(Order, OrderAdmin)

admin.site.register(Produit)
admin.site.register(User)
admin.site.register(Categorie)
admin.site.register(Review)
admin.site.register(Adresse)


