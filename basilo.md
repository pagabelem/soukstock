# TP Kubernetes – SoukStock
## 1. Objectif général du TP

Le TP avait pour objectif de nous apprendre à déployer, configurer, administrer et surveiller une application conteneurisée avec Kubernetes, en utilisant WSL 2, Docker Desktop, Minikube et kubectl.

L'application utilisée est **SoukStock**, une application web connectée à une base de données MySQL.

Le TP était organisé en six grandes parties :

| Partie | Travail demandé |
|---|---|
| 1. Installation | Installer et vérifier WSL 2, Docker Desktop, Minikube et kubectl. |
| 2. Le cluster | Démarrer Minikube, vérifier son état et découvrir les addons. |
| 3–4. Pods et Deployments | Créer un Pod, gérer les namespaces, les réplicas et tester l'auto-réparation. |
| 5–6. Services et configuration | Exposer l'application, tester la répartition du trafic et utiliser ConfigMap et Secret. |
| 7–8. Stockage et mises à jour | Configurer un volume persistant avec MySQL, effectuer un Rolling Update et un Rollback. |
| 9–11. Santé, Ingress et débogage | Configurer les sondes, l'autoscaling HPA, Ingress, CronJob et diagnostiquer des erreurs. |

---

## 2. Tout ce que j'ai réalisé pendant le TP

### Partie 1 – Installation de l'environnement

J'ai vérifié et utilisé les outils suivants :
- WSL 2 ;
- Docker Desktop ;
- Minikube ;
- kubectl, utilisé à travers `minikube kubectl`.

J'ai également vérifié que Docker fonctionnait correctement et que Minikube pouvait utiliser Docker comme pilote.

### Partie 2 – Démarrage et gestion du cluster

J'ai :
- démarré le cluster Minikube ;
- vérifié son état ;
- consulté les informations du cluster ;
- vérifié les composants Kubernetes ;
- créé et utilisé le namespace `kubesouk`.

### Partie 3 – Création des Pods et configuration

J'ai :
- construit les images Docker `kubesouk:v1` et `kubesouk:v2` ;
- chargé les images dans Minikube ;
- créé un premier Pod ;
- vérifié son fonctionnement ;
- créé une ConfigMap pour les paramètres de l'application ;
- créé un Secret pour les informations sensibles ;
- déployé MySQL avec un stockage persistant.

### Partie 4 – Deployments et auto-réparation

J'ai :
- créé un Deployment pour l'application web ;
- démarré plusieurs réplicas ;
- augmenté le nombre de réplicas de 3 à 5 ;
- réduit ensuite le nombre à 3 ;
- supprimé volontairement un Pod pour vérifier sa recréation automatique ;
- provoqué l'arrêt d'un conteneur depuis l'application pour observer son redémarrage.

J'ai ainsi vérifié le mécanisme d'auto-réparation de Kubernetes.

### Partie 5 – Services et exposition de l'application

J'ai :
- créé un Service Kubernetes ;
- vérifié ses endpoints ;
- exposé l'application avec `minikube service` ;
- utilisé le port-forward ;
- envoyé plusieurs requêtes pour observer la distribution du trafic entre les Pods.

### Partie 6 – ConfigMap et Secret

J'ai :
- inspecté les variables d'environnement ;
- modifié le titre de l'application en `SoukStock Fès` ;
- modifié sa couleur avec `#B5462E` ;
- redémarré le Deployment ;
- vérifié que les nouvelles configurations étaient prises en compte ;
- contrôlé que les informations sensibles du Secret n'étaient pas affichées en clair dans l'interface.

### Partie 7 – Stockage persistant et MySQL

J'ai :
- créé un PersistentVolumeClaim (PVC) ;
- vérifié que le PVC était lié à un PersistentVolume (PV) ;
- utilisé MySQL avec le volume persistant ;
- ajouté un produit de test : « Lanterne en cuivre », provenant de l'artisan Souk Marrakech ;
- supprimé volontairement le Pod MySQL ;
- vérifié que le produit était toujours présent après le redémarrage du Pod.

