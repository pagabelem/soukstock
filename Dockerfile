# =============================================================================
#  Dockerfile de SoukStock
#  Construction :  docker build -t kubesouk:v1 --build-arg APP_VERSION=v1 .
#                  docker build -t kubesouk:v2 --build-arg APP_VERSION=v2 .
#  Les deux images ne diffèrent que par APP_VERSION : c'est suffisant pour
#  voir le rolling update et le rollback dans le frontend (Partie 8).
# =============================================================================

# Image de base légère avec Python 3.12
FROM python:3.12-slim

# Version de l'application, passée au moment du build
ARG APP_VERSION=v1
ENV APP_VERSION=${APP_VERSION} \
    PYTHONUNBUFFERED=1

WORKDIR /app

# On copie d'abord requirements.txt pour profiter du cache Docker :
# les dépendances ne sont réinstallées que si ce fichier change.
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis le code de l'application (app.py, cron_report.py, templates/)
COPY app/ .

# Port écouté par gunicorn
EXPOSE 5000

# 1 worker + 4 threads : l'état des démos (sonde cassée, stress) est partagé
# dans un seul processus. "exec" implicite : gunicorn est le PID 1.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--access-logfile", "-", "app:app"]
