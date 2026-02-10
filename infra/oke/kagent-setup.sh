#!/bin/bash
set -e

echo "=== kagent Setup ==="
echo ""

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl not found. Please install kubectl first."
    exit 1
fi

echo "Installing kagent for Kubernetes troubleshooting..."
echo ""

# Install kagent
echo "Applying kagent deployment..."
kubectl apply -f https://raw.githubusercontent.com/kagent-ai/kagent/main/deploy/kagent.yaml

# Wait for kagent to be ready
echo ""
echo "Waiting for kagent to be ready..."
kubectl wait --for=condition=ready pod -l app=kagent -n kagent-system --timeout=120s

echo ""
echo "✓ kagent installed successfully!"
echo ""
echo "Access kagent dashboard:"
echo "  kubectl port-forward -n kagent-system svc/kagent 8080:80"
echo "  Then open: http://localhost:8080"
echo ""
echo "kagent provides:"
echo "  - Automated troubleshooting"
echo "  - Root cause analysis"
echo "  - Remediation suggestions"
echo "  - Cluster health monitoring"
