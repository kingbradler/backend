# Séance 4 — Permissions personnalisées, gestion des utilisateurs, vérification par email, JWT en cookies et rate limiting

> Suite du cours DRF (voir [seance1/notes/cours.md](../../seance1/notes/cours.md) pour les bases : Model / Serializer / View / URL). Ce document couvre ce qui a été construit ce soir sur le projet `seance2`, jusqu'à la dernière brique du volet **auth & permissions** : le rate limiting.

---

## 1. Rappel du problème de départ

> *"J'ai créé une permission `CanCreateProduct` mais Souleymane arrive quand même à créer un produit alors qu'il n'a pas la permission."*

Deux bugs différents se cachaient derrière ce même symptôme. Les comprendre est l'occasion parfaite pour couvrir en profondeur **comment DRF applique réellement les permissions**.

---

## 2. Bug n°1 — une permission déclarée mais jamais appliquée

Code fautif :

```python
@api_view(['POST'])
def produit_create(request):
    serializer = ProduitSerializer(data=request.data)
    permission_classes = [CanCreateProduct]   # ← ne fait RIEN ici
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)
```

**Le piège** : `permission_classes = [...]` à l'intérieur du corps de la fonction n'est qu'une **variable locale ordinaire**. DRF ne va jamais la lire — elle est créée et oubliée à chaque appel, sans aucun effet.

Pour qu'une vue basée sur `@api_view` applique réellement des permissions, il faut le **décorateur** `@permission_classes(...)`, placé **au-dessus** de la fonction :

```python
from rest_framework.decorators import api_view, permission_classes
from .permissions import CanCreateProduct

@api_view(['POST'])
@permission_classes([CanCreateProduct])
def produit_create(request):
    serializer = ProduitSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)
```

**À retenir** : sur une `@api_view`, les hooks DRF (permissions, authentication, throttling…) se déclarent **par décorateur**, jamais par une simple affectation dans le corps de la fonction. Sur un `ModelViewSet`, c'est l'inverse : `permission_classes = [...]` est un **attribut de classe**, lu par DRF avant d'exécuter la méthode — ce n'est correct que parce que c'est au niveau de la classe, pas dans une méthode.

```python
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [CanCreateProduct]   # ✅ attribut de classe, lu par DRF
```

---

## 3. Écrire une permission personnalisée

`api/permissions.py` :

```python
from rest_framework.permissions import BasePermission

class CanCreateProduct(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_perm("api.add_produit")
        )
```

- On hérite de `BasePermission`.
- `has_permission(self, request, view)` est appelée **avant** l'exécution de la vue. Elle doit renvoyer `True` (accès autorisé) ou `False` (→ DRF renvoie automatiquement `403 Forbidden`).
- `request.user.has_perm("api.add_produit")` interroge le système de permissions **natif de Django** (`app_label.codename`), pas quelque chose de spécifique à DRF.

---

## 4. Bug n°2 — `is_superuser` court-circuite tout

Une fois le décorateur corrigé, Souleymane arrivait **toujours** à créer un produit. Diagnostic en shell :

```python
>>> u = User.objects.get(username='souleymane')
>>> u.is_superuser
True
>>> u.user_permissions.values_list('codename', flat=True)
['view_produit']          # pas add_produit !
>>> u.has_perm('api.add_produit')
True                      # quand même True !
```

**Explication** : dans Django, `has_perm()` répond **toujours `True`** pour un utilisateur `is_superuser=True`, quelles que soient ses permissions explicites. C'est un comportement volontaire du framework (le superuser "peut tout faire"), pas un bug du code.

| Concept | Rôle |
|---|---|
| `is_staff` | Accès à l'interface d'admin Django (`/admin/`) |
| `is_superuser` | Bypass **toutes** les vérifications `has_perm()` |
| `user_permissions` / `groups` | Permissions **fines**, réellement vérifiées seulement si `is_superuser=False` |

**À retenir** : pour tester une permission métier fine, il faut un compte **normal** (`is_superuser=False`), pas un compte admin.

---

## 5. Étendre le modèle `User`

