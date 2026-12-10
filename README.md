# SoukStock : TP Kubernetes (SUP MTI)

**SoukStock** est une petite application Python (Flask) qui gère le stock d'une coopérative artisanale marocaine (tapis, poteries, babouches). Elle est déployée sur un cluster **minikube** et sert de support pour démontrer **toutes les parties du TP** : Pods, Deployments, Services, ConfigMap, Secret, PVC + MySQL, rolling update, sondes, HPA, Ingress, CronJob et débogage.

Le frontend (une seule page) contient une section par partie du TP, avec la commande `kubectl` à montrer en parallèle.

## Architecture

```
 Navigateur
     │  http://kubesouk.local (Ingress)  ou  NodePort 30080  ou  port-forward
     ▼
 Ingress nginx ──► Service "kubesouk-web" (NodePort) ──► 3 pods Flask (Deployment)
                                                          │   ▲ HPA : 2 à 6 pods
                                                          ▼
                     CronJob (chaque minute) ──► Service "mysql" ──► Pod MySQL ──► PVC 1 Gi
 ConfigMap "kubesouk-config"  +  Secret "kubesouk-secret"  ──► variables d'environnement
```

## Contenu du projet

| Fichier | Rôle | Partie |
|---|---|---|
| `app/app.py` | API Flask + page web, chaque route démontre une notion | toutes |
| `app/cron_report.py` | Script lancé par le CronJob | 11 |
| `app/templates/index.html` | Frontend de démonstration | toutes |
| `Dockerfile` | Image Python (version v1 ou v2 via `--build-arg`) | 1-2 |
| `k8s/01-namespace.yaml` | Namespace `kubesouk` | 3 |
| `k8s/02-premier-pod.yaml` | Pod seul (sans Deployment) | 3 |
| `k8s/03-configmap.yaml` | Configuration non sensible | 6 |
| `k8s/04-secret.yaml` | Mot de passe MySQL | 6 |
| `k8s/05-mysql.yaml` | PVC + Deployment MySQL + Service | 7 |
| `k8s/06-deployment.yaml` | Application : réplicas, sondes, ressources | 4, 8, 9 |
| `k8s/07-service.yaml` | Service NodePort | 5 |
| `k8s/08-ingress.yaml` | Ingress `kubesouk.local` | 10 |
| `k8s/09-hpa.yaml` | Autoscaling sur le CPU | 10 |
| `k8s/10-cronjob.yaml` | Rapport d'inventaire chaque minute | 11 |
| `k8s/debug/*.yaml` | 3 erreurs volontaires à diagnostiquer | 11 |
| `scripts/` | Build des images, déploiement complet, nettoyage | — |
| `PRESENTATION.md` | Script de la soutenance | — |

Toutes les commandes ci-dessous se tapent dans **PowerShell**, à la racine du dossier `soukstock` (elles fonctionnent aussi dans WSL/bash, sauf mention contraire).

---

## Partie 1 : Installation (25 min)

### 1.1 WSL 2 (PowerShell **administrateur**)
```powershell
wsl --install          # installe WSL 2 + Ubuntu, puis REDÉMARRER le PC
wsl --set-default-version 2
wsl --status           # doit afficher "Version par défaut : 2"
```

### 1.2 Docker Desktop
1. Télécharger sur https://www.docker.com/products/docker-desktop et installer.
2. Paramètres > General : cocher **Use the WSL 2 based engine**.
3. Vérifier :
```powershell
docker version
docker run hello-world
```

### 1.3 minikube et kubectl
```powershell
winget install Kubernetes.minikube
winget install Kubernetes.kubectl
# fermer puis rouvrir PowerShell
minikube version
kubectl version --client
```

---

## Partie 2 : Le cluster (20 min)

