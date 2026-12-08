"""Reglages du site EduRisk. Aucun secret ici : tout vient de .env (ou des variables du conteneur)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

# Connexion a l'API (cote serveur uniquement : la cle n'arrive jamais dans le navigateur)
API_URL = os.getenv("API_URL", "https://127.0.0.1:8443")
API_KEY = os.environ["API_KEY"]
API_CA = os.getenv("API_CA", str(BASE_DIR.parent / "edurisk-api" / "certs" / "client.pem"))

INSTALLED_APPS = ["django.contrib.staticfiles", "diagnostic"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",            # sert le CSS/JS meme avec DEBUG = 0
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",            # protection CSRF des POST
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "edurisk_web.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": False,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
WSGI_APPLICATION = "edurisk_web.wsgi.application"

DATABASES = {}                                               # aucune base : les donnees viennent de l'API et du CSV

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Casablanca"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
WHITENOISE_USE_FINDERS = True

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
