# Quickstart Guide: Oracle OKE Deployment

**Feature**: 001-oke-dapr-infrastructure
**Date**: 2026-02-09
**Audience**: Developers, DevOps Engineers, Hackathon Judges

## Overview

This guide provides step-by-step instructions to deploy the Todo AI Chatbot application to Oracle Cloud Infrastructure (OKE) with event-driven architecture using Dapr and Kafka/Redpanda.

**Deployment Time**: ~15 minutes (after prerequisites)
**Target Environment**: Oracle OKE Always-Free Tier (4 OCPU, 24GB RAM)

---

## Prerequisites

### Required Tools

1. **OCI CLI** (Oracle Cloud Infrastructure CLI)
   ```bash
   # Install OCI CLI
   bash -c "$(curl -L https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh)"

   # Configure OCI CLI
   oci setup config
   ```

2. **kubectl** (Kubernetes CLI)
   ```bash
   # Install kubectl
   curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
   chmod +x kubectl
   sudo mv kubectl /usr/local/bin/
   ```

3. **Helm** (Kubernetes Package Manager)
   ```bash
   # Install Helm
   curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
   ```

4. **Dapr CLI**
   ```bash
   # Install Dapr CLI
   wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash
   ```

5. **Docker** (for local image building - optional if using CI/CD)
   ```bash
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sh get-docker.sh
   ```

### Required Accounts

1. **Oracle Cloud Account** (free tier)
   - Sign up: https://www.oracle.com/cloud/free/
   - Verify email and complete setup

2. **Redpanda Cloud Account** (free tier)
   - Sign up: https://redpanda.com/try-redpanda
   - Create serverless cluster

3. **GitHub Account** (for CI/CD)
   - Repository with code
   - GitHub Actions enabled

### Required Secrets

Collect the following values before deployment:

- `COHERE_API_KEY`: From https://dashboard.cohere.com/api-keys
- `JWT_SECRET`: Generate with `openssl rand -hex 32`
- `DATABASE_URL`: Neon PostgreSQL connection string
- `KAFKA_BOOTSTRAP_URL`: Redpanda Cloud bootstrap servers
- `KAFKA_USERNAME`: Redpanda SASL username
- `KAFKA_PASSWORD`: Redpanda SASL password

---

## Step 1: Create Oracle OKE Cluster

### Option A: Using OCI Console (Recommended for First-Time)

1. **Navigate to OKE**:
   - Log in to Oracle Cloud Console
   - Menu → Developer Services → Kubernetes Clusters (OKE)

2. **Create Cluster**:
   - Click "Create Cluster"
   - Select "Quick Create"
   - Cluster Name: `todo-app-oke-cluster`
   - Kubernetes Version: Latest (1.28+)
   - Node Pool:
     - Shape: `VM.Standard.E2.1.Micro` (free tier)
     - Number of Nodes: 2
     - Node Pool Name: `todo-app-nodes`
   - Networking: Use default VCN (auto-created)
   - Click "Create Cluster"

3. **Wait for Cluster Creation** (~10 minutes)
   - Status will change from "Creating" to "Active"

### Option B: Using OCI CLI

```bash
# Set variables
export COMPARTMENT_ID="<your-compartment-ocid>"
export REGION="us-ashburn-1"

# Create VCN (if not exists)
oci network vcn create \
  --compartment-id $COMPARTMENT_ID \
  --display-name todo-app-vcn \
  --cidr-block 10.0.0.0/16

# Create OKE cluster
oci ce cluster create \
  --compartment-id $COMPARTMENT_ID \
  --name todo-app-oke-cluster \
  --kubernetes-version v1.28.2 \
  --vcn-id <vcn-ocid>

# Create node pool
oci ce node-pool create \
  --cluster-id <cluster-ocid> \
  --compartment-id $COMPARTMENT_ID \
  --name todo-app-nodes \
  --node-shape VM.Standard.E2.1.Micro \
  --size 2 \
  --kubernetes-version v1.28.2
```

### Configure kubectl Access

```bash
# Get cluster OCID
export CLUSTER_ID=$(oci ce cluster list --compartment-id $COMPARTMENT_ID --name todo-app-oke-cluster --query 'data[0].id' --raw-output)

# Generate kubeconfig
oci ce cluster create-kubeconfig \
  --cluster-id $CLUSTER_ID \
  --file ~/.kube/config \
  --region $REGION \
  --token-version 2.0.0 \
  --kube-endpoint PUBLIC_ENDPOINT

# Verify access
kubectl get nodes
# Expected: 2 nodes in Ready state
```

