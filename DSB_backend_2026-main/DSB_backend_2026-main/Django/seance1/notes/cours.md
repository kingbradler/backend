# Les concepts clés de Django REST Framework (DRF)

> Présentation destinée aux débutants souhaitant comprendre comment fonctionne une API construite avec DRF.

---

## 1. Qu'est-ce que DRF ?

**Django REST Framework** est une boîte à outils construite sur Django qui permet de créer facilement des **API Web** (souvent au format JSON), utilisables par un frontend (React, Vue, mobile...) ou par d'autres services.

**Django seul** → sert des pages HTML.
**Django + DRF** → sert des données structurées (JSON) via des endpoints.

---

## 2. Les briques fondamentales

DRF repose sur un enchaînement logique :

```
Requête HTTP → URL → View → Serializer → Modèle → Base de données
                                ↓
                         Réponse JSON
```

| Brique | Rôle |
|---|---|
| **Modèle (Model)** | Décrit la structure des données en base |
| **Serializer** | Convertit les données Python ↔ JSON |
| **View** | Contient la logique métier (que faire de la requête) |
| **URL / Router** | Fait le lien entre une adresse et une vue |
| **Permission** | Définit qui a le droit d'accéder à quoi |
| **Authentication** | Vérifie l'identité de l'utilisateur |

---

## 3. Le Modèle (Model)

Un modèle Django classique — la source de vérité des données.

```python
from django.db import models

class Article(models.Model):
    titre = models.CharField(max_length=200)
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)
```

DRF n'invente rien ici : il s'appuie entièrement sur l'ORM Django existant.

---

## 4. Le Serializer

**Le cœur de DRF.** Il traduit :
- un objet Python (modèle) → JSON (pour la réponse)
- du JSON reçu → objet Python (pour la validation et la sauvegarde)

```python
from rest_framework import serializers
from .models import Article

class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ['id', 'titre', 'contenu', 'date_creation']
```

**Analogie simple** : le serializer est un traducteur bilingue entre "le monde Python/Django" et "le monde JSON échangé sur le réseau".

Il gère aussi la **validation** des données entrantes (types, champs obligatoires, contraintes personnalisées).

---

## 5. Les Views (vues)

C'est ici que la logique métier se passe : que faire quand une requête arrive ?

### a) APIView — contrôle total, écrit à la main

```python
from rest_framework.views import APIView
from rest_framework.response import Response

class ArticleListView(APIView):
    def get(self, request):
        articles = Article.objects.all()
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data)
```

### b) ViewSet — regroupe toutes les actions CRUD automatiquement

```python
from rest_framework import viewsets

class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
```

Un seul `ModelViewSet` fournit automatiquement : **liste, détail, création, modification, suppression** (les 5 actions CRUD).

---

## 6. Les URLs et les Routers

Plutôt que de déclarer chaque route à la main, DRF propose un **Router** qui génère automatiquement les URLs pour un ViewSet.

```python
from rest_framework.routers import DefaultRouter
from .views import ArticleViewSet

router = DefaultRouter()
router.register(r'articles', ArticleViewSet)

urlpatterns = router.urls
```

Cela génère automatiquement :

| Méthode HTTP | URL | Action |
|---|---|---|
| GET | `/articles/` | Liste tous les articles |
| POST | `/articles/` | Crée un article |
| GET | `/articles/{id}/` | Détail d'un article |
| PUT/PATCH | `/articles/{id}/` | Modifie un article |
| DELETE | `/articles/{id}/` | Supprime un article |

---

## 7. Les méthodes HTTP (rappel)

| Méthode | Signification | Équivalent CRUD |
|---|---|---|
| `GET` | Lire | Read |
| `POST` | Créer | Create |
| `PUT` | Remplacer entièrement | Update |
| `PATCH` | Modifier partiellement | Update |
| `DELETE` | Supprimer | Delete |

---

## 8. L'authentification

Vérifie **qui** fait la requête.

Méthodes courantes :
- **Session Authentication** — basée sur les cookies (utile en développement / avec l'admin Django)
- **Token Authentication** — un jeton simple envoyé dans l'en-tête
- **JWT (JSON Web Token)** — jeton signé, très utilisé en production, avec expiration et rafraîchissement

```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
}
```

---

## 9. Les permissions

Vérifie **ce que l'utilisateur a le droit de faire**, une fois identifié.

```python
from rest_framework.permissions import IsAuthenticated

class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
    permission_classes = [IsAuthenticated]
```

Permissions courantes fournies par DRF :
- `AllowAny` — accès libre
- `IsAuthenticated` — utilisateur connecté uniquement
- `IsAdminUser` — administrateurs uniquement
- `IsAuthenticatedOrReadOnly` — lecture libre, écriture réservée aux connectés

**Authentication vs Permission** :
> Authentication répond à *"Qui es-tu ?"*
> Permission répond à *"As-tu le droit de faire ça ?"*

---

## 10. La pagination

Évite de renvoyer des milliers de résultats d'un coup.

```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
}
```

Résultat : la réponse contient `count`, `next`, `previous` et `results`.

---

## 11. Les filtres, la recherche et le tri

Grâce à `django-filter`, on peut filtrer les résultats via l'URL :

```
GET /articles/?titre=Django
GET /articles/?ordering=-date_creation
GET /articles/?search=python
```

```python
class ArticleViewSet(viewsets.ModelViewSet):
    queryset = Article.objects.all()
    serializer_class = ArticleSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['titre']
```

---

## 12. Les codes de statut HTTP

DRF encourage l'usage correct des codes de réponse :

| Code | Signification |
|---|---|
| `200 OK` | Succès |
| `201 Created` | Ressource créée |
| `204 No Content` | Succès sans contenu (ex: suppression) |
| `400 Bad Request` | Données invalides |
| `401 Unauthorized` | Non authentifié |
| `403 Forbidden` | Authentifié mais non autorisé |
| `404 Not Found` | Ressource introuvable |

---

## 13. L'interface navigable (Browsable API)

L'un des grands atouts de DRF : en développement, chaque endpoint est consultable directement dans le navigateur, avec un formulaire interactif pour tester les requêtes — sans avoir besoin de Postman.

---

## 14. Schéma récapitulatif du flux d'une requête

```
Client (navigateur, app mobile...)
        │
        ▼
    URL / Router  ──────────►  quelle vue appeler ?
        │
        ▼
  Authentication  ──────────►  qui es-tu ?
        │
        ▼
    Permission    ──────────►  as-tu le droit ?
        │
        ▼
      View        ──────────►  logique métier
        │
        ▼
   Serializer     ──────────►  validation + conversion
        │
        ▼
      Model       ──────────►  base de données
        │
        ▼
   Réponse JSON  ◄──────────  retour au client
```

---

## 15. Pour aller plus loin

- Documentation officielle : https://www.django-rest-framework.org/
- `drf-spectacular` : génération automatique de documentation Swagger/OpenAPI
- `djangorestframework-simplejwt` : gestion des tokens JWT
- Tests d'API avec `APITestCase` (fourni par DRF)