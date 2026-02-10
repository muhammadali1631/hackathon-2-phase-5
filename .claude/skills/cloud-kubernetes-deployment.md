# Cloud Kubernetes Deployment Skill

A comprehensive guide for deploying the task management system to cloud Kubernetes platforms (Azure AKS, Google GKE, Oracle OKE) with Dapr integration, Helm charts, and production-ready configurations.

## Purpose

Enable production deployment of the task management system to major cloud Kubernetes platforms with Dapr building blocks, automated scaling, monitoring, and secure ingress configuration.

## Supported Platforms

1. **Azure AKS (Azure Kubernetes Service)** - Enterprise-grade Kubernetes with Azure integration
2. **Google GKE (Google Kubernetes Engine)** - Google Cloud's managed Kubernetes with autopilot mode
3. **Oracle OKE (Oracle Kubernetes Engine)** - **Recommended for development** - Always Free Tier available

---

## Platform Comparison

| Feature | Azure AKS | Google GKE | Oracle OKE (Free Tier) |
|---------|-----------|------------|------------------------|
| Free Tier | No | $300 credit | **Always Free** |
| Control Plane Cost | Free | Free | Free |
| Node Cost | Pay per VM | Pay per VM | 2 VMs free forever |
| Dapr Support | Excellent | Excellent | Excellent |
| Load Balancer | Azure LB | GCP LB | OCI LB (1 free) |
| Storage | Azure Disk | GCP PD | OCI Block (100GB free) |
| Best For | Azure ecosystem | GCP ecosystem | **Cost-free dev/test** |

---

## Prerequisites

### Common Requirements
- `kubectl` CLI installed
- `helm` CLI installed (v3+)
- `dapr` CLI installed
- Docker installed (for building images)
- Git repository with Helm charts

### Platform-Specific CLIs

#### Azure AKS
```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Login to Azure
az login

# Set subscription
az account set --subscription "Your-Subscription-Name"
```

#### Google GKE
```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Initialize and login
gcloud init
gcloud auth login

# Set project
gcloud config set project YOUR_PROJECT_ID
```

#### Oracle OKE
```bash
# Install OCI CLI
bash -c "$(curl -L https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh)"

# Configure OCI CLI
oci setup config

# Set region
oci setup repair-file-permissions --file ~/.oci/config
```

---

## Step 1: Create Kubernetes Cluster

### Option A: Azure AKS

```bash
# Set variables
RESOURCE_GROUP="task-management-rg"
CLUSTER_NAME="task-management-aks"
LOCATION="eastus"
NODE_COUNT=3
NODE_SIZE="Standard_D2s_v3"

# Create resource group
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

# Create AKS cluster
az aks create \
  --resource-group $RESOURCE_GROUP \
  --name $CLUSTER_NAME \
  --node-count $NODE_COUNT \
  --node-vm-size $NODE_SIZE \
  --enable-managed-identity \
  --enable-addons monitoring \
  --generate-ssh-keys \
  --network-plugin azure \
  --network-policy azure

# Get credentials
az aks get-credentials \
  --resource-group $RESOURCE_GROUP \
  --name $CLUSTER_NAME

# Verify connection
kubectl get nodes
```

### Option B: Google GKE

```bash
# Set variables
PROJECT_ID="your-project-id"
CLUSTER_NAME="task-management-gke"
REGION="us-central1"
NODE_COUNT=3
MACHINE_TYPE="e2-standard-2"

# Create GKE cluster
gcloud container clusters create $CLUSTER_NAME \
  --region $REGION \
  --num-nodes $NODE_COUNT \
  --machine-type $MACHINE_TYPE \
  --enable-autoscaling \
  --min-nodes 1 \
  --max-nodes 5 \
  --enable-autorepair \
  --enable-autoupgrade \
  --enable-ip-alias \
  --network "default" \
  --subnetwork "default" \
  --enable-stackdriver-kubernetes

# Get credentials
gcloud container clusters get-credentials $CLUSTER_NAME \
  --region $REGION \
  --project $PROJECT_ID

# Verify connection
kubectl get nodes
```

