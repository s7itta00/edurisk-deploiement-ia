"""EduRisk : API REST securisee du modele edurisk@production.

Suit les six etapes du chapitre 8 (TP09) : chargement unique, schema d'entree,
schema de sortie, routes versionnees, journal, tests ; et les bonnes pratiques de
securite : cle d'API, secret hors du code, validation, limite de debit, erreurs discretes.
"""
import json
import logging
import os
import secrets
import time
import uuid
import warnings
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

# --- Configuration (aucun secret dans le code) -------------------------------------------
RACINE = Path(__file__).resolve().parent.parent
CLE_API = os.environ["API_KEY"]                                   # lu dans l'environnement (.env)
LIMITE = int(os.getenv("LIMITE_PAR_MINUTE", "60"))                # requetes par minute et par cle
ORIGINES = [o for o in os.getenv("ORIGINES_AUTORISEES", "").split(",") if o]  # site web (etape 8)
SEUIL = 0.5
# FLAML a entraine LightGBM avec des noms "Column_i" : avertissement sans effet sur les predictions
warnings.filterwarnings("ignore", message="X does not have valid feature names")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
journal = logging.getLogger("edurisk-api")

# --- 1. Chargement unique du modele, au demarrage ----------------------------------------
modele = joblib.load(RACINE / "models" / "model.pkl")
INFOS = json.loads((RACINE / "models" / "versions.json").read_text(encoding="utf-8"))
VERSION_MODELE = INFOS["modele"]                                  # "edurisk v2"
prep, clf = modele[0], modele[-1]
NOMS_TRANSFORMES = list(prep.get_feature_names_out())

app = FastAPI(title="EduRisk API",
              description="Risque de rupture du parcours scolaire public (commune sans lycee)",
              version="1.0.0")
if ORIGINES:
    app.add_middleware(CORSMiddleware, allow_origins=ORIGINES,
                       allow_methods=["GET", "POST"], allow_headers=["X-API-Key", "Content-Type"])

Region = Literal[
    "Chaouia - Ourdigha", "Doukala - Abda", "Fès - Boulmane", "Gharb - Chrarda - Beni Hssen",
    "Grand Casablanca", "Guelmim - Es-smara", "Laayoune- Boujdour - Sakia AlHamra",
    "Marrakech - Tensift - Al Haouz", "Meknès - Tafilalet", "Oued Ed - dhab - Lagouira",
    "Rabat - Salé - Zemmour - Zaer", "Sous - Massa - Draa", "Tadla - Azilal",
    "Tanger - Tetouan", "Taza - Al Hoceima - Taounate", "l'Oriental"]


# --- 2. Schema d'entree : ce que l'API accepte ------------------------------------------
class Commune(BaseModel):
    model_config = ConfigDict(extra="forbid")                     # champ inconnu = 422
    nb_primaire: int = Field(ge=0, le=300, description="ecoles primaires publiques")
    nb_college: int = Field(ge=0, le=100, description="colleges publics")
    nb_secteurs_scolaires: int = Field(ge=0, le=100, description="secteurs scolaires (ecoles meres rurales)")
    type_commune: Literal["Commune rurale", "Municipalite", "Arrondissement"]
    region: Region


# --- 3. Schema de sortie : ce que l'API renvoie ------------------------------------------
class Raison(BaseModel):
    variable: str
    contribution: float                                           # SHAP, en log-odds
    effet: Literal["augmente le risque", "diminue le risque"]


class Prediction(BaseModel):
    sans_lycee_probable: bool
    probabilite: float
    niveau: Literal["faible", "moyen", "eleve"]
    raisons: list[Raison]
    version_modele: str
    id_requete: str


# --- Securite : cle d'API + limite de debit ---------------------------------------------
schema_cle = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle(cle: str | None = Security(schema_cle)):
    if not cle or not secrets.compare_digest(cle, CLE_API):      # comparaison a temps constant
        raise HTTPException(status_code=401, detail="cle d'API absente ou invalide")
    return cle


appels = defaultdict(deque)


def limiter_debit(cle: str = Depends(verifier_cle)):
    maintenant = time.time()
    fenetre = appels[cle]
    while fenetre and maintenant - fenetre[0] > 60:
        fenetre.popleft()
    if len(fenetre) >= LIMITE:
        raise HTTPException(status_code=429, detail="trop de requetes, reessayez dans une minute")
    fenetre.append(maintenant)


@app.exception_handler(Exception)                                 # erreurs discretes
async def erreur_interne(request: Request, exc: Exception):
    rid = uuid.uuid4().hex[:8]
    journal.error("erreur id=%s type=%s", rid, type(exc).__name__)  # le detail reste cote serveur
    return JSONResponse(status_code=500, content={"detail": "erreur interne", "id_requete": rid})


def vers_dataframe(c: Commune) -> pd.DataFrame:
    d = c.model_dump()
    d["est_rural"] = int(c.type_commune == "Commune rurale")    # derive : evite les incoherences
    return pd.DataFrame([d])[INFOS["features"]]


def raisons(X: pd.DataFrame, n: int = 3) -> list[Raison]:
    """Contributions SHAP exactes calculees par LightGBM (pred_contrib), regroupees par variable."""
    contrib = clf.predict(prep.transform(X), pred_contrib=True)
    contrib = (contrib.toarray() if hasattr(contrib, "toarray") else contrib)[0][:-1]  # sans le biais
    par_variable = defaultdict(float)
    for nom, v in zip(NOMS_TRANSFORMES, contrib):
        brut = nom.split("__", 1)[1]
        variable = next((f for f in ("type_commune", "region") if brut.startswith(f + "_")), brut)
        par_variable[variable] += float(v)
    top = sorted(par_variable.items(), key=lambda t: -abs(t[1]))[:n]
    return [Raison(variable=k, contribution=round(v, 3),
                   effet="augmente le risque" if v > 0 else "diminue le risque") for k, v in top]


# --- 4. Routes versionnees ---------------------------------------------------------------
@app.get("/health")
def health():
    return {"statut": "ok", "modele_charge": modele is not None}


@app.get("/v1/model-info", dependencies=[Depends(limiter_debit)])
def model_info():
    return {"version_modele": VERSION_MODELE, "famille": type(clf).__name__,
            "variables_entree": list(Commune.model_fields), "seuil": SEUIL,
            "scikit_learn": INFOS["scikit-learn"], "lightgbm": INFOS["lightgbm"]}


@app.post("/v1/predict", response_model=Prediction, dependencies=[Depends(limiter_debit)])
def predict(c: Commune):
    debut = time.perf_counter()
    X = vers_dataframe(c)
    p = float(modele.predict_proba(X)[0, 1])
    rid = uuid.uuid4().hex[:8]
    duree = (time.perf_counter() - debut) * 1000
    # --- 5. Journal : identifiant, version, resultat, duree ; pas les donnees envoyees
    journal.info("prediction id=%s version=%s proba=%.4f duree_ms=%.1f", rid, VERSION_MODELE, p, duree)
    return Prediction(sans_lycee_probable=p > SEUIL, probabilite=round(p, 4),
                      niveau="eleve" if p >= 0.8 else "moyen" if p >= 0.5 else "faible",
                      raisons=raisons(X), version_modele=VERSION_MODELE, id_requete=rid)