```powershell
minikube start --driver=docker --cpus=2 --memory=4096   # crée le cluster dans Docker Desktop
minikube status                                         # host, kubelet, apiserver : Running
function kubectl { minikube kubectl -- @args }          # à exexuter si window blocque kuberctl
$env:Path = "C:\Users\lenovo\AppData\Local\Programs\DockerDesktop\resources\bin;" + $env:Path     # pour utiliser  C:\Users\lenovo\AppData\Local\Programs\DockerDesktop\resources\bin\kubectl.exe   et non C:\Users\lenovo\AppData\Local\Microsoft\WinGet\Links\kubectl.exe 
kubectl get nodes                                       # 1 nœud "minikube" Ready
kubectl cluster-info

minikube addons list                                    # modules disponibles
minikube addons enable metrics-server                   # requis pour le HPA (Partie 10)
minikube addons enable ingress                          # requis pour l'Ingress (Partie 10)
minikube dashboard                                      # (optionnel) interface web de K8s
```
**Docker Desktop** : dans l'onglet *Containers*, on voit un conteneur `minikube` : c'est notre nœud Kubernetes.

### Construire les images de l'application
```powershell
# acceder à mon dossier C:\Users\lenovo\Desktop\SUPMTI\Master 2 SUPMTI\IA ET DATA SCIENCE AVANCE\soukstock>
docker build -t kubesouk:v1 --build-arg APP_VERSION=v1 .
docker build -t kubesouk:v2 --build-arg APP_VERSION=v2 .
minikube image load kubesouk:v1        # copie l'image dans le nœud minikube
minikube image load kubesouk:v2
minikube image ls | Select-String kubesouk
```
(ou `powershell -ExecutionPolicy Bypass -File scripts\build-images.ps1`)

Les manifestes utilisent `imagePullPolicy: Never` : Kubernetes prend l'image locale et ne va pas sur Docker Hub.

---

## Partie 3 : Premier Pod et namespace

```powershell
kubectl apply -f k8s/01-namespace.yaml   ou # minikube kubectl -- apply -f k8s/01-namespace.yaml
kubectl get namespaces  # ou minikube kubectl -- get namespaces

kubectl apply -f k8s/02-premier-pod.yaml    # ou minikube kubectl -- apply -f k8s/02-premier-pod.yaml
kubectl get pods -n kubesouk -o wide       # ou minikube kubectl -- get pods -n kubesouk -o wide
kubectl describe pod premier-pod -n kubesouk   # ou minikube kubectl -- describe pod premier-pod -n kubesouk
kubectl logs premier-pod -n kubesouk    # ou minikube kubectl -- logs premier-pod -n kubesouk

kubectl port-forward pod/premier-pod 8080:5000 -n kubesouk   # ou minikube kubectl -- port-forward pod/premier-pod 8080:5000 -n kubesouk
# ouvrir http://localhost:8080  (la partie stock affiche une erreur : pas encore de MySQL)
# Ctrl+C pour arrêter

kubectl delete pod premier-pod -n kubesouk   # ou minikube kubectl -- delete pod premier-pod -n kubesouk
kubectl get pods -n kubesouk     # il n'est PAS recréé : un Pod seul n'a pas de "gardien"   ou  executer 
#minikube kubectl -- get pods -n kubesouk
```

---

## Partie 4 : Deployment, réplicas, auto-réparation # Dans les commandes kubectl toujours ajouter minikube au debut 

