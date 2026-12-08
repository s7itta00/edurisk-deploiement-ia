import csv
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from . import client_api

CHAMPS = ["nb_primaire", "nb_college", "nb_secteurs_scolaires", "type_commune", "region"]
LIBELLES = {"nb_primaire": "Écoles primaires", "nb_college": "Collèges",
            "nb_secteurs_scolaires": "Secteurs scolaires", "est_rural": "Milieu rural",
            "type_commune": "Type de commune", "region": "Région"}


@lru_cache
def communes():
    """1 506 communes (data.gov.ma, 2011) avec leur risque estime hors echantillon."""
    with open(Path(settings.BASE_DIR) / "data" / "communes_risque.csv", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    for c in lignes:
        for k in ("nb_primaire", "nb_college", "nb_lycee", "nb_secteurs_scolaires", "sans_lycee", "est_rural"):
            c[k] = int(c[k])
        c["risque"] = float(c["risque"])
    return lignes


def regions():
    return sorted({c["region"] for c in communes()})


@require_GET
def accueil(request):
    liste = [{k: c[k] for k in CHAMPS + ["commune", "province", "nb_lycee"]} for c in communes()]
    return render(request, "diagnostic/accueil.html",
                  {"regions": regions(), "communes": liste, "libelles": LIBELLES, "page": "accueil"})


@require_POST
def api_diagnostic(request):
    """Relais serveur : le navigateur parle a Django, Django parle a l'API avec la cle."""
    try:
        donnees = json.loads(request.body)
        commune = {k: donnees[k] for k in CHAMPS}
        for k in ("nb_primaire", "nb_college", "nb_secteurs_scolaires"):
            commune[k] = int(commune[k])
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"erreur": "Formulaire incomplet ou invalide."}, status=400)
    try:
        code, rep = client_api.predire(commune)
    except client_api.ApiIndisponible:
        return JsonResponse({"erreur": "Le service de prédiction est indisponible."}, status=503)
    if code == 422:
        return JsonResponse({"erreur": "Valeurs refusées par l'API (hors bornes ou inconnues)."}, status=422)
    if code != 200:
        return JsonResponse({"erreur": "Le service de prédiction a refusé la demande."}, status=502)
    for r in rep["raisons"]:
        r["libelle"] = LIBELLES.get(r["variable"], r["variable"])
    return JsonResponse(rep)


@require_GET
def api_sante(request):
    try:
        code, rep = client_api.sante()
        return JsonResponse({"ok": code == 200 and rep.get("modele_charge", False)})
    except client_api.ApiIndisponible:
        return JsonResponse({"ok": False})


@require_GET
def priorites(request):
    region = request.GET.get("region", "")
    sans = [c for c in communes() if c["sans_lycee"] == 1 and (not region or c["region"] == region)]
    manquants = sorted(sans, key=lambda c: c["risque"])[:15]          # profil "equipe" mais pas de lycee
    stats = []
    for r in regions():
        cs = [c for c in communes() if c["region"] == r]
        stats.append({"region": r, "nb": len(cs),
                      "pct_sans_lycee": round(100 * sum(c["sans_lycee"] for c in cs) / len(cs), 1)})
    stats.sort(key=lambda s: -s["pct_sans_lycee"])
    return render(request, "diagnostic/priorites.html",
                  {"manquants": manquants, "stats": stats, "regions": regions(),
                   "region": region, "page": "priorites"})


@require_GET
def modele(request):
    try:
        code, infos = client_api.infos_modele()
        infos = infos if code == 200 else None
    except client_api.ApiIndisponible:
        infos = None
    return render(request, "diagnostic/modele.html", {"infos": infos, "page": "modele"})