---

## Step 2: Install Dapr on OKE

```bash
# Initialize Dapr on Kubernetes
dapr init -k

# Verify Dapr installation
kubectl get pods -n dapr-system
# Expected: dapr-operator, dapr-sidecar-injector, dapr-sentry, dapr-placement-server

# Check Dapr version
dapr version
# Expected: Runtime version: 1.12+ (or latest)
```

---

## Step 3: Setup Redpanda Cloud

1. **Create Serverless Cluster**:
   - Log in to Redpanda Cloud Console
   - Click "Create Cluster"
   - Select "Serverless" (free tier)
   - Cluster Name: `todo-app-kafka`
   - Region: Choose closest to OKE region
   - Click "Create"

2. **Get Connection Details**:
   - Navigate to cluster → "Connect"
   - Copy Bootstrap Servers URL (e.g., `seed-abc123.cloud.redpanda.com:9092`)
   - Create SASL credentials:
     - Click "Create Credentials"
     - Username: `todo-app-user`
     - Copy username and password

3. **Create Topics** (optional - auto-created by Dapr):
   - Navigate to "Topics"
   - Create topics:
     - `task-events` (3 partitions)
     - `reminders` (1 partition)
     - `task-updates` (3 partitions)

---

## Step 4: Create Kubernetes Secrets

```bash
# Set environment variables
export COHERE_API_KEY="your-cohere-api-key"
export JWT_SECRET="your-jwt-secret"
export DATABASE_URL="postgresql://user:pass@host/db?sslmode=require"
export KAFKA_BOOTSTRAP_URL="seed-abc123.cloud.redpanda.com:9092"
export KAFKA_USERNAME="todo-app-user"
export KAFKA_PASSWORD="your-kafka-password"

# Create app secrets
kubectl create secret generic app-secrets \
  --from-literal=cohere-api-key="$COHERE_API_KEY" \
  --from-literal=jwt-secret="$JWT_SECRET" \
  --namespace=default

# Create database secrets
kubectl create secret generic database-secrets \
  --from-literal=connection-string="$DATABASE_URL" \
  --namespace=default

# Create Kafka secrets
kubectl create secret generic kafka-secrets \
  --from-literal=username="$KAFKA_USERNAME" \
  --from-literal=password="$KAFKA_PASSWORD" \
  --namespace=default

# Verify secrets
kubectl get secrets
```

---

## Step 5: Deploy Dapr Components

```bash
# Navigate to repository root
cd /path/to/ali-phase-5

# Update Kafka bootstrap URL in component YAML
sed -i "s|<redpanda-bootstrap-url>|$KAFKA_BOOTSTRAP_URL|g" infra/dapr-components/kafka-pubsub.yaml

# Deploy Dapr components
kubectl apply -f infra/dapr-components/

# Verify components
kubectl get components
# Expected: kafka-pubsub, statestore-postgresql, kubernetes-secrets

# Check component details
dapr components -k
```

---

## Step 6: Deploy Application with Helm

```bash
# Navigate to Helm chart directory
cd infra/helm/todo-app

# Update values-oke.yaml with your configuration
cat > values-oke.yaml <<EOF
global:
  environment: production
  domain: <your-domain-or-ip>

dapr:
  enabled: true

backend:
  image:
    repository: ghcr.io/<your-github-username>/todo-app-backend
    tag: latest
  replicas: 1
  resources:
    requests:
      cpu: 500m
      memory: 512Mi
    limits:
      cpu: 1000m
      memory: 1Gi

frontend:
  image:
    repository: ghcr.io/<your-github-username>/todo-app-frontend
    tag: latest
  replicas: 1
  resources:
    requests:
      cpu: 200m
      memory: 256Mi
    limits:
      cpu: 400m
      memory: 512Mi

microservices:
  notification:
    image:
      repository: ghcr.io/<your-github-username>/notification-service
      tag: latest
    replicas: 1
  recurring:
    image:
      repository: ghcr.io/<your-github-username>/recurring-task-service
      tag: latest
    replicas: 1
  audit:
    image:
      repository: ghcr.io/<your-github-username>/audit-service
      tag: latest
    replicas: 1
  websocket:
    image:
      repository: ghcr.io/<your-github-username>/websocket-service
      tag: latest
    replicas: 1
EOF

# Install/upgrade Helm release
helm upgrade --install todo-app . \
  --values values-oke.yaml \
  --namespace default \
  --create-namespace \
  --wait \
  --timeout 10m

# Verify deployment
kubectl get pods
# Expected: All pods in Running state with 2/2 containers (app + daprd sidecar)

# Check pod details
kubectl describe pod <pod-name>
```

