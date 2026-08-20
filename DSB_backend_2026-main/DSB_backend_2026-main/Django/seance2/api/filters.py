import django_filters

from .models import Review


class ReviewFilter(django_filters.FilterSet):
    """
    Filtre declaratif django-filter.
    Contrairement a `filterset_fields = [...]` (egalite stricte uniquement),
    une classe FilterSet permet de definir des filtres personnalises :
    ici une plage de notes via ?note_min=3&note_max=5.
    """
    note_min = django_filters.NumberFilter(field_name="note", lookup_expr="gte")
    note_max = django_filters.NumberFilter(field_name="note", lookup_expr="lte")

    class Meta:
        model = Review
        fields = ["produit"]
