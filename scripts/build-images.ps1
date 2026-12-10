# =============================================================================
#  build-images.ps1 — construit les images v1 et v2 avec Docker Desktop
#  puis les charge dans minikube. À lancer depuis la racine du projet :
#     powershell -ExecutionPolicy Bypass -File scripts\build-images.ps1
# =============================================================================
docker build -t kubesouk:v1 --build-arg APP_VERSION=v1 .   # image v1
docker build -t kubesouk:v2 --build-arg APP_VERSION=v2 .   # image v2 (rolling update)
minikube image load kubesouk:v1                            # copie dans le nœud minikube
minikube image load kubesouk:v2
minikube image ls | Select-String kubesouk                 # vérification