Le Deployment lit le ConfigMap, le Secret et a besoin de MySQL (sonde readiness). On applique donc ces prérequis d'abord (ils sont expliqués en Parties 6 et 7) :
```powershell
kubectl apply -f k8s/03-configmap.yaml -f k8s/04-secret.yaml -f k8s/05-mysql.yaml  # ou minikube kubectl -- apply -f k8s/03-configmap.yaml -f k8s/04-secret.yaml -f k8s/05-mysql.yaml
kubectl get pods -n kubesouk -w   # ou minikube kubectl -- get pods -n kubesouk -w   # attendre mysql-xxx  1/1 Running  (Ctrl+C)

kubectl apply -f k8s/06-deployment.yaml   # ou minikube kubectl -- apply -f k8s/06-deployment.yaml
kubectl get deployment,replicaset,pods -n kubesouk   # ou minikube kubectl -- get deployment,replicaset,pods -n kubesouk
```
**Réplicas :**
```powershell
kubectl scale deployment kubesouk-web --replicas=5 -n kubesouk  # ou minikube kubectl -- scale deployment kubesouk-web --replicas=5 -n kubesouk
kubectl get pods -n kubesouk    # ou minikube kubectl -- get pods -n kubesouk
kubectl scale deployment kubesouk-web --replicas=3 -n kubesouk  # ou minikube kubectl -- scale deployment kubesouk-web --replicas=3 -n kubesouk

minikube kubectl -- get pods -n kubesouk  # verifier
```
**Auto-réparation :** dans un 2e terminal `kubectl get pods -n kubesouk -w`, ou # minikube kubectl -- get pods -n kubesouk -w puis :
#Dans ton premier terminal, affiche les Pods :
minikube kubectl -- get pods -n kubesouk
```powershell
kubectl delete pod <un-pod-kubesouk-web> -n kubesouk    # ou minikube kubectl -- delete pod NOM_DU_POD -n kubesouk  # un nouveau pod est créé aussitôt    # dans mon cas c'est minikube kubectl -- delete pod kubesouk-web-5f45d4dfc-6gg9n -n kubesouk


# Pour observer les redémarrages :
minikube kubectl -- get pods -n kubesouk -w

```
Dans le frontend, le bouton **Arrêter ce conteneur** (section Parties 3-4) tue le processus : la colonne `RESTARTS` passe à 1.

---

## Partie 5 : Service et répartition

```powershell
kubectl apply -f k8s/07-service.yaml  # ou minikube kubectl -- apply -f k8s/07-service.yaml
kubectl get svc -n kubesouk   # minikube kubectl -- get svc -n kubesouk
kubectl get endpoints kubesouk-web -n kubesouk     # les 3 IP des pods   ou minikube kubectl -- get endpoints kubesouk-web -n kubesouk

minikube service kubesouk-web -n kubesouk --url   # ou minikube service kubesouk-web -n kubesouk --url # Windows : laisser ce terminal ouvert
# ouvrir l'URL affichée (http://127.0.0.1:xxxxx)
```
Frontend, section **Partie 5** : bouton **Envoyer 30 requêtes** : plusieurs pods répondent.

**Port-forward** (alternative, mais un seul pod répond) :
```powershell
kubectl port-forward svc/kubesouk-web 8080:80 -n kubesouk
```

---

## Partie 6 : ConfigMap et Secret

```powershell
kubectl get configmap kubesouk-config -n kubesouk -o yaml  # ou minikube kubectl -- get configmap kubesouk-config -n kubesouk -o yaml
kubectl get secret kubesouk-secret -n kubesouk -o yaml      # ou minikube kubectl -- get secret kubesouk-secret -n kubesouk -o yaml    # valeur en base64
# Étape 3 — Vérifier les variables d'environnement
minikube kubectl -- exec deploy/kubesouk-web -n kubesouk -- env | Select-String "APP_|DB_"

Étape 1 — Modifier le ConfigMap
Exécute :
minikube kubectl -- edit configmap kubesouk-config -n kubesouk


Dans le fichier qui s'ouvre, remplace uniquement ces deux valeurs :
APP_TITLE: SoukStock Fès
THEME_COLOR: '#B5462E'


Ne modifie pas les autres paramètres.

Enregistre et ferme le fichier.
Étape 2 — Redémarrer le Deployment
Exécute ensuite :
minikube kubectl -- rollout restart deployment/kubesouk-web -n kubesouk


Puis vérifie :
minikube kubectl -- rollout status deployment/kubesouk-web -n kubesouk


Le redémarrage permet aux nouveaux conteneurs de récupérer les nouvelles variables d'environnement.


# décoder (bash/WSL) :
kubectl get secret kubesouk-secret -n kubesouk -o jsonpath='{.data.DB_PASSWORD}' | base64 -d
# décoder (PowerShell) :
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String((kubectl get secret kubesouk-secret -n kubesouk -o jsonpath='{.data.DB_PASSWORD}')))

kubectl exec deploy/kubesouk-web -n kubesouk -- env | Select-String "APP_|DB_"
```



