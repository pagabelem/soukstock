# Guide de présentation : SoukStock sur Kubernetes

Durée totale : **3 h** (déroulé officiel du TP). Ce guide indique, pour chaque partie, quoi dire, quoi taper, quoi montrer à l'écran et les questions probables du jury.

## Préparation (la veille)

- Faire une répétition complète avec `scripts\deploy-all.ps1`, puis `scripts\cleanup.ps1`.
- Vérifier que les images `kubesouk:v1` et `kubesouk:v2` sont déjà chargées (`minikube image ls`).
- Ajouter `127.0.0.1 kubesouk.local` dans le fichier `hosts`.
- Avoir le README ouvert pour copier les commandes.

## Disposition de l'écran

```
┌──────────────────────────┬──────────────────────────┐
│ Terminal 1 : commandes   │ Navigateur : frontend     │
├──────────────────────────┤ SoukStock                 │
│ Terminal 2 :             │                           │
│ kubectl get pods -n      │                           │
│ kubesouk -w  (en continu)│                           │
└──────────────────────────┴──────────────────────────┘
```
Le terminal 2 reste ouvert toute la démo : le jury voit les pods naître, mourir et redémarrer en direct.

## Introduction (2 min)

> « Notre projet s'appelle **SoukStock** : une application Python Flask qui gère le stock d'une coopérative artisanale. Le métier est volontairement simple : chaque fonctionnalité sert à démontrer une notion Kubernetes. Le frontend a une section par partie du TP, avec la commande correspondante. »

Montrer rapidement le schéma d'architecture du README.

---

## 1. Installation (25 min)

**Dire :** WSL 2 fournit le noyau Linux sous Windows, Docker Desktop exécute les conteneurs, minikube crée un cluster d'un nœud dans Docker, kubectl est le client qui parle à l'API Kubernetes.

**Montrer :** `wsl --status`, `docker version`, `minikube version`, `kubectl version --client`.

**Question possible :** *Pourquoi WSL 2 ?* Docker a besoin d'un noyau Linux ; WSL 2 en fournit un vrai, plus rapide que l'ancienne VM Hyper-V.

## 2. Le cluster (20 min)

**Taper :** `minikube start`, `minikube status`, `kubectl get nodes`, `minikube addons list`, activer `metrics-server` et `ingress`.

**Montrer dans Docker Desktop :** le conteneur `minikube` = notre nœud.

