# =============================================================================
#  cron_report.py — script exécuté par le CronJob Kubernetes (Partie 11)
# -----------------------------------------------------------------------------
#  Toutes les minutes, Kubernetes crée un Job -> un Pod qui lance ce script
#  avec la MÊME image que l'application (kubesouk:v1). Le script calcule un
#  inventaire et l'enregistre dans la table "rapports". Le frontend affiche
#  ces rapports : on voit donc le CronJob travailler en direct.
# =============================================================================
import os
import socket
import sys

import pymysql


def main():
    conn = pymysql.connect(
        host=os.getenv("DB_HOST", "mysql"), port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "soukstock"), autocommit=True,
        connect_timeout=5,
    )
    with conn, conn.cursor() as cur:
        # Agrégats du stock
        cur.execute("SELECT COUNT(*), COALESCE(SUM(quantite),0), "
                    "COALESCE(SUM(quantite*prix),0) FROM produits")
        nb, pieces, valeur = cur.fetchone()
        # Enregistrement du rapport, avec le nom du Pod du Job
        cur.execute("INSERT INTO rapports (nb_produits, total_pieces, valeur_stock, job_pod) "
                    "VALUES (%s,%s,%s,%s)", (nb, pieces, valeur, socket.gethostname()))
    # Ce print est visible avec : kubectl logs job/<nom-du-job> -n kubesouk
    print(f"[CronJob] {nb} produits, {pieces} pièces, valeur {valeur} MAD")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Code de sortie != 0 => le Job est marqué en échec (visible dans kubectl)
        print(f"[CronJob] ERREUR : {e}", file=sys.stderr)
        sys.exit(1)