### Option C: Oracle OKE (Always Free Tier) - **Recommended**

```bash
# Set variables
COMPARTMENT_ID="ocid1.compartment.oc1..your-compartment-id"
CLUSTER_NAME="task-management-oke"
REGION="us-ashburn-1"
KUBERNETES_VERSION="v1.28.2"

# Create VCN (Virtual Cloud Network)
oci network vcn create \
  --compartment-id $COMPARTMENT_ID \
  --display-name "task-management-vcn" \
  --cidr-block "10.0.0.0/16" \
  --dns-label "taskmgmt"

# Get VCN OCID
VCN_ID=$(oci network vcn list \
  --compartment-id $COMPARTMENT_ID \
  --display-name "task-management-vcn" \
  --query 'data[0].id' \
  --raw-output)

# Create subnets (simplified - use OCI Console for production)
# ... subnet creation commands ...

# Create OKE cluster (Free Tier: 2 nodes, VM.Standard.E2.1.Micro)
oci ce cluster create \
  --compartment-id $COMPARTMENT_ID \
  --name $CLUSTER_NAME \
  --vcn-id $VCN_ID \
  --kubernetes-version $KUBERNETES_VERSION \
  --service-lb-subnet-ids '["subnet-ocid"]' \
  --wait-for-state SUCCEEDED

# Get cluster OCID
CLUSTER_ID=$(oci ce cluster list \
  --compartment-id $COMPARTMENT_ID \
  --name $CLUSTER_NAME \
  --query 'data[0].id' \
  --raw-output)

# Create node pool (Always Free: 2 x VM.Standard.E2.1.Micro)
oci ce node-pool create \
  --cluster-id $CLUSTER_ID \
  --compartment-id $COMPARTMENT_ID \
  --name "task-management-pool" \
  --node-shape "VM.Standard.E2.1.Micro" \
  --node-image-id "ocid1.image.oc1..oracle-linux-8" \
  --size 2 \
  --kubernetes-version $KUBERNETES_VERSION \
  --wait-for-state SUCCEEDED

# Get kubeconfig
oci ce cluster create-kubeconfig \
  --cluster-id $CLUSTER_ID \
  --file ~/.kube/config \
  --region $REGION \
  --token-version 2.0.0

# Verify connection
kubectl get nodes
```

**Oracle OKE Free Tier Limits:**
- 2 compute instances (VM.Standard.E2.1.Micro: 1 OCPU, 1GB RAM each)
- 1 load balancer (10 Mbps)
- 100 GB block storage
- Always free - no time limit

---

## Step 2: Install Dapr on Cluster

### Initialize Dapr

```bash
# Install Dapr on Kubernetes cluster
dapr init -k

# Verify Dapr installation
dapr status -k

# Expected output:
#   NAME                   NAMESPACE    HEALTHY  STATUS   REPLICAS  VERSION  AGE  CREATED
#   dapr-sidecar-injector  dapr-system  True     Running  1         1.12.0   1m   2024-02-10 10:00:00
#   dapr-sentry            dapr-system  True     Running  1         1.12.0   1m   2024-02-10 10:00:00
#   dapr-operator          dapr-system  True     Running  1         1.12.0   1m   2024-02-10 10:00:00
#   dapr-placement         dapr-system  True     Running  1         1.12.0   1m   2024-02-10 10:00:00

# Check Dapr pods
kubectl get pods -n dapr-system
```

### Configure Dapr (Optional)

```bash
# Apply Dapr configuration
kubectl apply -f - <<EOF
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
  namespace: default
spec:
  tracing:
    samplingRate: "1"
    zipkin:
      endpointAddress: "http://zipkin.default.svc.cluster.local:9411/api/v2/spans"
  metric:
    enabled: true
  mtls:
    enabled: true
    workloadCertTTL: "24h"
    allowedClockSkew: "15m"
EOF
```

