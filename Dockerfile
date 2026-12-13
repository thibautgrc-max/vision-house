# ==================================================
# VISION HOUSE - CENTRE DE CONTROLE
# VERSION 0.1.0
# CONFIGURATION DU SERVEUR
# ==================================================

FROM python:3.12-slim

# Configuration Python

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

# Configuration de l'application

ENV PORT=8000
ENV DATABASE_PATH=/data/vision_house.db

WORKDIR /app

# Installation des dependances

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Creation d'un utilisateur non administrateur

RUN groupadd --system visionhouse \
    && useradd --system \
        --gid visionhouse \
        --home-dir /app \
        visionhouse

# Importation du logiciel

COPY --chown=visionhouse:visionhouse . .

# Creation du dossier de stockage permanent

RUN mkdir -p /data \
    && chown -R visionhouse:visionhouse /data /app

VOLUME ["/data"]

# Execution sans privileges administrateur

USER visionhouse

# Port du serveur

EXPOSE 8000

# Verification de la disponibilite du serveur

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import socket; s=socket.create_connection(('127.0.0.1',8000),3); s.close()" || exit 1

# Demarrage du serveur de production

CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 120 --access-logfile - --error-logfile - app:app"]

# ==================================================
# FIN DE LA CONFIGURATION VISION HOUSE
# ==================================================
