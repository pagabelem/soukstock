# =============================================================================
#  SoukStock — application de démonstration du TP Kubernetes (SUP MTI)
# -----------------------------------------------------------------------------
#  Idée du projet : gérer le stock d'une coopérative artisanale (tapis,
#  poteries, babouches...). L'application est volontairement simple côté
#  métier, mais chaque route sert à DÉMONTRER une notion Kubernetes du TP :
#
#   /api/info        -> Parties 3-4 : quel Pod répond ? (nom, IP, nœud, uptime)
#   /api/config      -> Partie 6    : valeurs lues depuis ConfigMap et Secret
#   /api/produits    -> Partie 7    : données stockées dans MySQL sur un PVC
#   APP_VERSION      -> Partie 8    : rolling update v1 -> v2 et rollback
#   /healthz /ready  -> Partie 9    : sondes liveness et readiness
#   /api/stress      -> Partie 10   : charge CPU pour déclencher le HPA
#   /api/acces       -> Partie 10   : détecter un accès via l'Ingress
#   /api/rapports    -> Partie 11   : lignes écrites par le CronJob
#   /api/crash       -> Partie 4    : tuer le conteneur -> auto-réparation
# =============================================================================
import os
import signal
import socket
import threading
import time
from datetime import datetime

import pymysql
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# -----------------------------------------------------------------------------
# 1) CONFIGURATION — tout vient des variables d'environnement.
#    Dans Kubernetes elles sont injectées par :
#      - le ConfigMap  (APP_TITLE, THEME_COLOR, WELCOME_MESSAGE, DB_HOST...)
#      - le Secret     (DB_PASSWORD)
#      - la Downward API (POD_NAME, POD_IP, NODE_NAME, POD_NAMESPACE)
#      - l'image Docker (APP_VERSION, fixée au build avec --build-arg)
#    Les valeurs par défaut permettent aussi de lancer l'app hors cluster.
# -----------------------------------------------------------------------------
APP_VERSION = os.getenv("APP_VERSION", "v1")
APP_TITLE = os.getenv("APP_TITLE", "SoukStock")
THEME_COLOR = os.getenv("THEME_COLOR", "#2B4C9B")
WELCOME_MESSAGE = os.getenv("WELCOME_MESSAGE", "Bienvenue à la coopérative")

DB_HOST = os.getenv("DB_HOST", "mysql")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "soukstock")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

POD_NAME = os.getenv("POD_NAME", socket.gethostname())
POD_IP = os.getenv("POD_IP", "inconnue")
NODE_NAME = os.getenv("NODE_NAME", "inconnu")
POD_NAMESPACE = os.getenv("POD_NAMESPACE", "inconnu")

STARTED_AT = time.time()          # pour calculer l'uptime du conteneur
REQUEST_COUNT = 0                 # nombre de requêtes servies par CE pod

# État des démos (partagé par les threads de l'unique worker gunicorn)
state = {
    "liveness_ok": True,          # passe à False quand on "casse" la sonde
    "stress_until": 0.0,          # timestamp de fin de la charge CPU
}


# -----------------------------------------------------------------------------
# 2) ACCÈS BASE DE DONNÉES (Partie 7 : MySQL + PVC)
# -----------------------------------------------------------------------------
def get_conn():
    """Ouvre une connexion MySQL. Le nom d'hôte 'mysql' est résolu par le DNS
    interne de Kubernetes grâce au Service 'mysql' (k8s/05-mysql.yaml)."""
    return pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, connect_timeout=3, autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )


_schema_ready = False


def ensure_schema():
    """Crée les tables au premier accès (idempotent) et insère quelques
    produits de départ si la table est vide."""
    global _schema_ready
    if _schema_ready:
        return
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS produits (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(120) NOT NULL,
                artisan VARCHAR(120) NOT NULL,
                quantite INT NOT NULL DEFAULT 0,
                prix DECIMAL(10,2) NOT NULL DEFAULT 0,
                cree_par_pod VARCHAR(120),
                cree_le DATETIME DEFAULT CURRENT_TIMESTAMP
            )""")
        # Table remplie par le CronJob (Partie 11)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rapports (
                id INT AUTO_INCREMENT PRIMARY KEY,
                genere_le DATETIME DEFAULT CURRENT_TIMESTAMP,
                nb_produits INT,
                total_pieces INT,
                valeur_stock DECIMAL(12,2),
                job_pod VARCHAR(120)
            )""")
        cur.execute("SELECT COUNT(*) AS n FROM produits")
        if cur.fetchone()["n"] == 0:
            cur.executemany(
                "INSERT INTO produits (nom, artisan, quantite, prix, cree_par_pod) "
                "VALUES (%s,%s,%s,%s,%s)",
                [("Tapis berbère Beni Ouarain", "Coop. Azilal", 4, 3200, "seed"),
                 ("Tajine en terre cuite de Safi", "Atelier Safi", 25, 180, "seed"),
                 ("Babouches en cuir de Fès", "Tannerie Chouara", 40, 250, "seed")])
    _schema_ready = True