---

## Step 3: Deploy Helm Chart with Dapr Annotations

### Prepare Helm Chart

**Directory Structure:**
```
helm/
├── Chart.yaml
├── values.yaml
├── values-dev.yaml
├── values-prod.yaml
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    ├── ingress.yaml
    ├── configmap.yaml
    └── secrets.yaml
```

### Chart.yaml

```yaml
apiVersion: v2
name: task-management
description: Task Management System with Dapr
type: application
version: 1.0.0
appVersion: "1.0.0"
keywords:
  - task-management
  - dapr
  - microservices
maintainers:
  - name: Your Team
    email: team@example.com
```

### values.yaml

```yaml
# Default values for task-management
replicaCount: 3

image:
  repository: your-registry/task-service
  pullPolicy: IfNotPresent
  tag: "latest"

service:
  type: ClusterIP
  port: 80
  targetPort: 3000

ingress:
  enabled: true
  className: "nginx"
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
  hosts:
    - host: tasks.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: tasks-tls
      hosts:
        - tasks.example.com

# Dapr configuration
dapr:
  enabled: true
  appId: "task-service"
  appPort: 3000
  config: "dapr-config"
  logLevel: "info"
  enableMetrics: true
  metricsPort: 9090

# Environment variables
env:
  - name: NODE_ENV
    value: "production"
  - name: DAPR_HTTP_PORT
    value: "3500"
  - name: DAPR_GRPC_PORT
    value: "50001"

# Resources
resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 250m
    memory: 256Mi

# Autoscaling
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

# Health checks
livenessProbe:
  httpGet:
    path: /health
    port: 3000
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /ready
    port: 3000
  initialDelaySeconds: 10
  periodSeconds: 5
```

### templates/deployment.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "task-management.fullname" . }}
  labels:
    {{- include "task-management.labels" . | nindent 4 }}
