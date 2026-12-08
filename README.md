# EduRisk : le parcours scolaire peut-il continuer jusqu'au lycée ?

Projet du module **Déploiement d'applications intelligentes**, encadré par **Pr. Hafssa NACIRI**.
EMSI, 5IASDR5, année universitaire 2026/2027. Réalisé par **Adam SAHTELLIL** (monôme).

[![Tests EduRisk](https://github.com/s7itta00/edurisk-deploiement-ia/actions/workflows/tests.yml/badge.svg)](https://github.com/s7itta00/edurisk-deploiement-ia/actions/workflows/tests.yml)

## Le problème

Au Maroc, beaucoup de communes ont des écoles primaires mais **aucun lycée public**. Pour continuer
ses études, l'élève doit alors quitter sa commune, et c'est souvent là que le parcours s'arrête.

EduRisk estime, pour une commune, **la probabilité qu'aucun lycée public n'y soit accessible**, explique
pourquoi (SHAP) et repère les communes **sans lycée dont le profil ressemble à celui des communes équipées** :
ce sont des candidates prioritaires pour un investissement.

## Les données

Liste des établissements scolaires publics (Ministère de l'Éducation nationale, avril 2011),
publiée sur [data.gov.ma](https://data.gov.ma) : **9 859 établissements**, agrégés en **1 506 communes**.
Cible : `sans_lycee` (72,6 % des communes). Fichier préparé tracé par son empreinte MD5.

## La chaîne MLOps

```
data.gov.ma (API CKAN, MD5)
   → préparation (pandas, 1 506 communes)
   → MLflow : suivi des essais + registre de modèles (v1 candidat, v2 production)
   → AutoML FLAML (LightGBM) + porte de qualité + démonstration d'une fuite de données rejetée
   → SHAP : explications globales et locales, fiche du modèle
   → API FastAPI sécurisée (clé, HTTPS, limite de débit, validation stricte)
   → image Docker (utilisateur non-root, aucun secret dans l'image, HEALTHCHECK)
   → application web Django (diagnostic, simulateur, priorités)
   → GitHub Actions : tests automatiques à chaque push
```

| Modèle (test : 377 communes) | ROC-AUC | F1 | Rappel |
|---|---|---|---|
| Référence majoritaire | 0,500 | 0,842 | 1,000 |
| Régression logistique | 0,900 | 0,920 | 0,982 |
| Forêt aléatoire (v1, candidat) | 0,887 | 0,921 | 0,982 |
| **AutoML FLAML / LightGBM (v2, production)** | **0,900** | **0,923** | **0,978** |
| Rejeté : fuite de données (`nb_total`) | 0,983 | | |

## Contenu du dépôt

| Dossier | Rôle |
|---|---|
| `notebooks/` | Notebook Google Colab : données, MLflow, AutoML, SHAP |
| `edurisk-api/` | API FastAPI sécurisée, modèle `model.pkl`, tests pytest, `Dockerfile` |
| `edurisk-web/` | Application web Django (HTML, CSS, JavaScript) |
| `captures/` | Captures d'écran utilisées dans le rapport et la présentation |
| `rapport/` | Rapport (Word, PDF) et présentation de soutenance |
| `.github/workflows/` | Intégration continue (tests, construction Docker, contrôle Django) |

## Lancer le projet (Windows, PowerShell)

### 1. L'API (Docker)

```powershell
cd edurisk-api
Copy-Item .env.example .env          # puis mettre une vraie clé dans .env
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python generer_certs.py            # certificats HTTPS de test dans certs/
docker build -t edurisk-api:1.0 .
docker run -d --name edurisk-api -p 8443:8000 --env-file .env -v "${PWD}\certs:/certs:ro" edurisk-api:1.0
python appel.py                      # appel de test en HTTPS
pytest -v                            # 11 tests
```

### 2. L'application web (Django)

```powershell
cd edurisk-web
Copy-Item .env.example .env          # même API_KEY que l'API, et une DJANGO_SECRET_KEY
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py runserver 127.0.0.1:8080
```

Puis ouvrir http://127.0.0.1:8080/.

## Sécurité

- Aucun secret dans Git : `.env`, clés et certificats sont exclus (`.gitignore`), des fichiers `.env.example` servent de modèle.
- La clé de l'API reste côté serveur : le navigateur parle à Django, et Django appelle l'API.
- L'API refuse les champs inconnus, les valeurs hors bornes et les appels sans clé, limite le débit (429) et ne journalise aucune donnée saisie.

## Limites

Données de 2011, aucune notion de distance ni de transport vers les communes voisines, et un modèle
qui apprend des corrélations (taille et statut urbain de la commune), pas des causes. EduRisk est un
outil d'aide à la décision : la décision reste humaine.
