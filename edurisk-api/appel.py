"""Client de test de l'API EduRisk.

Usage :
  python appel.py                      -> fil rouge, avec la cle lue dans .env
  python appel.py --sans-cle           -> doit renvoyer 401
  python appel.py --url https://127.0.0.1:8443
"""
import json
import sys
from pathlib import Path

import requests

args = sys.argv[1:]
URL = args[args.index("--url") + 1] if "--url" in args else "https://127.0.0.1:8443"
CA = "certs/client.pem" if URL.startswith("https") else None    # certificat local (trustme)
CLE = Path(".env").read_text(encoding="utf-8").split("API_KEY=")[1].split()[0]
H = {} if "--sans-cle" in args else {"X-API-Key": CLE}

FIL_ROUGE = {"nb_primaire": 3, "nb_college": 0, "nb_secteurs_scolaires": 3,
             "type_commune": "Commune rurale", "region": "Marrakech - Tensift - Al Haouz"}

r = requests.get(f"{URL}/health", verify=CA, timeout=10)
print("GET  /health       ->", r.status_code, r.json())
r = requests.get(f"{URL}/v1/model-info", headers=H, verify=CA, timeout=10)
print("GET  /v1/model-info ->", r.status_code, r.json())
r = requests.post(f"{URL}/v1/predict", json=FIL_ROUGE, headers=H, verify=CA, timeout=10)
print("POST /v1/predict    ->", r.status_code)
print(json.dumps(r.json(), indent=2, ensure_ascii=False))
