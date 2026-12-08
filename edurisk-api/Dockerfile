# Image de l'API EduRisk (chapitre 7 + bonnes pratiques du TP09)
# Meme version de Python que celle qui a entraine le modele (Colab : 3.13)
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# LightGBM a besoin de la bibliotheque OpenMP
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 1) Les dependances d'abord : couche mise en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Puis le code et le modele (jamais .env ni certs : voir .dockerignore)
COPY api/ api/
COPY models/ models/

# 3) Utilisateur sans privileges : le service ne tourne pas en root
RUN useradd --create-home app
USER app

EXPOSE 8000

# Sonde de sante utilisee par Docker (route publique /health)
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,ssl; urllib.request.urlopen('https://127.0.0.1:8000/health', context=ssl._create_unverified_context(), timeout=3)" || exit 1

# Le certificat et la cle sont montes au lancement (-v), jamais copies dans l'image
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", \
     "--ssl-certfile", "/certs/server.pem", "--ssl-keyfile", "/certs/server.key"]
