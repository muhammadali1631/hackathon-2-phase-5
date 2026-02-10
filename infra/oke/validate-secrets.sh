#!/bin/bash
set -e

echo "=== Kubernetes Secrets Validation ==="
echo ""

NAMESPACE=${NAMESPACE:-default}
FAILED=0

# Function to check if secret exists
check_secret_exists() {
    local secret_name=$1
    if kubectl get secret "$secret_name" -n "$NAMESPACE" &> /dev/null; then
        echo "✓ Secret '$secret_name' exists"
        return 0
    else
        echo "✗ Secret '$secret_name' NOT FOUND"
        FAILED=1
        return 1
    fi
}

# Function to check if secret has required keys
check_secret_keys() {
    local secret_name=$1
    shift
    local required_keys=("$@")
    
    for key in "${required_keys[@]}"; do
        if kubectl get secret "$secret_name" -n "$NAMESPACE" -o jsonpath="{.data.$key}" &> /dev/null; then
            local value=$(kubectl get secret "$secret_name" -n "$NAMESPACE" -o jsonpath="{.data.$key}" | base64 -d)
            if [ -n "$value" ]; then
                echo "  ✓ Key '$key' exists and has value"
            else
                echo "  ✗ Key '$key' exists but is EMPTY"
                FAILED=1
            fi
        else
            echo "  ✗ Key '$key' NOT FOUND"
            FAILED=1
        fi
    done
}

# Function to check for secrets in logs
check_logs_for_secrets() {
    echo ""
    echo "Checking logs for exposed secrets..."
    
    # Get recent logs from all pods
    for pod in $(kubectl get pods -n "$NAMESPACE" -o jsonpath='{.items[*].metadata.name}'); do
        # Check for common secret patterns
        if kubectl logs "$pod" -n "$NAMESPACE" --tail=100 2>/dev/null | grep -iE "(password|secret|api[_-]?key|token)" | grep -v "REDACTED" | grep -v "****" &> /dev/null; then
            echo "  ⚠ Warning: Potential secret exposure in pod '$pod' logs"
            echo "    Review logs manually: kubectl logs $pod -n $NAMESPACE"
        fi
    done
}

echo "Validating secrets in namespace: $NAMESPACE"
echo ""

# Check app-secrets
echo "Checking app-secrets..."
if check_secret_exists "app-secrets"; then
    check_secret_keys "app-secrets" "BETTER_AUTH_SECRET" "COHERE_API_KEY"
fi
echo ""

# Check database-secrets
echo "Checking database-secrets..."
if check_secret_exists "database-secrets"; then
    check_secret_keys "database-secrets" "connection-string"
fi
echo ""

# Check kafka-secrets
echo "Checking kafka-secrets..."
if check_secret_exists "kafka-secrets"; then
    check_secret_keys "kafka-secrets" "username" "password"
fi
echo ""

# Check for secret exposure in logs
check_logs_for_secrets

echo ""
if [ $FAILED -eq 0 ]; then
    echo "✓ All secrets validation checks PASSED"
    exit 0
else
    echo "✗ Some secrets validation checks FAILED"
    echo ""
    echo "To fix:"
    echo "  1. Run: cd infra/oke && ./create-secrets.sh"
    echo "  2. Restart pods: kubectl rollout restart deployment -n $NAMESPACE"
    exit 1
fi