Cela a permis de démontrer la persistance des données.

### Partie 8 – Rolling Update et Rollback

J'ai :
- vérifié la présence des images v1 et v2 ;
- effectué une mise à jour de l'application vers `kubesouk:v2` ;
- suivi le déploiement ;
- consulté l'historique des versions ;
- effectué un Rollback ;
- vérifié que l'application était revenue à `kubesouk:v1`.

### Partie 9 – Liveness et Readiness Probes

J'ai configuré et vérifié :
- la Liveness Probe sur `/healthz` ;
- la Readiness Probe sur `/ready`.

J'ai ensuite :
- provoqué volontairement un échec de Liveness ;
- observé le redémarrage des conteneurs ;
- consulté les événements et les compteurs de redémarrage ;
- arrêté temporairement MySQL en mettant son Deployment à zéro ;
- constaté que les Pods web n'étaient plus prêts ;
- redémarré MySQL ;
- vérifié le retour à l'état opérationnel des Pods web.

### Partie 10 – Ingress et HPA

**Ingress :**
- activé le contrôleur Ingress NGINX ;
- appliqué la configuration Ingress ;
- configuré le nom de domaine local `kubesouk.local` ;
- ajouté l'entrée correspondante dans le fichier Windows `hosts` ;
- démarré le tunnel Minikube ;
- vérifié l'accès à l'application par Ingress.

**HPA :**
- créé le Horizontal Pod Autoscaler ;
- configuré un minimum de 2 et un maximum de 6 réplicas ;
- défini une cible CPU de 50 % ;
- provoqué une charge CPU depuis l'interface ;
- observé l'augmentation automatique de 3 à 6 réplicas ;
- attendu la diminution de la charge ;
- vérifié le retour à 2 réplicas.

### Partie 11 – CronJob et débogage

**CronJob :**
- créé un CronJob nommé `kubesouk-rapport` ;
- vérifié son exécution périodique ;
- consulté les Jobs créés ;
- consulté les journaux ;
- créé un Job manuel nommé `rapport-manuel` à partir du CronJob ;
- vérifié sa réussite.

**Débogage :**

J'ai créé volontairement trois situations d'erreur :

| Pod | État observé | Signification |
|---|---|---|
| `casse-crash` | CrashLoopBackOff | Le conteneur échoue et Kubernetes tente de le redémarrer. |
| `casse-image` | ImagePullBackOff | Kubernetes n'arrive pas à récupérer l'image demandée. |
| `casse-pending` | Pending | Le Pod ne peut pas être planifié, notamment par manque de CPU et de mémoire. |

J'ai également consulté les événements Kubernetes et utilisé les commandes de diagnostic proposées dans le TP.

**Remarque :** le nettoyage final du namespace et la suppression du cluster n'ont pas été exécutés, afin de conserver l'application et les données. L'exécution facultative de l'application Python hors Kubernetes n'a pas été réalisée.

---

## 3. Après le redémarrage de mon PC : comment retrouver mon application ?

Le redémarrage du PC ne signifie pas que tu dois refaire le TP. Le cluster et les ressources sont conservés dans l'environnement Minikube, tant que tu ne les supprimes pas.

Voici la procédure à suivre.

### Étape 1 – Démarrer Docker Desktop

1. Allumer ton PC.
2. Ouvrir Docker Desktop.
3. Attendre que Docker indique qu'il est opérationnel.

Ne lance pas Minikube avant que Docker soit prêt.

### Étape 2 – Ouvrir PowerShell

Ouvre PowerShell et exécute :

```powershell
# Vérifier que Docker fonctionne
docker info

# Démarrer le cluster Minikube existant
minikube start --driver=docker

# Vérifier l'état du cluster
minikube status
```

Attention : utilise bien cette commande sans ajouter `--cpus` ou `--memory`, car ton profil Minikube existe déjà avec ses ressources configurées.

### Étape 3 – Vérifier les ressources Kubernetes

