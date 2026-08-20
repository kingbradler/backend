# Séance 5 — Filtres, recherche, tri et pagination sur les endpoints de lecture

> Suite du cours DRF (voir [seance1/notes/cours.md](../../seance1/notes/cours.md) pour les bases, et [seance2/notes/cours_seance4.md](cours_seance4.md) pour l'auth & permissions). Ce document couvre le module annoncé en fin de séance 4 (§12) : une fois qu'un utilisateur a le droit de **lire** une liste, comment lui permettre de n'en récupérer que **la portion qui l'intéresse**.

---

## 1. Rappel du problème de départ

Avant ce module, `GET /produits/` renvoyait *tous* les produits, dans l'ordre de la base, sans aucun moyen de dire "seulement ceux de la catégorie Informatique" ou "seulement ceux en stock". Même chose pour `/orders/` (aucun filtre par statut, aucune restriction à l'utilisateur connecté) et `/reviews/` (aucun moyen de ne récupérer que les avis avec une bonne note).

Auth & permissions (séance 4) répondaient à *"qui a le droit de faire quoi"*. Ce module répond à une question différente : une fois le droit de lecture acquis, comment **réduire** ce qui est renvoyé, sans jamais forcer le client à tout récupérer pour filtrer lui-même côté frontend.

---

## 2. Deux façons de filtrer une liste

### 2.1 La version manuelle — `produit_list`

Les endpoints `Produit` sont des vues fonction (`@api_view`), pas des `ModelViewSet` : les backends de filtrage de DRF (`DjangoFilterBackend`, `SearchFilter`, `OrderingFilter`) ne s'y appliquent **pas automatiquement**, ils ne fonctionnent que sur les vues génériques et les viewsets. Sur ce type de vue, on filtre donc "à la main", directement sur le queryset :

```python
# api/views.py
PRODUIT_ORDERING_FIELDS = {"nom", "-nom", "prix", "-prix", "stock", "-stock"}

@api_view(['GET'])
def produit_list(request):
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
```

