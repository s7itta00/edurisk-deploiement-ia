"""Cree une autorite de test et un certificat HTTPS pour localhost (dossier certs/, hors Git)."""
import sys
from pathlib import Path

import trustme

dossier = Path(sys.argv[1] if len(sys.argv) > 1 else "certs")
dossier.mkdir(exist_ok=True)
ca = trustme.CA()
cert = ca.issue_cert("localhost", "127.0.0.1", "::1")
cert.private_key_pem.write_to_path(dossier / "server.key")
cert.cert_chain_pems[0].write_to_path(dossier / "server.pem")
ca.cert_pem.write_to_path(dossier / "client.pem")      # a donner aux clients (appel.py, Django)
print(f"Certificats ecrits dans {dossier}/")