---

## Partie 7 : Stockage persistant (PVC + MySQL)

```powershell
# Vérifier le PVC et le PV : mysql-pvc doit être Bound
minikube kubectl -- get pvc,pv -n kubesouk

# Vérifier la StorageClass utilisée
minikube kubectl -- get storageclass
```

**Preuve de persistance :**

1. Frontend, section **Partie 7** : ajouter un produit (ex. « Lanterne en cuivre », « Souk Marrakech », 10, 450).

2. Supprimer le Pod MySQL :

```powershell
# Supprimer le Pod MySQL : le Deployment le recréera automatiquement
minikube kubectl -- delete pod -l app=mysql -n kubesouk

# Surveiller les Pods et attendre que le nouveau MySQL soit 1/1 Running
minikube kubectl -- get pods -n kubesouk -w

# Arrêter la surveillance avec Ctrl + C
```

3. Recharger l'application : le produit est toujours présent.

   *(Pendant la coupure, la sonde readiness retire temporairement les Pods web non prêts des endpoints du Service.)*

**Vérifier directement dans MySQL :**

```powershell
# Afficher les produits enregistrés dans la base de données
minikube kubectl -- exec -it deploy/mysql -n kubesouk -- mysql -uroot -p<MOT_DE_PASSE_MYSQL> soukstock -e "SELECT * FROM produits;"
```

**Résultat obtenu :** le produit reste présent après la suppression et la recréation du Pod MySQL.

**Conclusion :** le PVC/PV assure la persistance des données indépendamment du cycle de vie du Pod MySQL.

---

## Partie 8 : Rolling Update et Rollback

### 1. Mise à jour progressive vers v2

```powershell
# Surveiller les changements de version depuis le frontend (Partie 8)

# Mettre à jour l'image du Deployment vers v2
minikube kubectl -- set image deployment/kubesouk-web web=kubesouk:v2 -n kubesouk

# Annoter le déploiement pour identifier la modification
minikube kubectl -- annotate deployment/kubesouk-web kubernetes.io/change-cause="passage en v2" -n kubesouk

# Attendre la fin du déploiement
minikube kubectl -- rollout status deployment/kubesouk-web -n kubesouk

# Vérifier les ReplicaSets
minikube kubectl -- get rs -n kubesouk
```

**Résultat obtenu :** le nouveau ReplicaSet `kubesouk-web-85f4d5df54` possède 3 réplicas opérationnels. L'ancienne version est ramenée à 0 réplica.

### 2. Consulter l'historique des déploiements

```powershell
# Afficher l'historique des révisions
minikube kubectl -- rollout history deployment/kubesouk-web -n kubesouk
```

### 3. Effectuer un rollback

```powershell
# Revenir à la version précédente
minikube kubectl -- rollout undo deployment/kubesouk-web -n kubesouk

# Attendre la fin du rollback
minikube kubectl -- rollout status deployment/kubesouk-web -n kubesouk

# Vérifier les ReplicaSets
minikube kubectl -- get rs -n kubesouk

# Vérifier l'image active
minikube kubectl -- get deployment kubesouk-web -n kubesouk -o=jsonpath='{.spec.template.spec.containers[0].image}'
```

**Résultat obtenu :** le Deployment utilise de nouveau `kubesouk:v1`, avec 3 réplicas opérationnels.