**À retenir** :
- `request.query_params` (pas `request.GET`, même si c'est équivalent en pratique) est la façon DRF-idiomatique de lire les paramètres d'URL.
- Le tri (`ordering`) est vérifié contre une **liste blanche** (`PRODUIT_ORDERING_FIELDS`) avant d'être passé à `order_by()`. Ne jamais faire `produits.order_by(request.query_params.get('ordering'))` directement : un client pourrait trier sur un champ arbitraire, voire injecter une syntaxe invalide qui fait planter la requête.
- Sur une vue manuelle, la pagination automatique globale (voir §5) **ne s'applique pas** — il faut instancier soi-même un paginator (`PageNumberPagination`) et appeler `paginate_queryset()` / `get_paginated_response()`.

### 2.2 La version déclarative — `DjangoFilterBackend`

Sur les `ModelViewSet` (Order, OrderItem, Categorie, Review, Adresse), on branche `django-filter` une fois pour toutes, globalement, dans `settings.py` :

```python
# backend/settings.py
INSTALLED_APPS = [
    ...
    "django_filters",   # necessaire pour DjangoFilterBackend
    "api",
]

REST_FRAMEWORK = {
    ...
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
}
```

Une fois ces backends déclarés par défaut, chaque `ModelViewSet` n'a plus qu'à lister les champs qu'il autorise à filtrer/rechercher/trier — DRF fait le reste :

```python
# api/views.py
class CategorieViewSet(viewsets.ModelViewSet):
    queryset = Categorie.objects.all()
    serializer_class = CategorieSerializer
    filterset_fields = ['nom']          # GET /categories/?nom=Informatique
    search_fields = ['nom', 'description']
    ordering_fields = ['nom']
```

**À retenir** : `filterset_fields = [...]` est un raccourci — DRF génère un `FilterSet` django-filter à la volée, avec un filtre **égalité stricte** par champ listé. C'est suffisant pour la majorité des cas (`nom`, `status`, `ville`...).

### 2.3 Aller plus loin — une classe `FilterSet` personnalisée

Quand une égalité stricte ne suffit pas (ex. une **plage** de notes), on écrit une classe `FilterSet` explicite :

```python
# api/filters.py
import django_filters
from .models import Review

class ReviewFilter(django_filters.FilterSet):
    note_min = django_filters.NumberFilter(field_name="note", lookup_expr="gte")
    note_max = django_filters.NumberFilter(field_name="note", lookup_expr="lte")

    class Meta:
        model = Review
        fields = ["produit"]
```

```python
# api/views.py
class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    filterset_class = ReviewFilter   # remplace filterset_fields quand on a une classe dediee
```

`GET /reviews/?produit=1&note_min=4&note_max=5` renvoie les avis du produit 1 notés entre 4 et 5. `field_name="note"` pointe vers le champ réel du modèle, `lookup_expr="gte"/"lte"` correspond aux lookups Django habituels (`note__gte`, `note__lte`).

**À retenir** : `filterset_fields` (raccourci) et `filterset_class` (classe dédiée) sont deux formats acceptés par `DjangoFilterBackend`, mutuellement exclusifs sur une même vue — on utilise le raccourci tant qu'une égalité stricte suffit, et on passe à une classe dès qu'il faut un filtre personnalisé (plage, choix multiples, filtre calculé...).

---

## 3. Recherche texte libre — `SearchFilter`

```python
class ReviewViewSet(viewsets.ModelViewSet):
    ...
    search_fields = ['commentaire', 'produit__nom']
```

`GET /reviews/?search=lent` fait un `icontains` sur `commentaire`, **et** sur `produit__nom` en traversant la relation `produit` (la syntaxe `champ__relation` fonctionne aussi dans `search_fields`, exactement comme dans un `filter()` Django classique).

**À retenir** : `SearchFilter` fait toujours un `OR` entre tous les champs listés (icontains insensible à la casse). Pour une recherche plus fine (préfixe, full-text, pondération), il faudrait une autre solution (ex. `SearchVector` de Postgres) — hors scope ici.

---

## 4. Tri dynamique — `OrderingFilter`

```python
class OrderViewSet(viewsets.ModelViewSet):
    ...
    ordering_fields = ['order_id', 'quantity', 'status']
    ordering = ['-order_id']   # tri par defaut si le client ne precise pas ?ordering=
```

`GET /orders/?ordering=-order_id` ou `?ordering=quantity`. Comme pour le filtrage manuel du §2.1, `ordering_fields` agit comme une **liste blanche** : un client ne peut trier que sur les champs explicitement autorisés, jamais sur un champ arbitraire du modèle.

---

## 5. Pagination — `PageNumberPagination`

```python
# backend/settings.py
REST_FRAMEWORK = {
    ...
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
}
```

Une fois configurée globalement, elle s'applique **automatiquement** à toutes les vues génériques et `ModelViewSet` (Order, OrderItem, Categorie, Review, Adresse, User) : chaque réponse liste devient `{"count": ..., "next": ..., "previous": ..., "results": [...]}` au lieu d'un tableau brut, et `?page=2` navigue.

**À retenir** — le piège déjà rencontré au §2.1 : cette config globale ne touche **pas** les vues `@api_view` comme `produit_list`, qui construisent leur `Response` à la main. C'est pour ça que `produit_list` instancie explicitement un `PageNumberPagination()` — sans ça, il resterait le seul endpoint de la liste à renvoyer *tout* le queryset d'un coup, silencieusement.

---

## 6. Combiner filtres et permissions

Un filtre dit *quel sous-ensemble*, une permission dit *qui a le droit*. Les deux se superposent, ils ne s'excluent pas — c'est `get_queryset()` qui les articule :

```python
class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    filterset_fields = ['status']
    ordering_fields = ['order_id', 'quantity', 'status']
    ordering = ['-order_id']

    def get_queryset(self):
        queryset = Order.objects.select_related('user').prefetch_related('elements__produit')
        user = self.request.user
        if user.is_authenticated and not user.is_staff:
            queryset = queryset.filter(user=user)   # <- restriction metier
        return queryset
```

`get_queryset()` renvoie déjà un sous-ensemble restreint à l'utilisateur connecté ; `DjangoFilterBackend`/`OrderingFilter` filtrent et trient **à l'intérieur** de ce sous-ensemble, jamais en dehors. Un utilisateur normal qui fait `GET /orders/?status=pending` ne voit donc que *ses* commandes en attente, jamais celles des autres ; un `is_staff=True` voit tout.

Même logique appliquée à `AdresseViewSet` (chacun ne voit que ses propres adresses) et `OrderItemViewSet` (filtré via `order__user=user`) — c'est directement la suite du conseil du §10.1 de la séance 4 ("permissions au niveau objet, pas seulement au niveau vue").

---

## 7. Éviter le piège des requêtes N+1

Dès qu'un queryset filtré/trié touche une relation (`categorie`, `user`, `elements__produit`...), Django peut se mettre à exécuter **une requête SQL par ligne** si on ne le lui dit pas explicitement.

| Méthode | Type de relation | Utilisé sur |
|---|---|---|
| `select_related('categorie')` | ForeignKey (jointure SQL directe) | `produit_list`, `OrderViewSet` (`user`), `ReviewViewSet` (`user`, `produit`), `AdresseViewSet` (`user`) |
| `prefetch_related('elements__produit')` | Reverse FK / M2M (requête séparée + jointure en Python) | `OrderViewSet` (les `OrderItem` d'une commande, eux-mêmes liés à un `Produit`) |

**À retenir** : `select_related` pour toute relation "vers un seul objet" (`ForeignKey`, `OneToOne`) — ça fait un `JOIN` SQL. `prefetch_related` pour toute relation "vers plusieurs objets" (`ManyToMany`, reverse `ForeignKey` comme `Order.elements`) — ça fait une deuxième requête, chargée d'un coup, plutôt qu'une par ligne parente.

---

## 8. Où c'est branché dans le projet

| Endpoint | Filtrage | Recherche | Tri | Restriction utilisateur | Anti N+1 |
|---|---|---|---|---|---|
| `GET /produits/` | manuel (`categorie`, `is_in_stock`) | manuel (`search`) | manuel, whitelist | — (public) | `select_related('categorie')` |
| `GET /orders/` | `filterset_fields = ['status']` | — | `ordering_fields` | `get_queryset()` → `user=self.request.user` sauf staff | `select_related` + `prefetch_related` |
| `GET /order-items/` | `filterset_fields = ['order']` | — | — | `get_queryset()` → `order__user=...` sauf staff | `select_related('order', 'produit')` |
| `GET /categories/` | `filterset_fields = ['nom']` | `search_fields` | `ordering_fields` | — (public) | — (pas de relation) |
| `GET /reviews/` | `ReviewFilter` (`produit`, `note_min`, `note_max`) | `search_fields` (traverse `produit__nom`) | `ordering_fields` | — | `select_related('user', 'produit')` |
| `GET /adresses/` | `filterset_fields = ['ville', 'pays']` | `search_fields` | `ordering_fields` | `get_queryset()` → `user=self.request.user` sauf staff | `select_related('user')` |

Exemples de requêtes prêts à l'emploi : section **10. FILTRES, RECHERCHE, TRI, PAGINATION** de [api/api.http](../api/api.http).

---

## 9. Récapitulatif des concepts DRF/Django abordés

| Concept | Où dans le code |
|---|---|
| Filtrage manuel via `request.query_params` sur une `@api_view` | `produit_list` |
| Whitelist de champs de tri (jamais `order_by(input_brut)`) | `PRODUIT_ORDERING_FIELDS`, `ordering_fields` |
| `DjangoFilterBackend` + `filterset_fields` (raccourci, égalité stricte) | `OrderViewSet`, `CategorieViewSet`, `OrderItemViewSet`, `AdresseViewSet` |
| Classe `django_filters.FilterSet` personnalisée (filtre range) | `ReviewFilter` (`api/filters.py`) |
| `SearchFilter` / `search_fields`, y compris à travers une relation (`produit__nom`) | `ReviewViewSet`, `CategorieViewSet`, `AdresseViewSet` |
| `OrderingFilter` / `ordering_fields` / `ordering` par défaut | `OrderViewSet`, `ReviewViewSet` |
| `DEFAULT_FILTER_BACKENDS` global vs pagination manuelle sur vue fonction | `settings.py`, `produit_list` |
| `PageNumberPagination` globale (`DEFAULT_PAGINATION_CLASS`) | `settings.py` |
| Superposition filtre + permission via `get_queryset()` | `OrderViewSet`, `OrderItemViewSet`, `AdresseViewSet` |
| `select_related` (FK) vs `prefetch_related` (M2M / reverse FK) | §7 |

---

## 10. Pistes pour la suite

1. **Appliquer le même filtrage manuel que `produit_list` à `produit_detail`/recherche par slug** si le projet final expose un catalogue public volumineux.
2. **Tester la pagination avec un vrai jeu de données** (>10 lignes par modèle) pour vérifier que `next`/`previous` se comportent comme attendu.
3. **Documenter les query params acceptés** dans le README ou en commentaire au-dessus de chaque vue (fait ici via les docstrings) — utile dès qu'une équipe frontend consomme l'API.
4. **Pour un vrai déploiement**, envisager `django-filter` avec des `FilterSet` plus riches (`CharFilter(lookup_expr='icontains')`, filtres multi-choix) plutôt que de multiplier les vues manuelles.
