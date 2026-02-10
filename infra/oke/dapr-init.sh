#!/bin/bash
set -e

echo "=== Dapr Initialization on Kubernetes ==="
echo ""

# Check if Dapr CLI is installed
if ! command -v dapr &> /dev/null; then
    echo "Dapr CLI not found. Installing..."
    wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash
fi

# Check Dapr version
echo "Dapr CLI version:"
dapr version

# Initialize Dapr on Kubernetes
echo ""
echo "Installing Dapr on Kubernetes cluster..."
dapr init --kubernetes --wait

# Verify Dapr installation
echo ""
echo "Verifying Dapr installation..."
kubectl get pods -n dapr-system

# Wait for all Dapr pods to be ready
echo ""
echo "Waiting for Dapr pods to be ready..."
kubectl wait --for=condition=ready pod --all -n dapr-system --timeout=300s

# Apply Dapr components
echo ""
echo "Applying Dapr components..."
kubectl apply -f ../dapr-components/

# Verify components
echo ""
echo "Verifying Dapr components..."
kubectl get components

echo ""
echo "✓ Dapr initialization complete!"
echo ""
echo "Dapr Dashboard (optional):"
echo "  Run: dapr dashboard -k"
echo "  Access at: http://localhost:8080"
echo ""
echo "Next steps:"
echo "1. Run ./create-secrets.sh to create Kubernetes secrets"
echo "2. Deploy application with Helm"
