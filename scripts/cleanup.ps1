# =============================================================================
#  cleanup.ps1 — supprime tout le projet du cluster (le namespace emporte tout,
#  y compris le PVC : les données MySQL seront perdues).
# =============================================================================
kubectl delete namespace kubesouk