**Conclusion :** le Rolling Update permet de déployer progressivement une nouvelle version sans interruption planifiée du service. Le Rollback permet de restaurer rapidement une version précédente en cas de problème.

---

## Partie 9 : Sondes (liveness / readiness)

## Partie 9 : Sondes (Liveness / Readiness)

### 1. Vérifier la configuration des sondes

```powershell
# Afficher les configurations Liveness et Readiness
minikube kubectl -- describe deployment kubesouk-web -n kubesouk | Select-String "Liveness|Readiness"
```

**Configuration observée :**
- Liveness : endpoint `/healthz`, port 5000, délai initial de 10 secondes, vérification toutes les 5 secondes, 3 échecs avant redémarrage.
- Readiness : endpoint `/ready`, port 5000, délai initial de 5 secondes, vérification toutes les 5 secondes, 2 échecs avant retrait des endpoints.

### 2. Tester la Liveness Probe

1. Dans le frontend, section Partie 9, cliquer sur **Faire échouer la liveness**.

```powershell
# Surveiller les Pods et les redémarrages
minikube kubectl -- get pods -n kubesouk -w

# Examiner les événements d'un Pod ayant redémarré
minikube kubectl -- describe pod NOM_DU_POD -n kubesouk
```

**Résultat obtenu :** les événements affichent `Liveness probe failed` et `Container web failed liveness probe, will be restarted`. Les conteneurs concernés ont été redémarrés.

### 3. Tester la Readiness Probe

```powershell
# Arrêter temporairement MySQL
minikube kubectl -- scale deployment mysql --replicas=0 -n kubesouk

# Vérifier l'état des Pods
minikube kubectl -- get pods -n kubesouk

# Vérifier les endpoints du Service web
minikube kubectl -- get endpoints kubesouk-web -n kubesouk
```

**Résultat obtenu :** les trois Pods web restent en état `Running`, mais passent à `0/1 Ready`. Aucun redémarrage supplémentaire n'est provoqué par l'échec de Readiness. Le Service ne possède plus d'endpoints disponibles.

### 4. Rétablir MySQL

```powershell
# Redémarrer MySQL
minikube kubectl -- scale deployment mysql --replicas=1 -n kubesouk

# Surveiller le rétablissement des Pods
minikube kubectl -- get pods -n kubesouk -w

# Vérifier les endpoints après rétablissement
minikube kubectl -- get endpoints kubesouk-web -n kubesouk
```

**Résultat obtenu :** MySQL revient à `1/1 Running`, les trois Pods web retrouvent leur état `1/1 Running` et le Service récupère ses trois endpoints.

**Conclusion :** les sondes Liveness et Readiness assurent respectivement la surveillance de la santé des conteneurs et la disponibilité des Pods pour recevoir du trafic.


---

## Partie 10 : Ingress et HPA

## Partie 10 – Ingress et autoscaling (HPA)

### 10.1. Vérification du contrôleur Ingress NGINX

Avant de configurer l'Ingress, vérifier que le contrôleur NGINX est opérationnel :

```powershell
# Vérifier les Pods du contrôleur Ingress
minikube kubectl -- get pods -n ingress-nginx
```

Le Pod du contrôleur doit être en état `1/1 Running`.

### 10.2. Déploiement de la ressource Ingress

Appliquer le manifeste Ingress :

```powershell
# Créer la ressource Ingress
minikube kubectl -- apply -f k8s/08-ingress.yaml

# Vérifier la ressource créée
minikube kubectl -- get ingress -n kubesouk
```

La ressource `kubesouk-ingress` doit apparaître avec la classe `nginx` et l'hôte `kubesouk.local`.

### 10.3. Configuration de l'accès local sous Windows

Pour accéder à l'application à travers l'Ingress avec le pilote Docker de Minikube :

1. Ouvrir le Bloc-notes en tant qu'administrateur.
2. Ouvrir le fichier :

   `C:\Windows\System32\drivers\etc\hosts`

