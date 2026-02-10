# Secrets Management Guide

This guide covers secure secrets management using Kubernetes Secrets and Dapr Secrets building block.

## Overview

The application uses a layered approach to secrets management:
1. **Kubernetes Secrets**: Store encrypted secrets in Kubernetes
2. **Dapr Secrets Building Block**: Access secrets at runtime via Dapr API
3. **No Hardcoded Secrets**: All secrets retrieved dynamically

## Secret Types

### Application Secrets (app-secrets)

| Key | Description | Used By |
|-----|-------------|---------|
| `BETTER_AUTH_SECRET` | JWT signing secret | Backend |
| `COHERE_API_KEY` | Cohere AI API key | Backend |

### Database Secrets (database-secrets)

| Key | Description | Used By |
|-----|-------------|---------|
| `connection-string` | PostgreSQL connection URL | Backend, Audit Service |

### Kafka Secrets (kafka-secrets)

| Key | Description | Used By |
|-----|-------------|---------|
| `username` | Kafka/Redpanda username | All services via Dapr |
| `password` | Kafka/Redpanda password | All services via Dapr |

## Creating Secrets

### Using the Setup Script

```bash
# Set environment variables
export COHERE_API_KEY=your-cohere-api-key
export JWT_SECRET=$(openssl rand -base64 32)
export DATABASE_URL=postgresql://user:pass@host:5432/db
export KAFKA_USERNAME=your-username
export KAFKA_PASSWORD=your-password

# Run the script
cd infra/oke
./create-secrets.sh
```

### Manual Creation

```bash
# Create app-secrets
kubectl create secret generic app-secrets \
    --from-literal=BETTER_AUTH_SECRET="your-jwt-secret" \
    --from-literal=COHERE_API_KEY="your-cohere-key" \
    --namespace=default

# Create database-secrets
kubectl create secret generic database-secrets \
    --from-literal=connection-string="postgresql://..." \
    --namespace=default

# Create kafka-secrets
kubectl create secret generic kafka-secrets \
    --from-literal=username="your-username" \
    --from-literal=password="your-password" \
    --namespace=default
```

## Accessing Secrets via Dapr

### In Python (Backend/Microservices)

```python
from dapr.clients import DaprClient

# Get a secret
with DaprClient() as client:
    secret = client.get_secret(
        store_name='kubernetes-secrets',
        key='COHERE_API_KEY',
        secret_name='app-secrets'
    )
    api_key = secret.secret['COHERE_API_KEY']
```

### Via HTTP API

```bash
# Get secret from pod
kubectl exec <pod-name> -n default -- \
    curl http://localhost:3500/v1.0/secrets/kubernetes-secrets/app-secrets
```

## Security Best Practices

### 1. Never Commit Secrets

```bash
# Add to .gitignore
echo ".env" >> .gitignore
echo "*.secret" >> .gitignore
echo "secrets/" >> .gitignore
```

### 2. Use Strong Secrets

```bash
# Generate strong JWT secret
openssl rand -base64 32

# Generate strong password
openssl rand -base64 24
```

### 3. Rotate Secrets Regularly

```bash
# Update secret
kubectl create secret generic app-secrets \
    --from-literal=BETTER_AUTH_SECRET="new-secret" \
    --namespace=default \
    --dry-run=client -o yaml | kubectl apply -f -

# Restart pods to pick up new secret
kubectl rollout restart deployment -n default
```

### 4. Limit Secret Access

```bash
# Create service account with limited permissions
kubectl create serviceaccount app-sa -n default

# Create role for secret access
kubectl create role secret-reader \
    --verb=get \
    --resource=secrets \
    --resource-name=app-secrets \
    -n default

# Bind role to service account
kubectl create rolebinding app-sa-secret-reader \
    --role=secret-reader \
    --serviceaccount=default:app-sa \
    -n default
```

### 5. Enable Audit Logging

```bash
# Check secret access logs
kubectl logs -n kube-system -l component=kube-apiserver | grep secrets
```

## Verifying Secrets

### Check Secret Exists