spec:
  {{- if not .Values.autoscaling.enabled }}
  replicas: {{ .Values.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "task-management.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      annotations:
        {{- if .Values.dapr.enabled }}
        dapr.io/enabled: "true"
        dapr.io/app-id: {{ .Values.dapr.appId | quote }}
        dapr.io/app-port: {{ .Values.dapr.appPort | quote }}
        dapr.io/config: {{ .Values.dapr.config | quote }}
        dapr.io/log-level: {{ .Values.dapr.logLevel | quote }}
        dapr.io/enable-metrics: {{ .Values.dapr.enableMetrics | quote }}
        dapr.io/metrics-port: {{ .Values.dapr.metricsPort | quote }}
        {{- end }}
      labels:
        {{- include "task-management.selectorLabels" . | nindent 8 }}
    spec:
      containers:
      - name: {{ .Chart.Name }}
        image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
        imagePullPolicy: {{ .Values.image.pullPolicy }}
        ports:
        - name: http
          containerPort: {{ .Values.service.targetPort }}
          protocol: TCP
        env:
        {{- toYaml .Values.env | nindent 8 }}
        livenessProbe:
          {{- toYaml .Values.livenessProbe | nindent 10 }}
        readinessProbe:
          {{- toYaml .Values.readinessProbe | nindent 10 }}
        resources:
          {{- toYaml .Values.resources | nindent 10 }}
```

### Deploy with Helm

```bash
# Create namespace
kubectl create namespace task-management

# Add Helm repository (if using external charts)
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update

# Install dependencies (PostgreSQL, Redis, Kafka)
helm install postgres bitnami/postgresql \
  --namespace task-management \
  --set auth.postgresPassword=secretpassword \
  --set primary.persistence.size=10Gi

helm install redis bitnami/redis \
  --namespace task-management \
  --set auth.password=secretpassword \
  --set master.persistence.size=5Gi

helm install kafka bitnami/kafka \
  --namespace task-management \
  --set persistence.size=10Gi

# Build and push Docker image
docker build -t your-registry/task-service:1.0.0 .
docker push your-registry/task-service:1.0.0

# Install application with Helm
helm install task-management ./helm \
  --namespace task-management \
  --values ./helm/values-prod.yaml \
  --set image.tag=1.0.0

# Verify deployment
kubectl get pods -n task-management
kubectl get svc -n task-management

# Check Dapr sidecar injection
kubectl describe pod -n task-management -l app=task-management | grep dapr
```

### Upgrade Deployment

```bash
# Upgrade with new image version
helm upgrade task-management ./helm \
  --namespace task-management \
  --values ./helm/values-prod.yaml \
  --set image.tag=1.1.0 \
  --reuse-values

# Rollback if needed
helm rollback task-management 1 --namespace task-management
```

---

## Step 4: Apply Dapr Components

### Create Kubernetes Secrets

```bash
# Create secrets for Kafka
kubectl create secret generic kafka-credentials \
  --namespace task-management \
  --from-literal=username=kafka-user \
  --from-literal=password=kafka-password

# Create secrets for PostgreSQL
kubectl create secret generic postgres-credentials \
  --namespace task-management \
  --from-literal=connectionString="host=postgres-postgresql.task-management.svc.cluster.local user=postgres password=secretpassword port=5432 dbname=dapr_state sslmode=disable"

# Create secrets for application
kubectl create secret generic app-secrets \
  --namespace task-management \
  --from-literal=COHERE_API_KEY=your-cohere-api-key \
  --from-literal=JWT_SECRET=your-jwt-secret
```

### Apply Dapr Components

```bash
# Apply all components
kubectl apply -f components/ -n task-management

# Verify components
dapr components -k -n task-management

# Expected output:
#   NAME            TYPE                     VERSION  SCOPES
#   kafka-pubsub    pubsub.kafka            v1       task-service
#   statestore      state.postgresql        v1       task-service
#   kubernetes-secrets secretstores.kubernetes v1    task-service
```

### Apply Subscriptions

```bash
# Apply subscriptions
kubectl apply -f subscriptions/ -n task-management

# Verify subscriptions
kubectl get subscriptions -n task-management
```

---

## Step 5: Set Up Ingress + Domain

### Install Ingress Controller

#### NGINX Ingress Controller

```bash
# Install NGINX Ingress Controller
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update

helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.type=LoadBalancer

# Get external IP
kubectl get svc -n ingress-nginx ingress-nginx-controller

# Wait for EXTERNAL-IP to be assigned
kubectl wait --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=120s
```

### Install Cert-Manager (for TLS)

```bash
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Verify installation
kubectl get pods -n cert-manager

# Create ClusterIssuer for Let's Encrypt
kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: your-email@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
EOF
```

### Configure DNS

#### Get Load Balancer IP

```bash
# Get external IP of ingress controller
EXTERNAL_IP=$(kubectl get svc -n ingress-nginx ingress-nginx-controller \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

echo "External IP: $EXTERNAL_IP"
```

#### Configure DNS Records

**Option 1: Cloud Provider DNS**

**Azure DNS:**
```bash
# Create DNS zone
az network dns zone create \
  --resource-group $RESOURCE_GROUP \
  --name example.com

# Create A record
az network dns record-set a add-record \
  --resource-group $RESOURCE_GROUP \
  --zone-name example.com \
  --record-set-name tasks \
  --ipv4-address $EXTERNAL_IP
```

**Google Cloud DNS:**
```bash
# Create DNS zone
gcloud dns managed-zones create task-management-zone \
  --dns-name=example.com \
  --description="Task Management DNS Zone"

# Create A record
gcloud dns record-sets create tasks.example.com \
  --zone=task-management-zone \
  --type=A \
  --ttl=300 \
  --rrdatas=$EXTERNAL_IP
```

**Oracle OCI DNS:**
```bash
# Create DNS zone
oci dns zone create \
  --compartment-id $COMPARTMENT_ID \
  --name example.com \
  --zone-type PRIMARY

# Create A record
oci dns record domain patch \
  --zone-name-or-id example.com \
  --domain tasks.example.com \
  --items '[{"domain":"tasks.example.com","rdata":"'$EXTERNAL_IP'","rtype":"A","ttl":300}]'
```

**Option 2: External DNS Provider (Cloudflare, Namecheap, etc.)**

Add an A record pointing to the external IP:
- **Name:** tasks
- **Type:** A
- **Value:** [EXTERNAL_IP]
- **TTL:** 300

### Apply Ingress Resource

```bash
# Ingress is already defined in Helm chart
# Verify ingress
kubectl get ingress -n task-management

# Check ingress details
kubectl describe ingress task-management -n task-management

# Test TLS certificate (after DNS propagation)
curl -I https://tasks.example.com
```

### Verify TLS Certificate

```bash
# Check certificate status
kubectl get certificate -n task-management

# Describe certificate
kubectl describe certificate tasks-tls -n task-management

# Check certificate secret
kubectl get secret tasks-tls -n task-management -o yaml
```

---

## Complete Deployment Script

### deploy.sh

```bash
#!/bin/bash
set -e

# Configuration
NAMESPACE="task-management"
HELM_RELEASE="task-management"
IMAGE_TAG="1.0.0"
DOMAIN="tasks.example.com"

echo "🚀 Starting deployment to Kubernetes..."

# Step 1: Create namespace
echo "📦 Creating namespace..."
kubectl create namespace $NAMESPACE --dry-run=client -o yaml | kubectl apply -f -

# Step 2: Install Dapr
echo "🔧 Installing Dapr..."
dapr init -k
dapr status -k

# Step 3: Create secrets
echo "🔐 Creating secrets..."
kubectl create secret generic kafka-credentials \
  --namespace $NAMESPACE \
  --from-literal=username=$KAFKA_USERNAME \
  --from-literal=password=$KAFKA_PASSWORD \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl create secret generic postgres-credentials \
  --namespace $NAMESPACE \
  --from-literal=connectionString="$POSTGRES_CONNECTION_STRING" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl create secret generic app-secrets \
  --namespace $NAMESPACE \
  --from-literal=COHERE_API_KEY=$COHERE_API_KEY \
  --from-literal=JWT_SECRET=$JWT_SECRET \
  --dry-run=client -o yaml | kubectl apply -f -

# Step 4: Apply Dapr components
echo "🔌 Applying Dapr components..."
kubectl apply -f components/ -n $NAMESPACE
kubectl apply -f subscriptions/ -n $NAMESPACE

# Step 5: Install dependencies
echo "📚 Installing dependencies..."
helm install postgres bitnami/postgresql \
  --namespace $NAMESPACE \
  --set auth.postgresPassword=$POSTGRES_PASSWORD \
  --wait || echo "PostgreSQL already installed"

helm install redis bitnami/redis \
  --namespace $NAMESPACE \
  --set auth.password=$REDIS_PASSWORD \
  --wait || echo "Redis already installed"

helm install kafka bitnami/kafka \
  --namespace $NAMESPACE \
  --wait || echo "Kafka already installed"

# Step 6: Build and push image
echo "🐳 Building and pushing Docker image..."
docker build -t $IMAGE_REGISTRY/task-service:$IMAGE_TAG .
docker push $IMAGE_REGISTRY/task-service:$IMAGE_TAG

# Step 7: Deploy application
echo "🚢 Deploying application..."
helm upgrade --install $HELM_RELEASE ./helm \
  --namespace $NAMESPACE \
  --values ./helm/values-prod.yaml \
  --set image.tag=$IMAGE_TAG \
  --set ingress.hosts[0].host=$DOMAIN \
  --set ingress.tls[0].hosts[0]=$DOMAIN \
  --wait

# Step 8: Verify deployment
echo "✅ Verifying deployment..."
kubectl get pods -n $NAMESPACE
kubectl get svc -n $NAMESPACE
kubectl get ingress -n $NAMESPACE

echo "🎉 Deployment complete!"
echo "🌐 Application URL: https://$DOMAIN"
```

---

## Monitoring & Observability

### Install Prometheus & Grafana

```bash
# Add Prometheus Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus + Grafana
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set grafana.adminPassword=admin

# Port-forward Grafana
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80

# Access Grafana at http://localhost:3000
# Username: admin, Password: admin
```

### Dapr Dashboard

```bash
# Install Dapr dashboard
dapr dashboard -k -p 8080

# Access dashboard at http://localhost:8080
```

---

## Troubleshooting

### Check Pod Status

```bash
# Get pod status
kubectl get pods -n task-management

# Describe pod
kubectl describe pod <pod-name> -n task-management

# Check logs (application container)
kubectl logs <pod-name> -n task-management -c task-management

# Check logs (Dapr sidecar)
kubectl logs <pod-name> -n task-management -c daprd
```

### Check Dapr Components

```bash
# List components
dapr components -k -n task-management

# Check component logs
kubectl logs -n dapr-system -l app=dapr-operator
```

### Debug Ingress

```bash
# Check ingress
kubectl get ingress -n task-management
kubectl describe ingress task-management -n task-management

# Check ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/component=controller
```

### Common Issues

**Issue: Pods not starting**
```bash
# Check events
kubectl get events -n task-management --sort-by='.lastTimestamp'

# Check resource limits
kubectl top pods -n task-management
```

**Issue: Dapr sidecar not injected**
```bash
# Verify Dapr annotations
kubectl get pod <pod-name> -n task-management -o yaml | grep dapr

# Restart deployment
kubectl rollout restart deployment task-management -n task-management
```

**Issue: TLS certificate not issued**
```bash
# Check certificate status
kubectl describe certificate tasks-tls -n task-management

# Check cert-manager logs
kubectl logs -n cert-manager -l app=cert-manager
```

---

## Cost Optimization

### Oracle OKE Free Tier (Recommended for Dev/Test)

**Always Free Resources:**
- 2 x VM.Standard.E2.1.Micro (1 OCPU, 1GB RAM each)
- 1 x Load Balancer (10 Mbps)
- 100 GB Block Storage
- 10 GB Object Storage

**Deployment Strategy:**
- Use 1 node for control plane components (Dapr, Ingress)
- Use 1 node for application workloads
- Set resource limits to fit within 1GB RAM per node
- Use external managed services (Kafka, PostgreSQL) if needed

### Azure/GKE Cost Optimization

- Use spot/preemptible instances for non-production
- Enable cluster autoscaling
- Set appropriate resource requests/limits
- Use horizontal pod autoscaling
- Schedule non-critical workloads during off-peak hours

---

## Security Best Practices

1. **Enable RBAC** - Use Kubernetes RBAC for access control
2. **Network Policies** - Restrict pod-to-pod communication
3. **Pod Security Standards** - Enforce pod security policies
4. **Secrets Management** - Use external secret stores (Vault, Azure Key Vault)
5. **Image Scanning** - Scan container images for vulnerabilities
6. **mTLS** - Enable Dapr mTLS for service-to-service communication
7. **Ingress TLS** - Use Let's Encrypt for HTTPS
8. **Regular Updates** - Keep Kubernetes and Dapr up to date

---

## Next Steps

1. Set up CI/CD pipeline (GitHub Actions, GitLab CI, Azure DevOps)
2. Configure monitoring and alerting
3. Implement backup and disaster recovery
4. Set up multi-region deployment for high availability
5. Configure auto-scaling based on metrics
6. Implement blue-green or canary deployments
