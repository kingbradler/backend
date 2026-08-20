# Créer et démarrer un projet API Django REST Framework (DRF) à zéro

## 1. Environnement virtuel

```bash
mkdir mon_projet_api
cd mon_projet_api
python3 -m venv venv
source venv/bin/activate      # Sur Windows : venv\Scripts\activate
```

## 2. Installation des packages

```bash
pip install -r requirements.txt
```

Ou, pour une installation minimale manuelle :

```bash
pip install django djangorestframework
pip freeze > requirements.txt
```

## 3. Créer le projet Django

```bash
django-admin startproject config .
```

Le `.` à la fin crée le projet dans le dossier courant (au lieu d'un sous-dossier supplémentaire).

## 4. Créer une application

```bash
python manage.py startapp api
```

## 5. Déclarer les apps dans `config/settings.py`

```python
INSTALLED_APPS = [
    ...
    'rest_framework',
    'api',
]
```

## 6. Migrer la base de données

```bash
python manage.py migrate
```

## 7. Créer un superutilisateur (optionnel, pour l'admin)

```bash
python manage.py createsuperuser
```

## 8. Lancer le serveur

```bash
python manage.py runserver
```

Le serveur tourne sur `http://127.0.0.1:8000/`.

---

## Structure de base pour une API

### `api/serializers.py`

```python
from rest_framework import serializers
from .models import MonModele

class MonModeleSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonModele
        fields = '__all__'
```

### `api/views.py`

```python
from rest_framework import viewsets
from .models import MonModele
from .serializers import MonModeleSerializer

class MonModeleViewSet(viewsets.ModelViewSet):
    queryset = MonModele.objects.all()
    serializer_class = MonModeleSerializer
```

### `api/urls.py`

```python
from rest_framework.routers import DefaultRouter
from .views import MonModeleViewSet

router = DefaultRouter()
router.register(r'monmodele', MonModeleViewSet)

urlpatterns = router.urls
```

### `config/urls.py`

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
]
```

Après avoir défini un modèle :

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Commandes utiles supplémentaires

```bash
# Vérifier les erreurs de configuration
python manage.py check

# Lancer un shell Django interactif
python manage.py shell

# Voir toutes les routes de l'API
python manage.py show_urls   # nécessite django-extensions

# Formater le code (si black/isort installés)
black .
isort .

# Lancer les tests
python manage.py test

# Générer un fichier .env à partir de python-decouple / django-environ
touch .env
```