```bash
# List secrets
kubectl get secrets -n default

# Describe secret (doesn't show values)
kubectl describe secret app-secrets -n default
```

### View Secret Values (Use Carefully)

```bash
# View base64 encoded values
kubectl get secret app-secrets -n default -o yaml

# Decode specific key
kubectl get secret app-secrets -n default -o jsonpath='{.data.COHERE_API_KEY}' | base64 -d
```

### Test Secret Access from Pod

```bash
# Test Dapr secrets access
kubectl exec <pod-name> -n default -- \
    curl http://localhost:3500/v1.0/secrets/kubernetes-secrets/app-secrets
```

## Troubleshooting

### Secret Not Found

**Error**: `secret "app-secrets" not found`

**Solution**:
```bash
# Verify secret exists
kubectl get secret app-secrets -n default

# Recreate if missing
cd infra/oke
./create-secrets.sh
```

### Permission Denied

**Error**: `secrets "app-secrets" is forbidden`

**Solution**:
```bash
# Check service account permissions
kubectl describe role secret-reader -n default

# Verify role binding
kubectl describe rolebinding app-sa-secret-reader -n default
```

### Dapr Cannot Access Secret

**Error**: `failed to get secret from secret store`

**Solution**:
```bash
# Check Dapr secrets component
kubectl get component kubernetes-secrets -n default

# Check Dapr sidecar logs
kubectl logs <pod-name> -n default -c daprd | grep secret
```

## Secret Rotation Procedure

### 1. Generate New Secret

```bash
NEW_SECRET=$(openssl rand -base64 32)
```

### 2. Update Kubernetes Secret

```bash
kubectl create secret generic app-secrets \
    --from-literal=BETTER_AUTH_SECRET="$NEW_SECRET" \
    --namespace=default \
    --dry-run=client -o yaml | kubectl apply -f -
```

### 3. Restart Applications

```bash
# Restart all deployments
kubectl rollout restart deployment -n default

# Wait for rollout
kubectl rollout status deployment/todo-app-backend -n default
```

### 4. Verify New Secret

```bash
# Test application functionality
curl http://<app-url>/api/health

# Check logs for errors
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default --tail=50
```

## External Secrets (Advanced)

For production, consider using external secrets managers:

### HashiCorp Vault

```bash
# Install Vault
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault

# Configure Dapr Vault component
# See: https://docs.dapr.io/reference/components-reference/supported-secret-stores/hashicorp-vault/
```

### AWS Secrets Manager

```bash
# Configure Dapr AWS Secrets component
# See: https://docs.dapr.io/reference/components-reference/supported-secret-stores/aws-secret-manager/
```

### Azure Key Vault

```bash
# Configure Dapr Azure Key Vault component
# See: https://docs.dapr.io/reference/components-reference/supported-secret-stores/azure-keyvault/
```

## Compliance and Auditing

### Enable Secret Access Logging

```bash
# Check Kubernetes audit logs
kubectl logs -n kube-system -l component=kube-apiserver | grep "secrets"
```

### Regular Security Audits

```bash
# List all secrets
kubectl get secrets --all-namespaces

# Check secret age
kubectl get secrets -n default -o json | jq '.items[] | {name: .metadata.name, age: .metadata.creationTimestamp}'
```

### Secret Scanning

```bash
# Scan repository for leaked secrets
git secrets --scan

# Use tools like:
# - truffleHog
# - git-secrets
# - detect-secrets
```

## Emergency Procedures

### Compromised Secret

1. **Immediately rotate the secret**
2. **Restart all affected services**
3. **Review access logs**
4. **Notify security team**
5. **Update incident log**

### Lost Secret

1. **Generate new secret**
2. **Update Kubernetes secret**
3. **Restart services**
4. **Test functionality**
5. **Document in runbook**

## References

- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [Dapr Secrets Building Block](https://docs.dapr.io/developing-applications/building-blocks/secrets/)
- [Secret Management Best Practices](https://kubernetes.io/docs/concepts/security/secrets-good-practices/)
