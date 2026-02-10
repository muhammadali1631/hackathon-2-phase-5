#!/bin/bash
set -e

echo "=== Oracle OKE Cluster Setup ==="
echo ""

# Check prerequisites
if ! command -v oci &> /dev/null; then
    echo "Error: OCI CLI not found. Please install it first."
    echo "Visit: https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm"
    exit 1
fi

if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl not found. Please install it first."
    exit 1
fi

# Check required environment variables
if [ -z "$COMPARTMENT_ID" ]; then
    echo "Error: COMPARTMENT_ID environment variable not set"
    echo "Usage: export COMPARTMENT_ID=ocid1.compartment.oc1..your-id"
    exit 1
fi

REGION=${REGION:-us-ashburn-1}
CLUSTER_NAME=${CLUSTER_NAME:-todo-app-cluster}
NODE_POOL_NAME=${NODE_POOL_NAME:-todo-app-pool}

echo "Configuration:"
echo "  Region: $REGION"
echo "  Compartment: $COMPARTMENT_ID"
echo "  Cluster Name: $CLUSTER_NAME"
echo ""

# Create OKE cluster (Always Free tier compatible)
echo "Creating OKE cluster..."
echo "Note: This uses Always Free tier resources (2 x VM.Standard.E2.1.Micro nodes)"
echo ""

# Note: Actual cluster creation requires VCN, subnets, etc.
# This is a simplified script - in production, use Terraform or OCI Console

echo "Please create the cluster manually via OCI Console:"
echo "1. Go to Developer Services > Kubernetes Clusters (OKE)"
echo "2. Click 'Create Cluster'"
echo "3. Choose 'Quick Create'"
echo "4. Select:"
echo "   - Shape: VM.Standard.E2.1.Micro (Always Free)"
echo "   - Number of nodes: 2"
echo "   - Kubernetes version: Latest"
echo "5. Click 'Create Cluster'"
echo ""
echo "After cluster is created, download kubeconfig:"
echo "  oci ce cluster create-kubeconfig --cluster-id <cluster-ocid> --file ~/.kube/config --region $REGION"
echo ""

# Wait for user confirmation
read -p "Press Enter after cluster is created and kubeconfig is configured..."

# Verify kubectl access
echo "Verifying kubectl access..."
kubectl cluster-info

# Install NGINX Ingress Controller
echo ""
echo "Installing NGINX Ingress Controller..."
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

echo ""
echo "Waiting for ingress controller to be ready..."
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=120s

echo ""
echo "✓ OKE cluster setup complete!"
echo ""
echo "Next steps:"
echo "1. Run ./dapr-init.sh to install Dapr"
echo "2. Run ./create-secrets.sh to create Kubernetes secrets"
echo "3. Deploy application with Helm"