3. Ajouter la ligne suivante :

```text
127.0.0.1 kubesouk.local
```

4. Enregistrer le fichier.

Dans un terminal PowerShell ouvert en tant qu'administrateur, lancer le tunnel :

```powershell
# Démarrer le tunnel Minikube pour rendre l'Ingress accessible
minikube tunnel
```

**Important :** conserver ce terminal ouvert pendant toute la durée du test de l'Ingress.

Ouvrir ensuite l'adresse suivante dans le navigateur :

`http://kubesouk.local`

Dans l'interface SoukStock, vérifier la section **Partie 10 – Ingress et autoscaling (HPA)**. L'accès doit être identifié comme `kubesouk.local`, avec le chemin `via l'Ingress (nginx)`.

### 10.4. Configuration de l'autoscaling horizontal (HPA)

Appliquer le manifeste HPA :

```powershell
# Créer l'autoscaler horizontal
minikube kubectl -- apply -f k8s/09-hpa.yaml

# Vérifier l'état du HPA
minikube kubectl -- get hpa -n kubesouk
```

Le HPA `kubesouk-hpa` est associé au Deployment `kubesouk-web`.

Configuration observée :

- Nombre minimal de Pods : 2
- Nombre maximal de Pods : 6
- Seuil cible d'utilisation CPU : 50 %

### 10.5. Test de la montée en charge (Scale-up)

Dans l'interface web SoukStock, cliquer sur le bouton **Charger le CPU 120 s**.

Pendant la charge, ouvrir un terminal PowerShell et exécuter :

```powershell
# Observer l'évolution du HPA
minikube kubectl -- get hpa -n kubesouk -w
```

Dans un autre terminal :

```powershell
# Observer la création et l'état des Pods
minikube kubectl -- get pods -n kubesouk -w

# Observer la consommation des ressources CPU
minikube kubectl -- top pods -n kubesouk
```

Résultat observé pendant le test :

- L'utilisation CPU a atteint 161 % pour une cible de 50 %.
- Le HPA a automatiquement augmenté le nombre de réplicas jusqu'à 6.
- Les nouveaux Pods ont été créés et sont devenus opérationnels.

### 10.6. Test de la réduction automatique (Scale-down)

Après la fin de la charge CPU, observer à nouveau le HPA :

```powershell
# Suivre la réduction automatique du nombre de réplicas
minikube kubectl -- get hpa -n kubesouk -w

# Suivre la terminaison des Pods devenus inutiles
minikube kubectl -- get pods -n kubesouk -w
```

La réduction n'est pas immédiate : Kubernetes applique une période de stabilisation afin d'éviter des variations trop fréquentes du nombre de Pods.

Pour examiner le fonctionnement du HPA :

```powershell
# Afficher les métriques, conditions et événements du HPA
minikube kubectl -- describe hpa kubesouk-hpa -n kubesouk
```

Résultat final vérifié :

```text
NAME           REFERENCE                 TARGETS   MINPODS   MAXPODS   REPLICAS
kubesouk-hpa   Deployment/kubesouk-web   2%/50%    2         6         2
```

Vérification des Pods :

```text
NAME                            READY   STATUS
kubesouk-web-7b888b8c95-5kvwn   1/1     Running
kubesouk-web-7b888b8c95-bhvmn   1/1     Running
mysql-7f9c6dd97d-dt76w          1/1     Running
```

Le HPA a donc automatiquement réduit le nombre de Pods Web de 6 à 2 après la diminution de la charge CPU.

### 10.7. Bilan de la partie 10

Les tests réalisés ont permis de valider les deux mécanismes de l'autoscaling horizontal :

- **Scale-up :** augmentation automatique de 3 à 6 Pods lorsque la consommation CPU dépasse le seuil configuré.
- **Scale-down :** réduction automatique de 6 à 2 Pods après la diminution de la charge et la période de stabilisation.

