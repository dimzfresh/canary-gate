#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
name="gate-$$-$RANDOM"
scratch=$(mktemp -d)
export KUBECONFIG="$scratch/config"
cleanup() {
  kind delete cluster --name "$name"
  rm -f "$KUBECONFIG"
  rmdir "$scratch"
}
trap cleanup EXIT
docker build -t gate-lab:local lab
kind create cluster --name "$name" --wait 120s
kind load docker-image gate-lab:local --name "$name"
kubectl create namespace gate-lab
for version in blue green; do
  kubectl create deployment "$version" --image=gate-lab:local --port=8080 --dry-run=client -o yaml |
    kubectl set env -f - VERSION="$version" --local -o yaml |
    kubectl -n gate-lab apply -f -
  kubectl -n gate-lab expose deployment "$version" --port=8080
done
kubectl -n gate-lab expose deployment blue --name=live --port=8080
kubectl -n gate-lab wait --for=condition=available deployment --all --timeout=120s
python3 lab/experiment.py
