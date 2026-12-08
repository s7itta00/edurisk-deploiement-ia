"""Client de l'API EduRisk : le seul endroit du site qui connait l'URL et la cle de l'API."""
import requests
from django.conf import settings


class ApiIndisponible(Exception):
    pass


def _appel(methode, route, **kwargs):
    try:
        r = requests.request(methode, f"{settings.API_URL}{route}",
                             headers={"X-API-Key": settings.API_KEY},
                             verify=settings.API_CA, timeout=5, **kwargs)
    except requests.RequestException as e:
        raise ApiIndisponible(type(e).__name__) from e
    return r.status_code, r.json()


def predire(commune: dict):
    return _appel("POST", "/v1/predict", json=commune)


def infos_modele():
    return _appel("GET", "/v1/model-info")


def sante():
    return _appel("GET", "/health")