```powershell
# Vérifier les nœuds
minikube kubectl -- get nodes

# Vérifier les Pods du projet
minikube kubectl -- get pods -n kubesouk -o wide

# Vérifier les Deployments
minikube kubectl -- get deployments -n kubesouk

# Vérifier les Services
minikube kubectl -- get services -n kubesouk

# Vérifier les volumes persistants
minikube kubectl -- get pvc -n kubesouk
```

Tu dois normalement retrouver :
- MySQL : 1 Pod opérationnel ;
- SoukStock web : 2 Pods opérationnels ;
- les trois Pods de débogage dans leurs états d'erreur volontaires ;
- les ressources de stockage persistantes.

Les Pods peuvent prendre quelques instants pour revenir à l'état `Running`.

### Étape 4 – Accéder au frontend avec Ingress

Ton domaine local est :

`http://kubesouk.local`

Pour retrouver l'accès Ingress :

**Terminal PowerShell n° 1 – Vérifier l'Ingress**

```powershell
# Vérifier le contrôleur Ingress
minikube kubectl -- get pods -n ingress-nginx

# Vérifier la configuration Ingress
minikube kubectl -- get ingress -n kubesouk

# Vérifier que le nom de domaine est configuré dans Windows
Select-String "kubesouk.local" C:\Windows\System32\drivers\etc\hosts
```

**Terminal PowerShell n° 2 – Démarrer le tunnel**

Ouvre un nouveau PowerShell en tant qu'administrateur :

```powershell
# Démarrer le tunnel nécessaire à l'accès Ingress
minikube tunnel
```

Laisse ce terminal ouvert pendant tes tests.

**Terminal n° 3 – Navigateur**

Ouvre ton navigateur et accède à :

`http://kubesouk.local`

Si le navigateur ne trouve pas le site, vérifie d'abord que le tunnel est toujours actif, que le contrôleur Ingress fonctionne et que l'entrée `hosts` est présente.

### Étape 5 – Accéder au frontend avec le Service (solution alternative)

Si tu souhaites accéder directement à l'application sans passer par Ingress :

Ouvre un nouveau PowerShell :

```powershell
# Afficher l'URL du Service web
minikube service kubesouk-web -n kubesouk --url
```

Minikube affiche une URL locale.

Copie cette URL dans ton navigateur.

Garde le terminal ouvert pendant que tu utilises cette URL, car le processus de service peut être nécessaire pour maintenir l'accès.

---

## 4. Commandes pour refaire les principaux tests du TP

Toutes les commandes ci-dessous sont à exécuter dans PowerShell.

### A. Vérifier l'état général

```powershell
# État du cluster
minikube status

# Pods
minikube kubectl -- get pods -n kubesouk

# Deployments
minikube kubectl -- get deployments -n kubesouk

# Services et endpoints
minikube kubectl -- get services -n kubesouk
minikube kubectl -- get endpoints -n kubesouk

# Ingress
minikube kubectl -- get ingress -n kubesouk
```

### B. Vérifier les réplicas et l'autoscaling

```powershell
# Vérifier les réplicas web
minikube kubectl -- get deployment kubesouk-web -n kubesouk

# Vérifier le HPA
minikube kubectl -- get hpa -n kubesouk

# Observer l'évolution du HPA
minikube kubectl -- get hpa -n kubesouk -w

# Vérifier la consommation CPU
minikube kubectl -- top pods -n kubesouk
```

Pour tester l'autoscaling, ouvre le frontend et utilise le bouton de charge CPU pendant 120 secondes, comme lors du TP.

Dans un autre terminal :

```powershell
# Observer le nombre de réplicas
minikube kubectl -- get pods -n kubesouk -w
```

Tu peux ainsi observer l'augmentation puis la diminution du nombre de Pods.

### C. Vérifier MySQL et la persistance

```powershell
# Vérifier le Pod MySQL
minikube kubectl -- get pods -n kubesouk -l app=mysql

# Vérifier le PVC
minikube kubectl -- get pvc -n kubesouk

# Vérifier le PV
minikube kubectl -- get pv
```

Pour vérifier les données, utilise le frontend et recherche le produit de test « Lanterne en cuivre ».