`AbstractUser` fournit déjà `username`, `email`, `password`, `is_staff`, `is_superuser`, `date_joined`… Un vrai projet ajoute presque toujours des champs de profil :

```python
class User(AbstractUser):
    # ... groups / user_permissions déjà présents ...
    phone_number = models.CharField(max_length=20, blank=True)
    date_naissance = models.DateField(null=True, blank=True)
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    is_verified = models.BooleanField(default=False)
```

Comme pour tout changement de modèle :

```bash
python manage.py makemigrations api
python manage.py migrate api
```

`is_verified` sera au cœur de la partie 7 (vérification par email).

---

## 6. CRUD complet sur `User` — le piège du mot de passe

Exposer `User` en `ModelViewSet` classique serait **dangereux** : un `ModelSerializer` naïf stockerait le mot de passe **en clair** en base, et laisserait n'importe qui écrire `is_staff` ou `is_superuser` via l'API.

### 6.1 Serializer avec hashage explicite

```python
class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password',
                   'phone_number', 'date_naissance', 'avatar', 'is_verified')
        read_only_fields = ('is_verified',)     # jamais modifiable par le client
        extra_kwargs = {'email': {'required': True}}

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)             # ← hash bcrypt/PBKDF2, jamais de clair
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
```

Points clés :
- `password` est `write_only` → jamais renvoyé dans une réponse JSON.
- `set_password()` (et non `user.password = "..."`) applique le hashing configuré par Django (`AUTH_PASSWORD_VALIDATORS` / algorithme PBKDF2 par défaut).
- Les champs sensibles (`is_staff`, `is_superuser`, `is_verified`) sont **volontairement absents** ou en lecture seule : ils ne sont jamais dans `fields` en écriture, donc impossibles à modifier via une requête `POST`/`PUT`, même en les glissant dans le JSON.

### 6.2 Permission conditionnelle par méthode HTTP

L'inscription doit être **publique** (pas besoin d'être connecté pour créer un compte), mais lire/modifier/supprimer des utilisateurs doit être réservé aux connectés :

```python
class IsAuthenticatedUnlessCreating(BasePermission):
    def has_permission(self, request, view):
        if request.method == "POST":
            return True
        return bool(request.user and request.user.is_authenticated)
```

```python
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticatedUnlessCreating]
```

**À retenir** : une permission n'est pas forcément "tout ou rien" — `has_permission` a accès à `request.method`, on peut donc autoriser certaines actions et pas d'autres dans la même classe.

---

## 7. Vérification d'email par lien signé

Objectif : à l'inscription, envoyer un email contenant un lien unique ; en cliquant dessus, `is_verified` passe à `True`.

### 7.1 Ne jamais committer un secret SMTP

Le mot de passe d'application Gmail est un **vrai secret**, exactement comme n'importe quel mot de passe de production. Il ne doit **jamais** apparaître en dur dans un fichier suivi par git.

Solution : un fichier `.env` **gitignored**, chargé au démarrage par `python-dotenv` :

```python
# settings.py
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")   # charge seance2/.env (jamais commité)

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")          # pas de valeur par défaut réelle
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")  # idem
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
```

```
# seance2/.env  (dans .gitignore, jamais poussé sur le dépôt)
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
```

**À retenir** : `os.getenv("X")` sans deuxième argument renvoie `None` si la variable n'existe pas — c'est volontaire ici, pour ne **jamais** avoir de secret réel codé en dur comme valeur par défaut dans un fichier suivi par git.

### 7.2 Générer un lien de vérification signé et à usage unique

Django fournit déjà `PasswordResetTokenGenerator` (utilisé pour "mot de passe oublié"). On le détourne pour la vérification d'email, en le rendant **auto-invalidant** une fois utilisé :

```python
# api/tokens.py
from django.contrib.auth.tokens import PasswordResetTokenGenerator

class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    def _make_hash_value(self, user, timestamp):
        # inclut is_verified : dès que is_verified passe à True,
        # le hash change et l'ancien token devient invalide.
        return f"{user.pk}{timestamp}{user.is_verified}"

email_verification_token = EmailVerificationTokenGenerator()
```