L'accès à l'application via `http://kubesouk.local` a également été vérifié avec Ingress NGINX.

**Conclusion :** l'Ingress et le Horizontal Pod Autoscaler (HPA) sont opérationnels. La partie 10 du TP SoukStock est validée.
---
# Partie 10 : Ingress et autoscaling (HPA)

## 10.1. Déploiement de l'Ingress

```powershell
# Vérifier le contrôleur Ingress NGINX
minikube kubectl -- get pods -n ingress-nginx

# Appliquer le manifeste Ingress
minikube kubectl -- apply -f k8s/08-ingress.yaml

# Vérifier la ressource Ingress
minikube kubectl -- get ingress -n kubesouk
```

Sous Windows, avec le pilote Docker :

- Ajouter `127.0.0.1 kubesouk.local` au fichier `C:\Windows\System32\drivers\etc\hosts` en tant qu'administrateur.
- Lancer `minikube tunnel` dans un terminal administrateur et le laisser ouvert.
- Accéder à `http://kubesouk.local`.

L'accès à l'application via `kubesouk.local`, avec la détection du chemin Ingress NGINX, a été vérifié.

## 10.2. Déploiement du Horizontal Pod Autoscaler (HPA)

```powershell
# Appliquer le manifeste HPA
minikube kubectl -- apply -f k8s/09-hpa.yaml

# Vérifier la configuration du HPA
minikube kubectl -- get hpa -n kubesouk

# Observer automatiquement les changements de réplicas
minikube kubectl -- get hpa -n kubesouk -w
```

## 10.3. Test de montée en charge

Depuis le frontend, cliquer sur **Charger le CPU 120 s**.

Dans un autre terminal :

```powershell
# Observer les ressources CPU des Pods
minikube kubectl -- top pods -n kubesouk

# Observer l'évolution du nombre de Pods
minikube kubectl -- get pods -n kubesouk -w
```

Résultat observé :

- La consommation CPU a atteint 161 % pour une cible de 50 %.
- Le HPA a automatiquement augmenté le nombre de réplicas de 3 à 6.
- Les nouveaux Pods ont été créés et sont devenus opérationnels.

## 10.4. Test de réduction automatique

Après la diminution de la charge CPU, observer le HPA :

```powershell
# Vérifier le nombre de réplicas et la consommation CPU
minikube kubectl -- get hpa -n kubesouk

# Vérifier les Pods actifs
minikube kubectl -- get pods -n kubesouk
```

Résultat obtenu :

- La consommation CPU est redescendue à 2 %.
- Le HPA a automatiquement réduit le nombre de réplicas de 6 à 2.
- Les deux Pods Web restants sont opérationnels.

**Conclusion :** l'Ingress permet d'accéder à l'application via un nom de domaine local. Le HPA assure automatiquement l'adaptation du nombre de réplicas en fonction de la charge CPU.

---

# Partie 11 : CronJob et débogage

## 11.1. Déploiement du CronJob

```powershell
# Créer le CronJob
minikube kubectl -- apply -f k8s/10-cronjob.yaml

# Vérifier le CronJob
minikube kubectl -- get cronjob -n kubesouk

# Observer les Jobs créés automatiquement
minikube kubectl -- get jobs -n kubesouk -w
```

Pour consulter les journaux d'un Job :

```powershell
# Remplacer <nom-du-job> par le nom réel du Job
minikube kubectl -- logs job/<nom-du-job> -n kubesouk
```

Pour déclencher immédiatement un rapport :

```powershell
# Créer un Job manuel à partir du CronJob existant
minikube kubectl -- create job rapport-manuel --from=cronjob/kubesouk-rapport -n kubesouk
```

Résultats observés :

- Le CronJob `kubesouk-rapport` a créé automatiquement plusieurs Jobs.
- Les exécutions automatiques se sont terminées avec le statut `Completed`.
- Le Job manuel `rapport-manuel` s'est également terminé avec succès.
- Le frontend affiche les rapports générés et les actualise toutes les 15 secondes.

