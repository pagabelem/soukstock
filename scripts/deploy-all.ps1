# =============================================================================
#  deploy-all.ps1 — déploie TOUT d'un coup (utile pour une répétition rapide).
#  Pendant la soutenance, préférez les commandes partie par partie du README.
# =============================================================================
kubectl apply -f k8s/01-namespace.yaml
kubectl apply -f k8s/03-configmap.yaml -f k8s/04-secret.yaml
kubectl apply -f k8s/05-mysql.yaml
kubectl wait --for=condition=ready pod -l app=mysql -n kubesouk --timeout=180s
kubectl apply -f k8s/06-deployment.yaml -f k8s/07-service.yaml
kubectl apply -f k8s/08-ingress.yaml -f k8s/09-hpa.yaml -f k8s/10-cronjob.yaml
kubectl get all -n kubesouk
