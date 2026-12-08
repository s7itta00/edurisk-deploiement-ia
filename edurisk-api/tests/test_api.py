import os

os.environ.setdefault("API_KEY", "cle-de-test")                  # cle factice, pour les tests seulement

from fastapi.testclient import TestClient  # noqa: E402

from api import main  # noqa: E402

client = TestClient(main.app)
H = {"X-API-Key": os.environ["API_KEY"]}
FIL_ROUGE = {"nb_primaire": 3, "nb_college": 0, "nb_secteurs_scolaires": 3,
             "type_commune": "Commune rurale", "region": "Marrakech - Tensift - Al Haouz"}
MEHDYA = {"nb_primaire": 2, "nb_college": 1, "nb_secteurs_scolaires": 0,
          "type_commune": "Municipalite", "region": "Gharb - Chrarda - Beni Hssen"}


def test_health():                                   # le service repond, le modele est charge
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["modele_charge"]


def test_fil_rouge():                                # meme valeur que dans Colab
    r = client.post("/v1/predict", json=FIL_ROUGE, headers=H)
    assert r.status_code == 200
    assert r.json()["probabilite"] == 0.9485
    assert r.json()["niveau"] == "eleve"
    assert r.json()["version_modele"] == "edurisk v2"


def test_raisons_fil_rouge():                        # explication locale (SHAP) dans la reponse
    raisons = client.post("/v1/predict", json=FIL_ROUGE, headers=H).json()["raisons"]
    assert raisons[0]["variable"] == "nb_primaire"
    assert raisons[0]["effet"] == "augmente le risque"


def test_mehdya_lycee_manquant():                    # profil urbain : risque faible
    r = client.post("/v1/predict", json=MEHDYA, headers=H)
    assert r.json()["probabilite"] < 0.5


def test_sans_cle():                                 # securite : cle obligatoire
    assert client.post("/v1/predict", json=FIL_ROUGE).status_code == 401


def test_mauvaise_cle():
    r = client.post("/v1/predict", json=FIL_ROUGE, headers={"X-API-Key": "admin"})
    assert r.status_code == 401


def test_valeur_negative():                          # validation : bornes
    r = client.post("/v1/predict", json=dict(FIL_ROUGE, nb_primaire=-1), headers=H)
    assert r.status_code == 422


def test_region_inconnue():                          # validation : liste fermee
    r = client.post("/v1/predict", json=dict(FIL_ROUGE, region="Atlantide"), headers=H)
    assert r.status_code == 422


def test_champ_inconnu():                            # validation : rien de plus que le contrat
    r = client.post("/v1/predict", json=dict(FIL_ROUGE, nb_lycee=0), headers=H)
    assert r.status_code == 422


def test_champ_manquant():
    corps = {k: v for k, v in FIL_ROUGE.items() if k != "region"}
    assert client.post("/v1/predict", json=corps, headers=H).status_code == 422


def test_limite_de_debit(monkeypatch):               # au-dela de la limite : 429
    monkeypatch.setattr(main, "LIMITE", 3)
    main.appels.clear()
    codes = [client.get("/v1/model-info", headers=H).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    main.appels.clear()
