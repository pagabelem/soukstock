#!/usr/bin/env bash
# =============================================================================
#  build-images.sh — même chose que build-images.ps1, pour WSL / Linux / macOS
#     bash scripts/build-images.sh
# =============================================================================
set -e                                                     # arrêt à la 1re erreur
docker build -t kubesouk:v1 --build-arg APP_VERSION=v1 .
docker build -t kubesouk:v2 --build-arg APP_VERSION=v2 .
minikube image load kubesouk:v1
minikube image load kubesouk:v2
minikube image ls | grep kubesouk
