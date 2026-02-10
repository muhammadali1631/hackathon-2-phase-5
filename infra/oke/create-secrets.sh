#!/bin/bash
set -e

echo "=== Creating Kubernetes Secrets ==="
echo ""

# Check required environment variables
REQUIRED_VARS=("COHERE_API_KEY" "JWT_SECRET" "DATABASE_URL" "KAFKA_USERNAME" "KAFKA_PASSWORD")
MISSING_VARS=()

for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        MISSING_VARS+=("$var")
    fi
done

if [ ${#MISSING_VARS[@]} -ne 0 ]; then
    echo "Error: Missing required environment variables:"
    for var in "${MISSING_VARS[@]}"; do
        echo "  - $var"
    done
    echo ""
    echo "Please set them before running this script:"
    echo "  export COHERE_API_KEY=your-key"
    echo "  export JWT_SECRET=\$(openssl rand -base64 32)"
    echo "  export DATABASE_URL=postgresql://user:pass@host:5432/db"
    echo "  export KAFKA_USERNAME=your-username"
    echo "  export KAFKA_PASSWORD=your-password"
    exit 1
fi

NAMESPACE=${NAMESPACE:-default}

echo "Creating secrets in namespace: $NAMESPACE"
echo ""

# Create application secrets
echo "Creating app-secrets..."
kubectl create secret generic app-secrets \
    --from-literal=BETTER_AUTH_SECRET="$JWT_SECRET" \
    --from-literal=COHERE_API_KEY="$COHERE_API_KEY" \
    --namespace="$NAMESPACE" \
    --dry-run=client -o yaml | kubectl apply -f -

# Create database secrets
echo "Creating database-secrets..."
kubectl create secret generic database-secrets \
    --from-literal=connection-string="$DATABASE_URL" \
    --namespace="$NAMESPACE" \
    --dry-run=client -o yaml | kubectl apply -f -

# Create Kafka secrets
echo "Creating kafka-secrets..."
kubectl create secret generic kafka-secrets \
    --from-literal=username="$KAFKA_USERNAME" \
    --from-literal=password="$KAFKA_PASSWORD" \
    --namespace="$NAMESPACE" \
    --dry-run=client -o yaml | kubectl apply -f -

# Verify secrets
echo ""
echo "Verifying secrets..."
kubectl get secrets -n "$NAMESPACE" | grep -E "app-secrets|database-secrets|kafka-secrets"

echo ""
echo "✓ Secrets created successfully!"
echo ""
echo "Security reminder:"
echo "  - Never commit secrets to version control"
echo "  - Rotate secrets regularly"
echo "  - Use RBAC to restrict secret access"
echo "  - Consider using external secrets manager (Vault, AWS Secrets Manager)"
echo ""
echo "Next steps:"
echo "1. Update infra/helm/todo-app/values-oke.yaml with your configuration"
echo "2. Deploy application: helm upgrade --install todo-app ./infra/helm/todo-app -f ./infra/helm/todo-app/values-oke.yaml"