**Expliquer le Dockerfile** (ouvert à l'écran) : image Python slim, cache des dépendances, `APP_VERSION` passée au build pour produire v1 et v2. Puis `docker build` et `minikube image load`.

**Question possible :** *Pourquoi `imagePullPolicy: Never` ?* L'image est locale, pas sur un registre ; sans ça Kubernetes essaierait Docker Hub.

## 3-4. Pods et Deployments (35 min)

1. Namespace + `premier-pod` + `port-forward` : ouvrir le frontend, **le bandeau affiche le nom du pod**.
2. `kubectl delete pod premier-pod` : il ne revient pas.
   > « Un pod seul n'a personne pour le surveiller. »
3. Appliquer ConfigMap, Secret, MySQL (annoncer qu'on les détaille plus tard), puis le Deployment.
4. `kubectl get deploy,rs,pods` : expliquer la chaîne Deployment > ReplicaSet > Pods.
5. `kubectl scale --replicas=5` puis retour à 3.
6. **Frontend, section Parties 3-4 :** bouton **Arrêter ce conteneur** ; le terminal 2 montre `RESTARTS 1`.
7. `kubectl delete pod <pod>` : un nouveau pod (nouveau nom) apparaît immédiatement.
   > « Le ReplicaSet compare l'état réel (2) à l'état désiré (3) et corrige : c'est la boucle de réconciliation. »

**Différence à souligner :** crash du conteneur = même pod, RESTARTS +1 ; suppression du pod = nouveau pod.

## 5-6. Services et configuration (35 min)

**Service**
1. Appliquer le Service, montrer `kubectl get endpoints` : les IP des 3 pods.
2. `minikube service ... --url`, ouvrir l'URL.
3. **Frontend, section Partie 5 :** **Envoyer 30 requêtes** : les barres montrent 3 pods.
   > « Le Service donne une adresse stable et répartit la charge ; les pods peuvent changer d'IP, le Service reste. »
4. Comparer avec `port-forward svc/...` : un seul pod répond, car port-forward se connecte à un pod précis.

**ConfigMap et Secret**
1. **Frontend, section Partie 6 :** le tableau indique la source de chaque valeur.
2. `kubectl get secret -o yaml` : la valeur est en base64, la décoder devant le jury.
   > « base64 est un encodage, pas un chiffrement : le Secret sert à séparer et contrôler l'accès (RBAC). »
3. `kubectl edit configmap`, changer la couleur et le titre, `rollout restart`, recharger : **la page change de couleur**. Effet visuel fort.

## 7-8. Stockage et mises à jour (35 min)

**Stockage**
1. `kubectl get pvc,pv` : le PVC est `Bound`, minikube a créé le PV automatiquement.
2. **Frontend, section Partie 7 :** ajouter « Lanterne en cuivre ». La colonne « Créé par le pod » montre quel pod a écrit.
3. `kubectl delete pod -l app=mysql` ; pendant la coupure, la section affiche « Base injoignable ».
4. Quand MySQL revient : le produit est toujours là.
   > « Le conteneur est éphémère, le volume ne l'est pas. »

**Rolling update**
1. **Frontend, section Partie 8 :** **Surveiller les versions**.
2. `kubectl set image ... kubesouk:v2` et `rollout status`.
3. Le journal passe de v1 à v2, **zéro ligne d'erreur**, le badge devient vert.
   > « maxSurge 1 et maxUnavailable 0 : un nouveau pod est créé, attend d'être Ready, puis un ancien est supprimé. »
4. `kubectl get rs` : deux ReplicaSets ; `rollout history` ; `rollout undo` : retour en v1 visible dans le journal.

## 9-11. Santé, Ingress, débogage (35 min)

**Sondes (Partie 9)**
1. **Frontend, section Partie 9 :** les deux sondes sont vertes.
2. **Faire échouer la liveness** : ~15 s plus tard, RESTARTS +1 ; montrer les Events avec `kubectl describe pod`.
3. `kubectl scale deployment mysql --replicas=0` : pods web `0/1`, endpoints vides, **mais pas de redémarrage**. Remettre MySQL.
   > « Liveness : redémarrer si bloqué. Readiness : ne pas envoyer de trafic si pas prêt. »

**Ingress (Partie 10)**
1. `minikube tunnel` (admin) déjà lancé ; ouvrir http://kubesouk.local.
2. **Frontend, section Partie 10 :** « via l'Ingress (nginx) ».
   > « L'Ingress est un routeur HTTP par nom de domaine, devant les Services. »

**HPA (Partie 10)**
1. `kubectl get hpa -w` dans le terminal 1.
2. **Charger le CPU 120 s** : la colonne TARGETS monte au-dessus de 50 %, REPLICAS passe à 4, 5, 6 ; le terminal 2 montre les nouveaux pods.
   > « Les requests CPU sont indispensables : le HPA calcule un pourcentage de la request. »

**CronJob (Partie 11)**
1. `kubectl get cronjob,jobs` ; lancer `kubectl create job rapport-manuel --from=cronjob/kubesouk-rapport` pour ne pas attendre.
2. **Frontend, section Partie 11 :** un nouveau rapport apparaît avec le nom du pod du Job.

**Débogage (Partie 11)**
1. `kubectl apply -f k8s/debug/` puis `kubectl get pods`.
2. Pour chaque pod cassé, suivre la méthode : **get** (statut) > **describe** (Events) > **logs** (`--previous`) > corriger.
3. Conclure par `kubectl get events --sort-by=.lastTimestamp`.

## Conclusion (2 min)

> « Avec une seule application Python, nous avons couvert le cycle de vie complet : construire l'image, la déployer, l'exposer, la configurer, persister ses données, la mettre à jour sans coupure, la surveiller, la faire monter en charge, planifier des tâches et diagnostiquer les pannes. »

Puis `kubectl delete namespace kubesouk`.

## Plan B si quelque chose bloque

| Problème en direct | Réaction |
|---|---|
| `kubesouk.local` ne répond pas | Utiliser `minikube service --url` et expliquer l'Ingress avec `kubectl describe ingress` |
| HPA reste à `<unknown>` | Montrer `kubectl top pods` et le YAML, expliquer le calcul |
| MySQL lent au démarrage | Profiter de l'attente pour montrer `0/1 READY` : c'est la readiness en action |
| Le CronJob tarde | `kubectl create job ... --from=cronjob/...` |