# -----------------------------------------------------------------------------
# 3) MIDDLEWARES
# -----------------------------------------------------------------------------
@app.before_request
def count_requests():
    global REQUEST_COUNT
    REQUEST_COUNT += 1


@app.after_request
def no_keepalive(resp):
    """Partie 5 : on ferme la connexion après chaque réponse. Sinon le
    navigateur réutilise la même connexion TCP et le Service enverrait
    toutes les requêtes vers le même Pod : on ne verrait pas la répartition."""
    resp.headers["Connection"] = "close"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Served-By"] = POD_NAME
    return resp


# -----------------------------------------------------------------------------
# 4) PAGE FRONTEND
# -----------------------------------------------------------------------------
@app.route("/")
def index():
    # Le template reçoit titre/couleur/version : un changement de ConfigMap
    # ou d'image se voit donc directement à l'écran.
    return render_template("index.html", title=APP_TITLE, color=THEME_COLOR,
                           version=APP_VERSION, welcome=WELCOME_MESSAGE)


# -----------------------------------------------------------------------------
# 5) PARTIES 3-4 — Identité du Pod (Downward API) + auto-réparation
# -----------------------------------------------------------------------------
@app.route("/api/info")
def info():
    return jsonify(
        pod=POD_NAME, ip=POD_IP, node=NODE_NAME, namespace=POD_NAMESPACE,
        version=APP_VERSION, uptime_s=int(time.time() - STARTED_AT),
        requetes=REQUEST_COUNT, heure=datetime.now().strftime("%H:%M:%S"),
    )


@app.route("/api/crash", methods=["POST"])
def crash():
    """Arrête brutalement le conteneur : on envoie SIGTERM au processus
    maître gunicorn (PID 1). Le conteneur s'arrête, et Kubernetes le
    redémarre tout seul (restartPolicy: Always) => colonne RESTARTS +1."""
    def _kill():
        time.sleep(0.5)                          # laisser partir la réponse
        os.kill(os.getppid(), signal.SIGTERM)
    threading.Thread(target=_kill, daemon=True).start()
    return jsonify(message=f"Le conteneur du pod {POD_NAME} va s'arrêter.")


# -----------------------------------------------------------------------------
# 6) PARTIE 6 — ConfigMap et Secret
# -----------------------------------------------------------------------------
@app.route("/api/config")
def config():
    # Le mot de passe n'est JAMAIS renvoyé en clair : on montre seulement
    # qu'il a bien été injecté depuis le Secret.
    masque = (DB_PASSWORD[:2] + "•" * max(len(DB_PASSWORD) - 2, 0)) if DB_PASSWORD else "(vide)"
    return jsonify(
        configmap={"APP_TITLE": APP_TITLE, "THEME_COLOR": THEME_COLOR,
                   "WELCOME_MESSAGE": WELCOME_MESSAGE, "DB_HOST": DB_HOST,
                   "DB_NAME": DB_NAME},
        secret={"DB_PASSWORD": masque, "longueur": len(DB_PASSWORD)},
    )


# -----------------------------------------------------------------------------
# 7) PARTIE 7 — CRUD des produits (persistés dans MySQL sur un PVC)
# -----------------------------------------------------------------------------
@app.route("/api/produits", methods=["GET"])
def list_produits():
    try:
        ensure_schema()
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM produits ORDER BY id DESC")
            rows = cur.fetchall()
        for r in rows:                       # conversions JSON-friendly
            r["prix"] = float(r["prix"])
            r["cree_le"] = r["cree_le"].strftime("%d/%m %H:%M") if r["cree_le"] else ""
        return jsonify(produits=rows)
    except Exception as e:                   # MySQL absent ou pas prêt
        return jsonify(erreur=f"Base injoignable : {e}"), 503