Encodage de l'identifiant utilisateur dans l'URL (pas l'ID brut, pour éviter une valeur trop devinable en clair) :

```python
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
token = email_verification_token.make_token(user)
verify_url = f"{settings.BACKEND_BASE_URL}/api/v1/auth/verify-email/{uidb64}/{token}/"
```

### 7.3 Envoi de l'email

```python
def send_verification_email(user):
    ...
    send_mail(
        subject="Vérifiez votre adresse email",
        message=f"Cliquez sur ce lien : {verify_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
```

Déclenché automatiquement à la création d'un utilisateur, via le hook DRF `perform_create` (appelé par `ModelViewSet.create()` juste après validation) :

```python
class UserViewSet(viewsets.ModelViewSet):
    ...
    def perform_create(self, serializer):
        user = serializer.save()
        send_verification_email(user)
```

**À retenir** : `perform_create` est le bon endroit pour du code "à exécuter après la sauvegarde d'une création", sans dupliquer/réécrire la méthode `create()` complète du `ModelViewSet`.

### 7.4 Vérifier le lien

```python
class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        if user is None or not email_verification_token.check_token(user, token):
            return Response({"detail": "Lien invalide ou expiré."}, status=400)

        user.is_verified = True
        user.save(update_fields=["is_verified"])
        return Response({"detail": "Email vérifié avec succès."})
```

### 7.5 Schéma du flux complet

```
POST /users/  (inscription publique)
        │
        ▼
UserSerializer.create()  ──►  set_password()  ──►  utilisateur créé (is_verified=False)
        │
        ▼
perform_create()  ──►  send_verification_email()  ──►  email envoyé via SMTP Gmail
        │
        ▼
  Utilisateur clique sur le lien reçu
        │
        ▼
GET /auth/verify-email/<uidb64>/<token>/
        │
        ▼
  token valide ?  ──non──►  400 Bad Request
        │ oui
        ▼
  is_verified = True  ──►  200 OK
```

---

## 8. Authentification JWT dans des cookies HTTPOnly

Jusqu'ici, DRF authentifiait chaque requête via un header `Authorization: Bearer <token>`. Ce projet utilise une variante plus adaptée à un vrai frontend web : le token vit dans un **cookie HTTPOnly**, invisible et inaccessible en JavaScript côté navigateur (protection contre le vol de token par XSS).

### 8.1 Authentication class personnalisée

`django-rest-framework-simplejwt` fournit `JWTAuthentication`, qui lit le token dans le header. On la surcharge pour lire le cookie à la place :

```python
# api/authentication.py
from rest_framework_simplejwt.authentication import JWTAuthentication

class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.SIMPLE_JWT_ACCESS_COOKIE)
        if raw_token is None:
            return None
        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token
```

```python
# settings.py
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["api.authentication.CookieJWTAuthentication"],
    ...
}
```

**À retenir** : on ne réécrit pas toute la logique JWT (décodage, vérification de signature, expiration) — on hérite de `JWTAuthentication` et on ne change que *où* le token est cherché. Le reste (`get_validated_token`, `get_user`) est réutilisé tel quel.

### 8.2 Les 4 vues d'auth (`api/auth_views.py`)

| Vue | Rôle |
|---|---|
| `LoginView` | `authenticate(username=email, password=...)` → pose `access_token` + `refresh_token` en cookies |
| `LogoutView` | Blackliste le `refresh_token`, supprime les deux cookies |
| `RefreshView` | Lit le cookie `refresh_token`, repose un nouveau `access_token` |
| `MeView` | `IsAuthenticated` simple — prouve que le cookie authentifie bien la requête |

```python
COOKIE_KWARGS = {
    "httponly": True,              # inaccessible en JS (document.cookie)
    "secure": not settings.DEBUG,  # HTTPS obligatoire en prod
    "samesite": "Lax",             # limite (sans l'éliminer) le CSRF cross-site
}

def _set_auth_cookies(response, refresh_token):
    response.set_cookie(settings.SIMPLE_JWT_ACCESS_COOKIE, str(refresh_token.access_token),
                         max_age=..., **COOKIE_KWARGS)
    response.set_cookie(settings.SIMPLE_JWT_REFRESH_COOKIE, str(refresh_token),
                         max_age=..., **COOKIE_KWARGS)
```

**À retenir** : `authenticate(request, username=email, password=password)` — le paramètre s'appelle `username` même si le modèle a `USERNAME_FIELD = "email"` ; c'est l'API du backend d'authentification Django, pas le nom du champ.

### 8.3 Logout = blacklist, pas juste "supprimer le cookie"

Supprimer le cookie ne suffit pas : un attaquant qui aurait déjà copié le refresh token pourrait continuer à générer des access tokens après le "logout" du navigateur légitime. D'où l'app `rest_framework_simplejwt.token_blacklist` (installée + migrée) : `RefreshToken(refresh_token).blacklist()` invalide le token **côté serveur**, définitivement.

### 8.4 CORS : pourquoi c'est indispensable avec des cookies

Un frontend séparé (Vite sur `:5173`, par ex.) tourne sur une origine différente du backend (`:8000`). Par défaut le navigateur bloque l'envoi de cookies cross-origin ; il faut l'autoriser explicitement des deux côtés :

```python
CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]
CORS_ALLOW_CREDENTIALS = True   # sans ça, le navigateur n'envoie jamais les cookies
```

Côté frontend, l'appel `fetch`/`axios` doit aussi préciser `credentials: "include"`, sinon les cookies ne partent pas malgré la config serveur.

---

## 9. Rate limiting (throttling) — dernière brique du volet auth & permissions

Une permission dit *qui a le droit*. Un throttle dit *à quelle fréquence*. Les deux sont nécessaires : même un endpoit `AllowAny` comme `/auth/login/` doit être limité, sinon rien n'empêche un script d'essayer des milliers de mots de passe par minute (brute-force).

### 9.1 Throttling global (toutes les vues)

```python
# settings.py
REST_FRAMEWORK = {
    ...
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",   # limite par IP (utilisateurs non connectés)
        "rest_framework.throttling.UserRateThrottle",    # limite par utilisateur (connectés)
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "login": "5/min",
        "auth": "20/min",
    },
}
```

Ces deux classes s'appliquent **automatiquement à toute vue** (produits, orders, users…) dès qu'elles sont dans `DEFAULT_THROTTLE_CLASSES` — pas besoin de les répéter partout, exactement comme `DEFAULT_PERMISSION_CLASSES`.

### 9.2 Throttle scopé sur les vues sensibles

Pour un endpoint précis (login), le taux global (`anon: 100/hour`) est bien trop permissif face à du brute-force. `ScopedRateThrottle` permet un taux dédié par vue via `throttle_scope` :

```python
# api/auth_views.py
from rest_framework.throttling import ScopedRateThrottle

class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"   # doit correspondre à une clé de DEFAULT_THROTTLE_RATES
```

Même principe sur `RefreshView` et `VerifyEmailView` (scope `"auth"`, un peu plus large que `"login"`) : un token de vérification ou de refresh volé/deviné à répétition est aussi un vecteur d'attaque, juste moins critique qu'un mot de passe.

### 9.3 Comment DRF identifie "qui" throttle

- **`AnonRateThrottle`** / requête non authentifiée dans `ScopedRateThrottle` → clé basée sur l'**IP** du client.
- **`UserRateThrottle`** / requête authentifiée → clé basée sur l'**ID utilisateur**.

C'est pour ça que le throttle sur `/auth/login/` fonctionne même **avant** que l'utilisateur soit identifié : tant qu'il échoue, DRF n'a que l'IP, ce qui suffit à bloquer un script qui matraque le même endpoint.

### 9.4 Où sont stockés les compteurs ?

DRF s'appuie sur le **cache Django** (`django.core.cache`) pour compter les requêtes. Sans config `CACHES` explicite, Django utilise `LocMemCache` (mémoire du process) — suffisant en dev, mais **par-process** : avec plusieurs workers Gunicorn/uWSGI en prod, chaque worker aurait son propre compteur, et la limite réelle serait multipliée par le nombre de workers. *(Point à corriger avant un vrai déploiement — voir conseils ci-dessous.)*

### 9.5 Réponse quand la limite est dépassée

`429 Too Many Requests` avec un header `Retry-After: <secondes>`. Pas de crash, pas de 500 — le client est censé réessayer plus tard.

---

## 10. Conseils finaux pour le projet final (auth & permissions)

Le rate limiting clôt le volet auth & permissions de la formation. Avant de se lancer sur un projet final, quelques points à vérifier/creuser au-delà de ce qui a été fait ce soir :

1. **Permissions au niveau objet, pas seulement au niveau vue.** `IsAuthenticated` dit "il faut être connecté", mais rien n'empêche aujourd'hui un utilisateur connecté de lire/modifier l'`Adresse` ou la `Review` d'un autre. Pour un projet final, ajouter `has_object_permission` (ou filtrer `get_queryset()` avec `self.request.user`) pour restreindre chaque utilisateur à **ses propres** ressources (Orders, Adresses, Reviews).
2. **Ne jamais faire confiance à un champ "sensible" envoyé par le client.** Le réflexe `read_only_fields` vu sur `is_verified` (§6.1) doit s'appliquer à `is_staff`, `is_superuser`, `status` d'une commande, etc. — tout champ qui donnerait un privilège ou changerait un état métier s'il était modifiable librement.
3. **Rotation des refresh tokens en production.** Ici `ROTATE_REFRESH_TOKENS=False` pour rester simple pédagogiquement. En vrai projet : `ROTATE_REFRESH_TOKENS=True` + `BLACKLIST_AFTER_ROTATION=True`, pour qu'un refresh token volé ne reste pas valable pendant 7 jours entiers.
4. **Cache de throttling partagé en prod** (Redis/Memcached), pas le `LocMemCache` par défaut — sinon la limite réelle dépend du nombre de workers (§9.4).
5. **CSRF avec des cookies d'auth.** `SameSite=Lax` protège contre la plupart des CSRF (formulaires POST cross-site), mais pas contre tous les scénarios. Pour un projet exposé publiquement, envisager `SameSite=Strict` si l'UX le permet, ou une vérification d'`Origin`/`Referer` sur les requêtes qui modifient des données.
6. **Loguer/monitorer les échecs de login et les 429.** Un pic soudain de `401` sur `/auth/login/` ou de `429` est le signal d'une attaque en cours — utile même sans outillage sophistiqué (un simple log structuré suffit à démarrer).
7. **Toujours tester avec plusieurs rôles réels** (anonyme, utilisateur normal, staff, superuser) avant de considérer une permission "faite" — le bug `is_superuser` du §4 montre qu'un test uniquement en admin masque des failles.
8. **Secrets et config sensible toujours hors du repo** (`.env`, `SECRET_KEY`, `DEBUG=False` en prod) — ce qui est toléré ici pour un projet coursework (`CLAUDE.md` le documente explicitement) ne doit **jamais** passer tel quel en production.

---

## 11. Récapitulatif des concepts DRF/Django abordés ce soir

| Concept | Où dans le code |
|---|---|
| Décorateur `@permission_classes` vs attribut de classe `permission_classes` | `produit_create`, `UserViewSet` |
| `BasePermission.has_permission()` personnalisée | `CanCreateProduct`, `IsAuthenticatedUnlessCreating` |
| `has_perm()` et système de permissions Django natif | `CanCreateProduct` |
| `is_superuser` bypass automatique | diagnostic du bug Souleymane |
| Champs custom sur un `AbstractUser` + migrations | `phone_number`, `avatar`, `is_verified`... |
| Hashage de mot de passe (`set_password`) dans un serializer custom | `UserSerializer.create/update` |
| Champs en lecture seule pour éviter l'escalade de privilèges | `read_only_fields = ('is_verified',)` |
| Permission conditionnelle selon `request.method` | `IsAuthenticatedUnlessCreating` |
| Secrets hors du code source (`.env` + `python-dotenv`) | `settings.py`, `.gitignore` |
| Configuration SMTP (`EMAIL_BACKEND`, `send_mail`) | `auth_views.py` |
| Tokens signés à usage unique (`PasswordResetTokenGenerator`) | `api/tokens.py` |
| Encodage sûr d'un ID dans une URL (`urlsafe_base64_encode`) | lien de vérification |
| Hook `perform_create` d'un `ModelViewSet` | `UserViewSet` |
| `JWTAuthentication` surchargée pour lire un cookie au lieu du header `Authorization` | `CookieJWTAuthentication` |
| Cookies `HttpOnly` / `secure` / `SameSite` | `auth_views.py` (`COOKIE_KWARGS`) |
| Blacklist de refresh token à la déconnexion | `LogoutView`, `token_blacklist` |
| CORS + `CORS_ALLOW_CREDENTIALS` pour un frontend séparé | `settings.py` |
| Throttling global (`DEFAULT_THROTTLE_CLASSES`/`RATES`) vs scopé (`ScopedRateThrottle`) | `settings.py`, `LoginView`, `RefreshView`, `VerifyEmailView` |
| Différence permission (qui) vs throttle (à quelle fréquence) | §9 |

---

## 12. Prochain module — Gestion des requêtes avancées et filtres sur nos sorties du backend

Auth & permissions répondaient à *"qui a le droit de faire quoi"*. Le prochain module répond à une question différente : une fois qu'un utilisateur a le droit de **lire** une liste (produits, orders, reviews…), comment lui permettre de n'en récupérer que **la portion qui l'intéresse**, sans jamais renvoyer toute la table ?

Pour l'instant, `GET /produits/` renvoie *tous* les produits, dans l'ordre de la base, sans aucun moyen de dire "seulement ceux de la catégorie Informatique" ou "seulement ceux en stock". C'est ce point de départ que le module va combler.

### Ce qu'on va construire

1. **Filtrage par query params** — `GET /produits/?categorie=2&is_in_stock=true`, `GET /orders/?status=pending`, `GET /reviews/?note=5`. Deux approches seront vues :
   - la version "à la main" avec `request.query_params` dans une vue `@api_view` (comme `produit_list`) ;
   - la version déclarative avec **`django-filter`** (`DjangoFilterBackend` + une classe `FilterSet`) sur les `ModelViewSet` — beaucoup moins de code répétitif dès qu'il y a plusieurs champs filtrables.
2. **Recherche texte libre** — `GET /produits/?search=clavier`, via `SearchFilter` de DRF, sur les champs `nom`/`description`.
3. **Tri dynamique** — `GET /produits/?ordering=-prix` ou `?ordering=nom`, via `OrderingFilter`, avec une liste blanche de champs autorisés (jamais laisser trier sur n'importe quel champ arbitraire côté client).
4. **Pagination** — `PageNumberPagination` (ou `LimitOffsetPagination`) configurée globalement dans `REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"]`, pour ne plus jamais renvoyer une liste complète d'un coup une fois qu'il y a des milliers de lignes.
5. **Combiner filtres + permissions** — par exemple, un `OrderViewSet` qui à la fois restreint `get_queryset()` aux commandes de `self.request.user` (voir le conseil §10.1) *et* permet de filtrer/trier à l'intérieur de ce sous-ensemble : les deux mécanismes se superposent, ils ne s'excluent pas.
6. **Éviter le piège des requêtes N+1** — dès qu'un filtre ou un tri touche une relation (`categorie__nom`, `produit__prix`...), Django peut se mettre à exécuter une requête SQL par ligne. `select_related` (FK) et `prefetch_related` (M2M / reverse FK, comme `Order.elements`) seront couverts pour garder des listes filtrées rapides.

### Pourquoi maintenant

Le projet a déjà plusieurs endroits où ça manque concrètement : `produit_list` n'a aucun filtre alors que `Produit` a `categorie` et `is_in_stock` ; `OrderViewSet`/`ReviewViewSet` renvoient tout le monde sans pagination ; et rechercher un produit par nom nécessite aujourd'hui de tout récupérer côté client pour filtrer soi-même. Ce module comble exactement ces trous, sur les modèles déjà en place — pas besoin de nouveau modèle, juste de nouvelles capacités de lecture.