## 11.2. Débogage : trois erreurs volontaires

```powershell
# Déployer les ressources de test du débogage
minikube kubectl -- apply -f k8s/debug/

# Vérifier l'état des Pods
minikube kubectl -- get pods -n kubesouk
```

Trois scénarios d'erreur ont été testés :

| Pod | Statut obtenu | Diagnostic | Cause |
|---|---|---|---|
| `casse-image` | `ImagePullBackOff` | `minikube kubectl -- describe pod casse-image -n kubesouk` | Image inexistante |
| `casse-crash` | `CrashLoopBackOff` | `minikube kubectl -- logs casse-crash -n kubesouk --previous` | Échec du démarrage du conteneur dû au fichier Python absent |
| `casse-pending` | `Pending` | `minikube kubectl -- describe pod casse-pending -n kubesouk` | Ressources CPU et mémoire insuffisantes |

Les trois erreurs ont été reproduites et identifiées à partir des événements Kubernetes.

## 11.3. Boîte à outils de débogage

Principales commandes de diagnostic :

```powershell
# Consulter les événements du namespace, triés par date
minikube kubectl -- get events -n kubesouk --sort-by=.lastTimestamp

# Consulter les 20 dernières lignes des logs des Pods Web
minikube kubectl -- logs -l app=kubesouk-web -n kubesouk --tail=20

# Ouvrir un shell dans un conteneur du Deployment Web
minikube kubectl -- exec -it deploy/kubesouk-web -n kubesouk -- sh

# Afficher la configuration complète d'un Pod
minikube kubectl -- get pod <nom-du-pod> -n kubesouk -o yaml

# Supprimer les ressources de débogage (facultatif)
minikube kubectl -- delete -f k8s/debug/
```

## 11.4. Nettoyage de l'environnement Kubernetes (facultatif)

**Attention :** les commandes suivantes sont destructives. La suppression du namespace `kubesouk` supprime toutes ses ressources, notamment les Deployments, Services, ConfigMaps, Secrets, CronJobs et PVC.

À exécuter uniquement lorsque le TP est terminé et après sauvegarde des données nécessaires.

```powershell
# Supprimer toutes les ressources du namespace kubesouk
minikube kubectl -- delete namespace kubesouk

# Arrêter le cluster Minikube
minikube stop

# Supprimer définitivement le cluster (facultatif)
minikube delete
```

**Important :** ces commandes n'ont pas été exécutées. Elles sont uniquement conservées comme instructions de nettoyage.

## 11.5. Problèmes fréquents

| Symptôme | Solution |
|---|---|
| `ErrImageNeverPull` | Charger l'image dans Minikube : `minikube image load kubesouk:v1` |
| Pods Web `0/1 Running` | Vérifier que MySQL est opérationnel et attendre son démarrage. |
| `CreateContainerConfigError` | Vérifier la présence de la ConfigMap et du Secret. |
| HPA affiche `<unknown>/50%` | Vérifier le fonctionnement de `metrics-server`, puis attendre 1 à 2 minutes. |
| `kubesouk.local` ne répond pas | Vérifier que `minikube tunnel` fonctionne dans un terminal administrateur et que le fichier Windows `hosts` contient la bonne entrée. |
| Polices différentes dans le frontend | En l'absence de connexion Internet, des polices système peuvent être utilisées. Cela n'affecte pas le fonctionnement de l'application. |

## 11.6. Lancer l'application hors Kubernetes (facultatif)

Il est possible de lancer l'application directement depuis Python :

```powershell
# Accéder au dossier de l'application
cd app

# Installer les dépendances Python
pip install -r requirements.txt

# Démarrer l'application
python app.py
```

Application accessible à l'adresse :

`http://localhost:5000`

**Remarque :** sans MySQL, la partie gestion du stock peut afficher une erreur, car la base de données n'est pas disponible.