---

## Step 7: Verify Deployment

### Check Pod Status

```bash
# Get all pods
kubectl get pods -o wide

# Check specific service
kubectl get pods -l app=backend-service

# View pod logs (application container)
kubectl logs <pod-name> -c backend-service

# View Dapr sidecar logs
kubectl logs <pod-name> -c daprd

# Check events
kubectl get events --sort-by='.lastTimestamp'
```

### Test Health Endpoints

```bash
# Port-forward to backend service
kubectl port-forward svc/backend-service 8000:8000

# Test health endpoint
curl http://localhost:8000/health
# Expected: {"status": "healthy", "timestamp": "..."}

# Test readiness endpoint
curl http://localhost:8000/ready
# Expected: {"status": "ready", "database": "connected", "dapr": "connected"}
```

### Verify Dapr Components

```bash
# Check Dapr components
kubectl get components

# Describe component
kubectl describe component kafka-pubsub

# Check Dapr dashboard (optional)
dapr dashboard -k
# Opens browser at http://localhost:8080
```

---

## Step 8: Access Application

### Option A: LoadBalancer (Recommended)

```bash
# Get LoadBalancer IP
kubectl get svc frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}'

# Access application
open http://<loadbalancer-ip>
```

### Option B: Port Forwarding (Development)

```bash
# Forward frontend port
kubectl port-forward svc/frontend 3000:3000

# Access application
open http://localhost:3000
```

### Option C: Ingress (Production)

```bash
# Install NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Apply Ingress resource
kubectl apply -f infra/k8s/ingress.yaml

# Get Ingress IP
kubectl get ingress
```

---

## Demo Script for Judges

### Preparation (Before Demo)

1. **Ensure all pods are running**:
   ```bash
   kubectl get pods
   ```

2. **Open multiple terminal windows**:
   - Terminal 1: Application logs
   - Terminal 2: Dapr logs
   - Terminal 3: kubectl commands
   - Terminal 4: Redpanda dashboard (optional)

3. **Open browser tabs**:
   - Tab 1: Application UI
   - Tab 2: Dapr Dashboard
   - Tab 3: Redpanda Cloud Console

### Demo Flow (10 minutes)

#### Part 1: Application Functionality (3 minutes)

1. **Show Login/Signup**:
   - Navigate to application URL
   - Create new account or login
   - Explain JWT-based authentication

2. **Show AI Chatbot**:
   - Type: "Add task buy milk with high priority"
   - Show AI understanding and task creation
   - Type: "Show my tasks"
   - Show AI listing tasks

3. **Show Advanced Features**:
   - Create task with due date and reminder
   - Add tags and priority
   - Show search and filter functionality

#### Part 2: Event-Driven Architecture (4 minutes)

1. **Show Event Publishing**:
   ```bash
   # Terminal 1: Watch backend logs
   kubectl logs -f deployment/backend-service -c backend-service

   # Create task via UI
   # Show log: "Publishing task.created event to Kafka"
   ```

2. **Show Kafka Topics**:
   - Open Redpanda Cloud Console
   - Navigate to Topics → task-events
   - Show message count increasing
   - Click on message to view payload

3. **Show Event Consumption**:
   ```bash
   # Terminal 2: Watch audit service logs
   kubectl logs -f deployment/audit-service -c audit-service

   # Show log: "Received task.created event, logging to audit"
   ```

4. **Show Reminder Scheduling**:
   ```bash
   # Create task with reminder via UI

   # Terminal 3: Check Dapr Jobs
   curl http://localhost:3500/v1.0-alpha1/jobs

   # Show scheduled job for reminder
   ```

#### Part 3: Cloud-Native Infrastructure (3 minutes)

1. **Show Kubernetes Deployment**:
   ```bash
   # Show all pods with Dapr sidecars
   kubectl get pods -o wide

   # Explain: Each pod has 2 containers (app + daprd)
   ```

2. **Show Dapr Components**:
   ```bash
   # Show Dapr components
   kubectl get components

   # Explain: Pub/Sub, State Store, Secrets abstraction
   ```

