# Oracle OKE Deployment Guide

This guide walks you through deploying the Todo App to Oracle Kubernetes Engine (OKE).

## Prerequisites

- Oracle Cloud Infrastructure (OCI) account with Always Free tier
- OCI CLI installed and configured
- kubectl installed
- Helm 3 installed
- Dapr CLI installed
- Access to Redpanda Cloud (or self-hosted Kafka)
- Neon PostgreSQL database

## Step 1: Setup OKE Cluster

```bash
# Set required environment variables
export COMPARTMENT_ID=ocid1.compartment.oc1..your-compartment-id
export REGION=us-ashburn-1

# Run cluster setup script
cd infra/oke
chmod +x cluster-setup.sh
./cluster-setup.sh
```

This script will:
- Create an OKE cluster with 2 nodes (Always Free tier)
- Configure kubectl to access the cluster
- Install NGINX Ingress Controller

## Step 2: Initialize Dapr

```bash
# Install Dapr on the cluster
chmod +x dapr-init.sh
./dapr-init.sh
```

This script will:
- Install Dapr CLI (if not already installed)
- Initialize Dapr on Kubernetes
- Deploy Dapr components (Kafka Pub/Sub, PostgreSQL State Store, Kubernetes Secrets)

## Step 3: Create Kubernetes Secrets

```bash
# Set secret values
export COHERE_API_KEY=your-cohere-api-key
export JWT_SECRET=$(openssl rand -base64 32)
export DATABASE_URL=postgresql://user:pass@host.neon.tech:5432/dbname?sslmode=require
export KAFKA_USERNAME=your-redpanda-username
export KAFKA_PASSWORD=your-redpanda-password

# Create secrets
chmod +x create-secrets.sh
./create-secrets.sh
```

## Step 4: Update Helm Values

Edit `infra/helm/todo-app/values-oke.yaml`:

1. Update `global.domain` with your actual domain
2. Update `dapr.kafka.bootstrapUrl` with your Redpanda bootstrap URL
3. Update image repositories to point to your container registry (ghcr.io, Docker Hub, or OCR)

```yaml
global:
  domain: todo-app.yourdomain.com

dapr:
  enabled: true
  kafka:
    bootstrapUrl: "seed-abc123.cloud.redpanda.com"

frontend:
  image:
    repository: ghcr.io/your-org/todo-frontend
    tag: latest

backend:
  image:
    repository: ghcr.io/your-org/todo-backend
    tag: latest
```

## Step 5: Build and Push Docker Images

```bash
# Build backend image
cd backend
docker build -t ghcr.io/your-org/todo-backend:latest .
docker push ghcr.io/your-org/todo-backend:latest

# Build frontend image
cd ../frontend
docker build -t ghcr.io/your-org/todo-frontend:latest .
docker push ghcr.io/your-org/todo-frontend:latest

# Build microservices
cd ../microservices/notification-service
docker build -t ghcr.io/your-org/todo-notification-service:latest .
docker push ghcr.io/your-org/todo-notification-service:latest

cd ../recurring-task-service
docker build -t ghcr.io/your-org/todo-recurring-service:latest .
docker push ghcr.io/your-org/todo-recurring-service:latest

cd ../audit-service
docker build -t ghcr.io/your-org/todo-audit-service:latest .
docker push ghcr.io/your-org/todo-audit-service:latest

cd ../websocket-service
docker build -t ghcr.io/your-org/todo-websocket-service:latest .
docker push ghcr.io/your-org/todo-websocket-service:latest
```

## Step 6: Deploy Application

```bash
# Deploy with Helm
cd infra/helm
helm upgrade --install todo-app ./todo-app \
  -f ./todo-app/values-oke.yaml \
  --namespace default
```

## Step 7: Verify Deployment

```bash
# Check pods
kubectl get pods

# Check services
kubectl get services

# Check Dapr components
kubectl get components

# Check ingress
kubectl get ingress

# View logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -c backend
kubectl logs -l app.kubernetes.io/name=todo-app-backend -c daprd
```

## Step 8: Access Application

Get the ingress external IP:

```bash
kubectl get ingress
```

Update your DNS to point your domain to the ingress IP, or add to `/etc/hosts` for testing:

```
<INGRESS_IP> todo-app.yourdomain.com
```

Access the application:
- Frontend: http://todo-app.yourdomain.com
- Backend API: http://todo-app.yourdomain.com/api

## Troubleshooting

### Pods not starting

```bash
# Check pod status
kubectl describe pod <pod-name>

# Check logs
kubectl logs <pod-name> -c <container-name>

# Check Dapr sidecar logs
kubectl logs <pod-name> -c daprd
```

### Dapr components not loading

```bash
# Check components
kubectl get components

# Describe component
kubectl describe component kafka-pubsub

# Check Dapr sidecar logs
kubectl logs <pod-name> -c daprd
```

### Secrets not found

```bash
# List secrets
kubectl get secrets

# Describe secret
kubectl describe secret app-secrets

# Verify secret data
kubectl get secret app-secrets -o yaml
```

### Events not flowing

```bash
# Check Kafka connectivity
kubectl exec -it <backend-pod> -c backend -- curl http://localhost:3500/v1.0/healthz

# Check Dapr pub/sub
kubectl logs <backend-pod> -c daprd | grep pubsub

# Check microservice logs
kubectl logs <notification-pod> -c notification
```

## Monitoring

### Dapr Dashboard

```bash
dapr dashboard -k
```

Access at: http://localhost:8080

### Kubernetes Dashboard

```bash
kubectl proxy
```

Access at: http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/

## Cleanup

To delete the deployment:

```bash
# Delete Helm release
helm uninstall todo-app

# Delete secrets
kubectl delete secret app-secrets database-secrets kafka-secrets

# Delete Dapr components
kubectl delete -f ../dapr-components/

# Uninstall Dapr
dapr uninstall --kubernetes
```

To delete the OKE cluster (via OCI Console or CLI):

```bash
oci ce cluster delete --cluster-id <cluster-ocid>
```

## Cost Optimization

The deployment is configured for Oracle Always Free tier:
- 2 x VM.Standard.E2.1.Micro nodes (1 OCPU, 1GB RAM each)
- Total: 2 OCPU, 2GB RAM (within 4 OCPU, 24GB RAM free tier limits)

To stay within free tier:
- Use external managed services (Neon PostgreSQL, Redpanda Cloud free tiers)
- Minimize node count and pod replicas
- Use resource limits to prevent overallocation

## Next Steps

1. Configure CI/CD pipeline (see Phase 4: User Story 2)
2. Setup monitoring and logging (see Phase 5: User Story 3)
3. Implement secrets management (see Phase 6: User Story 4)