@app.route("/api/produits", methods=["POST"])
def add_produit():
    d = request.get_json(force=True)
    try:
        ensure_schema()
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO produits (nom, artisan, quantite, prix, cree_par_pod) "
                "VALUES (%s,%s,%s,%s,%s)",
                (d["nom"], d["artisan"], int(d["quantite"]), float(d["prix"]), POD_NAME))
        return jsonify(ok=True, pod=POD_NAME), 201
    except Exception as e:
        return jsonify(erreur=str(e)), 400


@app.route("/api/produits/<int:pid>", methods=["DELETE"])
def del_produit(pid):
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM produits WHERE id=%s", (pid,))
        return jsonify(ok=True)
    except Exception as e:
        return jsonify(erreur=str(e)), 503


# -----------------------------------------------------------------------------
# 8) PARTIE 9 — Sondes (probes)
# -----------------------------------------------------------------------------
@app.route("/healthz")
def healthz():
    """LIVENESS : 'le processus est-il vivant ?'. Si cette route renvoie
    une erreur plusieurs fois de suite, kubelet REDÉMARRE le conteneur."""
    if state["liveness_ok"]:
        return jsonify(status="vivant"), 200
    return jsonify(status="bloqué"), 500


@app.route("/ready")
def ready():
    """READINESS : 'le pod peut-il recevoir du trafic ?'. On vérifie MySQL.
    Si KO, le pod est retiré des Endpoints du Service (mais pas redémarré)."""
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="prêt"), 200
    except Exception as e:
        return jsonify(status="pas prêt", raison=str(e)), 503


@app.route("/api/break-liveness", methods=["POST"])
def break_liveness():
    """Simule une application figée : /healthz renverra 500."""
    state["liveness_ok"] = False
    return jsonify(message="La sonde liveness va échouer : redémarrage dans ~15 s.")


# -----------------------------------------------------------------------------
# 9) PARTIE 10 — Charge CPU pour le HorizontalPodAutoscaler
# -----------------------------------------------------------------------------
def _burn_cpu(until):
    """Boucle de calcul inutile qui consomme du CPU jusqu'à 'until'."""
    x = 0
    while time.time() < until:
        x = (x * 31 + 7) % 1000003


@app.route("/api/stress", methods=["POST"])
def stress():
    secondes = min(int(request.get_json(force=True).get("secondes", 60)), 300)
    until = time.time() + secondes
    state["stress_until"] = until
    for _ in range(2):                 # 2 threads -> la limite CPU est atteinte
        threading.Thread(target=_burn_cpu, args=(until,), daemon=True).start()
    return jsonify(message=f"{POD_NAME} consomme du CPU pendant {secondes} s")


@app.route("/api/stress", methods=["GET"])
def stress_status():
    reste = max(0, int(state["stress_until"] - time.time()))
    return jsonify(pod=POD_NAME, en_cours=reste > 0, reste_s=reste)


# -----------------------------------------------------------------------------
# 10) PARTIE 10 — Comment suis-je arrivé ici ? (Ingress / NodePort / port-forward)
# -----------------------------------------------------------------------------
@app.route("/api/acces")
def acces():
    # Le contrôleur ingress-nginx ajoute les en-têtes X-Forwarded-* et
    # X-Request-ID : leur présence prouve qu'on est passé par l'Ingress.
    via_ingress = "X-Request-Id" in request.headers or "X-Forwarded-Host" in request.headers
    return jsonify(host=request.host, via_ingress=via_ingress,
                   x_forwarded_for=request.headers.get("X-Forwarded-For"))


# -----------------------------------------------------------------------------
# 11) PARTIE 11 — Rapports générés par le CronJob
# -----------------------------------------------------------------------------
@app.route("/api/rapports")
def rapports():
    try:
        ensure_schema()
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM rapports ORDER BY id DESC LIMIT 10")
            rows = cur.fetchall()
        for r in rows:
            r["valeur_stock"] = float(r["valeur_stock"] or 0)
            r["genere_le"] = r["genere_le"].strftime("%d/%m %H:%M:%S")
        return jsonify(rapports=rows)
    except Exception as e:
        return jsonify(erreur=str(e)), 503


if __name__ == "__main__":
    # Lancement local (hors Docker) : python app.py
    app.run(host="0.0.0.0", port=5000, debug=True)
