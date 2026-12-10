1. Démarrer Docker Desktop
Ouvre Docker Desktop et attends que Docker Engine soit opérationnel.
2. Ouvrir PowerShell (normal)
Tu peux ouvrir PowerShell depuis n'importe quel dossier, puis exécuter :
# Démarrer le cluster Minikube existant
minikube start --driver=docker

# Vérifier que le cluster fonctionne
minikube status

# Vérifier les Pods SoukStock
minikube kubectl -- get pods -n kubesouk


3. Ouvrir un deuxième PowerShell en administrateur
Exécute :
# Démarrer le tunnel Ingress
minikube tunnel


Laisser ce terminal ouvert
4. Accéder au frontend
Ouvre ton navigateur :

http://kubesouk.local/

Tu peux maintenant réaliser tes tests : frontend, MySQL, PVC, HPA, Ingress, CronJob, logs et débogage.

À retenir :
- Docker Desktop : démarré.
- PowerShell 1 : Minikube démarré.
- PowerShell 2 administrateur : minikube tunnel actif.
- Navigateur : http://kubesouk.local/.