# Framework principal
Django==5.1.4
djangorestframework==3.15.2

# Authentification JWT
djangorestframework-simplejwt==5.3.1

# Gestion des CORS (frontend séparé, React/Vue/etc.)
django-cors-headers==4.6.0

# Filtres avancés pour les querysets DRF
django-filter==24.3

# Documentation automatique de l'API (Swagger / OpenAPI)
drf-spectacular==0.28.0

# Gestion des variables d'environnement (.env)
django-environ==0.11.2

# Base de données PostgreSQL (retirer si SQLite suffit)
psycopg2-binary==2.9.10

# Serveur d'application en production
gunicorn==23.0.0

# Gestion des fichiers statiques en production
whitenoise==6.8.2

# Outils de développement (formatage, lint, tests)
black==24.10.0
isort==5.13.2
flake8==7.1.1
pytest==8.3.4
pytest-django==4.9.0