3. **Show Dapr Dashboard**:
   ```bash
   dapr dashboard -k
   ```
   - Navigate to Applications → Show all services
   - Navigate to Components → Show kafka-pubsub, statestore-postgresql
   - Navigate to Metrics → Show event throughput

4. **Show Resource Usage**:
   ```bash
   # Show resource consumption
   kubectl top nodes
   kubectl top pods

   # Explain: Running within 4 OCPU / 24GB free tier
   ```

5. **Demonstrate Portability** (Wow Factor):
   ```bash
   # Show Dapr component YAML
   cat infra/dapr-components/kafka-pubsub.yaml

   # Explain: "To swap Kafka for Redis Pub/Sub, we just change this YAML
   # from 'pubsub.kafka' to 'pubsub.redis' - zero code changes!"
   ```

### Key Talking Points

1. **Event-Driven Architecture**:
   - "All task operations publish events to Kafka via Dapr Pub/Sub"
   - "Services are completely decoupled - they communicate only through events"
   - "Events are idempotent - duplicate processing is prevented"

2. **Dapr Abstraction**:
   - "Dapr provides portable abstractions - we can swap Kafka for Redis, PostgreSQL for MongoDB, all via YAML configuration"
   - "Zero vendor lock-in - same code runs on any cloud or on-premises"

3. **Production-Grade**:
   - "Automated CI/CD pipeline with GitHub Actions"
   - "Health checks and readiness probes for zero-downtime deployments"
   - "Structured logging and monitoring with Dapr Dashboard"
   - "Secure secrets management via Dapr Secrets building block"

4. **Oracle OKE**:
   - "Running on Oracle Cloud's Always-Free tier - 4 OCPU, 24GB RAM"
   - "Kubernetes-native deployment with Helm charts"
   - "Horizontal scaling ready - can add more replicas as needed"

---

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name>

# Common issues:
# - ImagePullBackOff: Check image repository and credentials
# - CrashLoopBackOff: Check application logs
# - Pending: Check resource availability

# Check events
kubectl get events --sort-by='.lastTimestamp'
```

### Dapr Sidecar Not Injecting

```bash
# Verify Dapr is installed
kubectl get pods -n dapr-system

# Check deployment annotations
kubectl get deployment <deployment-name> -o yaml | grep dapr.io

# Restart deployment
kubectl rollout restart deployment/<deployment-name>
```

### Events Not Publishing

```bash
# Check Dapr component status
kubectl describe component kafka-pubsub

# Check Kafka connectivity
kubectl exec -it <backend-pod> -c daprd -- curl http://localhost:3500/v1.0/metadata

# Check Kafka secrets
kubectl get secret kafka-secrets -o yaml
```

### Database Connection Failed

```bash
# Check database secret
kubectl get secret database-secrets -o jsonpath='{.data.connection-string}' | base64 -d

# Test connection from pod
kubectl exec -it <backend-pod> -c backend-service -- python -c "import psycopg2; conn = psycopg2.connect('$DATABASE_URL'); print('Connected')"
```

---

## Cleanup

### Delete Application

```bash
# Uninstall Helm release
helm uninstall todo-app

# Delete Dapr components
kubectl delete -f infra/dapr-components/

# Delete secrets
kubectl delete secret app-secrets database-secrets kafka-secrets
```

### Delete OKE Cluster

```bash
# Using OCI Console:
# Navigate to OKE → Clusters → Select cluster → Delete

# Using OCI CLI:
oci ce cluster delete --cluster-id $CLUSTER_ID --force
```

### Delete Redpanda Cluster

```bash
# Navigate to Redpanda Cloud Console
# Select cluster → Settings → Delete Cluster
```

---

## Next Steps

1. **Setup CI/CD Pipeline**: Configure GitHub Actions for automated deployments
2. **Add Monitoring**: Deploy Prometheus and Grafana for advanced observability
3. **Enable Auto-Scaling**: Configure Horizontal Pod Autoscaler (HPA)
4. **Add Custom Domain**: Configure DNS and TLS certificates
5. **Implement Backup**: Setup database backup and disaster recovery

---

## Support

- **Documentation**: See `specs/001-oke-dapr-infrastructure/` for detailed specifications
- **Issues**: Report issues on GitHub repository
- **Dapr Docs**: https://docs.dapr.io/
- **Oracle OKE Docs**: https://docs.oracle.com/en-us/iaas/Content/ContEng/home.htm
- **Redpanda Docs**: https://docs.redpanda.com/