Ne supprime surtout pas le PVC si tu souhaites conserver les données.

### D. Vérifier les logs de l'application

```powershell
# Afficher les Pods web
minikube kubectl -- get pods -n kubesouk

# Afficher les logs d'un Pod web
minikube kubectl -- logs NOM_DU_POD -n kubesouk

# Afficher les logs MySQL
minikube kubectl -- logs NOM_DU_POD_MYSQL -n kubesouk

# Consulter les événements
minikube kubectl -- get events -n kubesouk --sort-by=.lastTimestamp
```

Remplace les noms indicatifs par ceux retournés par `get pods`.

### E. Vérifier le CronJob

```powershell
# Afficher le CronJob
minikube kubectl -- get cronjob -n kubesouk

# Afficher les Jobs
minikube kubectl -- get jobs -n kubesouk

# Observer les Jobs
minikube kubectl -- get jobs -n kubesouk -w

# Consulter les logs d'un Job
minikube kubectl -- logs job/rapport-manuel -n kubesouk
```

### F. Vérifier les erreurs de débogage

```powershell
# Afficher les Pods de débogage
minikube kubectl -- get pods -n kubesouk

# Examiner le Pod en CrashLoopBackOff
minikube kubectl -- describe pod casse-crash -n kubesouk

# Examiner le Pod en ImagePullBackOff
minikube kubectl -- describe pod casse-image -n kubesouk

# Examiner le Pod Pending
minikube kubectl -- describe pod casse-pending -n kubesouk
```

Ces trois états sont volontaires dans le cadre de l'exercice de diagnostic.

### G. Vérifier les mises à jour et l'historique

```powershell
# Consulter l'historique du Deployment
minikube kubectl -- rollout history deployment/kubesouk-web -n kubesouk

# Vérifier l'état du déploiement
minikube kubectl -- rollout status deployment/kubesouk-web -n kubesouk

# Vérifier l'image actuellement utilisée
minikube kubectl -- get deployment kubesouk-web -n kubesouk -o jsonpath="{.spec.template.spec.containers[*].image}"
```

Ne lance pas de Rollback ou de nouvelle mise à jour si tu souhaites simplement conserver l'état final validé.

---

## 5. Commandes à ne pas exécuter par erreur

Pour conserver ton travail et tes données, évite ces commandes :

```powershell
# NE PAS exécuter si tu souhaites conserver ton cluster
minikube delete

# NE PAS exécuter si tu souhaites conserver toutes les ressources du TP
minikube kubectl -- delete namespace kubesouk

# NE PAS exécuter si tu souhaites conserver les données MySQL
minikube kubectl -- delete pvc mysql-pvc -n kubesouk
```

Tu n'as pas besoin de réinstaller WSL, Docker Desktop, Minikube ou de reconstruire les images après un simple redémarrage.

---

## 6. Ma procédure rapide à retenir

Pour retrouver SoukStock après chaque redémarrage de PC, retiens essentiellement ces commandes :

```powershell
# 1. Démarrer Docker Desktop manuellement et attendre qu'il soit prêt.

# 2. Démarrer le cluster existant
minikube start --driver=docker

# 3. Vérifier Minikube
minikube status

# 4. Vérifier les Pods
minikube kubectl -- get pods -n kubesouk

# 5. Vérifier l'Ingress
minikube kubectl -- get ingress -n kubesouk

# 6. Dans un PowerShell administrateur séparé
minikube tunnel

# 7. Ouvrir le navigateur
# http://kubesouk.local
```

Si Ingress ne fonctionne pas, utilise cette commande pour obtenir une URL alternative :

```powershell
minikube service kubesouk-web -n kubesouk --url
```

**Conclusion :** le TP a permis de mettre en pratique les principales fonctionnalités de Kubernetes, depuis le déploiement d'une application jusqu'à sa configuration, son exposition, son autoscaling, la persistance des données et le diagnostic des incidents. Les parties 1 à 11 ont été réalisées et validées. Le cluster est conservé pour permettre de reprendre les démonstrations sans recommencer le travail.