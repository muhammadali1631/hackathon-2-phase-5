# Dapr Component YAMLs Skill

A comprehensive collection of Dapr component YAML configurations for the task management system, including Pub/Sub, State Store, Scheduler/Jobs, Secrets, and Bindings.

## Purpose

Provide production-ready Dapr component configurations for all building blocks used in the task management system, with examples for both development and production environments.

## Component Overview

1. **Pub/Sub (Kafka)** - Event publishing and subscription
2. **State Store (PostgreSQL/Redis)** - Conversation history and task caching
3. **Scheduler/Jobs** - Exact-time reminders and recurring tasks
4. **Secret Stores (Kubernetes)** - Secure credential management
5. **Bindings (HTTP)** - External notification services

---

## 1. Pub/Sub - Kafka Component

### Development Configuration

```yaml
# components/kafka-pubsub.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: default
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  # Kafka broker addresses
  - name: brokers
    value: "localhost:9092"

  # Consumer group for this application
  - name: consumerGroup
    value: "task-management-group"

  # Client identifier
  - name: clientId
    value: "task-service"

  # Authentication (optional for development)
  - name: authType
    value: "none"

  # Message configuration
  - name: maxMessageBytes
    value: "1048576"  # 1MB max message size

  # Kafka version
  - name: version
    value: "2.8.0"

  # Consumer configuration
  - name: consumeRetryInterval
    value: "200ms"
  - name: consumeRetryEnabled
    value: "true"

  # Initial offset for new consumers
  - name: initialOffset
    value: "newest"  # or "oldest"
```

### Production Configuration (with SASL/SCRAM)

```yaml
# components/kafka-pubsub-prod.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kafka-pubsub
  namespace: production
spec:
  type: pubsub.kafka
  version: v1
  metadata:
  # Production Kafka brokers
  - name: brokers
    value: "kafka-1.prod.example.com:9093,kafka-2.prod.example.com:9093,kafka-3.prod.example.com:9093"

  # Consumer group
  - name: consumerGroup
    value: "task-management-prod-group"

  # Client ID
  - name: clientId
    value: "task-service-prod"

  # SASL/SCRAM Authentication
  - name: authType
    value: "password"
  - name: saslUsername
    secretKeyRef:
      name: kafka-credentials
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-credentials
      key: password
  - name: saslMechanism
    value: "SCRAM-SHA-512"

  # TLS Configuration
  - name: skipVerify
    value: "false"
  - name: caCert
    secretKeyRef:
      name: kafka-tls
      key: ca.crt

  # Message configuration
  - name: maxMessageBytes
    value: "1048576"

  # Compression
  - name: compressionType
    value: "snappy"  # or "gzip", "lz4", "zstd"

  # Consumer configuration
  - name: consumeRetryInterval
    value: "200ms"
  - name: consumeRetryEnabled
    value: "true"
  - name: sessionTimeout
    value: "10s"
  - name: heartbeatInterval
    value: "3s"

  # Producer configuration
  - name: acks
    value: "all"  # Wait for all replicas
  - name: idempotent
    value: "true"

  # Kafka version
  - name: version
    value: "3.4.0"
auth:
  secretStore: kubernetes-secrets
```

### Topic Subscriptions

```yaml
# subscriptions/task-events-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: task-events-subscription
  namespace: default
spec:
  pubsubname: kafka-pubsub
  topic: task-events
  route: /api/events/handlers/task-events
  metadata:
    rawPayload: "false"
  scopes:
  - task-service
  - analytics-service
  - audit-service
```

```yaml
# subscriptions/reminders-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: reminders-subscription
  namespace: default
spec:
  pubsubname: kafka-pubsub
  topic: reminders
  route: /api/events/handlers/reminders
  metadata:
    rawPayload: "false"
  scopes:
  - notification-service
```

```yaml
# subscriptions/task-updates-subscription.yaml
apiVersion: dapr.io/v1alpha1
kind: Subscription
metadata:
  name: task-updates-subscription
  namespace: default
spec:
  pubsubname: kafka-pubsub
  topic: task-updates
  route: /api/events/handlers/task-updates
  metadata:
    rawPayload: "false"
  scopes:
  - websocket-service
  - mobile-push-service
```

---

## 2. State Store Components

### Option A: PostgreSQL State Store

#### Development Configuration

```yaml
# components/postgresql-statestore.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: default
spec:
  type: state.postgresql
  version: v1
  metadata:
  # Connection string
  - name: connectionString
    value: "host=localhost user=postgres password=postgres port=5432 dbname=dapr_state sslmode=disable"

  # Table name for state storage
  - name: tableName
    value: "state"

  # Metadata table name
  - name: metadataTableName
    value: "dapr_metadata"

  # Timeout for database operations
  - name: timeout
    value: "20s"

  # Connection pool settings
  - name: maxConns
    value: "10"
  - name: connectionMaxIdleTime
    value: "5m"

  # Cleanup interval for expired items
  - name: cleanupIntervalInSeconds
    value: "3600"  # 1 hour
```

#### Production Configuration

```yaml
# components/postgresql-statestore-prod.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: production
spec:
  type: state.postgresql
  version: v1
  metadata:
  # Connection string from secret
  - name: connectionString
    secretKeyRef:
      name: postgres-credentials
      key: connectionString

  # Table configuration
  - name: tableName
    value: "state"
  - name: metadataTableName
    value: "dapr_metadata"

  # Timeout
  - name: timeout
    value: "30s"

  # Connection pool (production settings)
  - name: maxConns
    value: "50"
  - name: minConns
    value: "10"
  - name: connectionMaxIdleTime
    value: "10m"
  - name: connectionMaxLifetime
    value: "1h"

  # Cleanup
  - name: cleanupIntervalInSeconds
    value: "1800"  # 30 minutes

  # Performance tuning
  - name: actorStateStore
    value: "true"
auth:
  secretStore: kubernetes-secrets
```

### Option B: Redis State Store

#### Development Configuration

```yaml
# components/redis-statestore.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: default
spec:
  type: state.redis
  version: v1
  metadata:
  # Redis host
  - name: redisHost
    value: "localhost:6379"

  # Redis password (optional for dev)
  - name: redisPassword
    value: ""

  # Database number
  - name: redisDB
    value: "0"

  # Connection settings
  - name: enableTLS
    value: "false"
  - name: dialTimeout
    value: "5s"
  - name: readTimeout
    value: "3s"
  - name: writeTimeout
    value: "3s"

  # Pool settings
  - name: poolSize
    value: "10"
  - name: minIdleConns
    value: "2"

  # Retry settings
  - name: maxRetries
    value: "3"
  - name: maxRetryBackoff
    value: "2s"
```

#### Production Configuration

```yaml
# components/redis-statestore-prod.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: statestore
  namespace: production
spec:
  type: state.redis
  version: v1
  metadata:
  # Redis host (cluster or sentinel)
  - name: redisHost
    value: "redis-cluster.prod.example.com:6379"

  # Password from secret
  - name: redisPassword
    secretKeyRef:
      name: redis-credentials
      key: password

  # Database
  - name: redisDB
    value: "0"

  # TLS Configuration
  - name: enableTLS
    value: "true"
  - name: clientCert
    secretKeyRef:
      name: redis-tls
      key: client.crt
  - name: clientKey
    secretKeyRef:
      name: redis-tls
      key: client.key
  - name: caCert
    secretKeyRef:
      name: redis-tls
      key: ca.crt

  # Connection settings
  - name: dialTimeout
    value: "5s"
  - name: readTimeout
    value: "3s"
  - name: writeTimeout
    value: "3s"

  # Pool settings (production)
  - name: poolSize
    value: "50"
  - name: minIdleConns
    value: "10"
  - name: maxConnAge
    value: "30m"

  # Retry settings
  - name: maxRetries
    value: "5"
  - name: maxRetryBackoff
    value: "3s"

  # Failover settings
  - name: failover
    value: "true"
  - name: sentinelMasterName
    value: "mymaster"
auth:
  secretStore: kubernetes-secrets
```

---

## 3. Scheduler/Jobs Component

### Configuration

**Note:** Dapr Jobs API is built into the Dapr runtime and doesn't require a separate component YAML. However, you can configure job-related settings in the Dapr configuration.

```yaml
# components/dapr-config.yaml
apiVersion: dapr.io/v1alpha1
kind: Configuration
metadata:
  name: dapr-config
  namespace: default
spec:
  # Tracing configuration
  tracing:
    samplingRate: "1"
    zipkin:
      endpointAddress: "http://zipkin:9411/api/v2/spans"

  # Metrics configuration
  metric:
    enabled: true

  # mTLS configuration
  mtls:
    enabled: true
    workloadCertTTL: "24h"
    allowedClockSkew: "15m"

  # Access control
  accessControl:
    defaultAction: "allow"
    trustDomain: "public"

  # API configuration
  api:
    allowed:
    - name: state
      version: v1.0
      protocol: http
    - name: pubsub
      version: v1.0
      protocol: http
    - name: jobs
      version: v1.0-alpha1
      protocol: http
```

### Jobs API Usage Example

Jobs are scheduled via HTTP API calls, not component configuration:

```bash
# Schedule a one-time job
curl -X POST http://localhost:3500/v1.0-alpha1/jobs/reminder-task-123 \
  -H "Content-Type: application/json" \
  -d '{
    "schedule": "@once",
    "dueTime": "2026-02-10T14:30:00Z",
    "data": {
      "task_id": 123,
      "remind_at": "2026-02-10T14:30:00Z"
    },
    "ttl": "24h"
  }'

# Schedule a recurring job (cron)
curl -X POST http://localhost:3500/v1.0-alpha1/jobs/recurring-task-456 \
  -H "Content-Type: application/json" \
  -d '{
    "schedule": "0 9 * * *",
    "repeats": 0,
    "data": {
      "task_id": 456,
      "frequency": "daily"
    }
  }'
```

---

## 4. Secret Store Components

### Option A: Kubernetes Secrets

```yaml
# components/kubernetes-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: kubernetes-secrets
  namespace: default
spec:
  type: secretstores.kubernetes
  version: v1
  metadata: []
```

**Usage with Kubernetes Secrets:**

```yaml
# Create Kubernetes secret
apiVersion: v1
kind: Secret
metadata:
  name: kafka-credentials
  namespace: default
type: Opaque
stringData:
  username: "kafka-user"
  password: "kafka-password"
---
apiVersion: v1
kind: Secret
metadata:
  name: postgres-credentials
  namespace: default
type: Opaque
stringData:
  connectionString: "host=postgres.prod.example.com user=dapr password=secret123 port=5432 dbname=dapr_state sslmode=require"
---
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
  namespace: default
type: Opaque
stringData:
  COHERE_API_KEY: "your-cohere-api-key"
  JWT_SECRET: "your-jwt-secret"
  DATABASE_URL: "postgresql://user:pass@localhost:5432/db"
```

### Option B: Local File Secret Store (Development)

```yaml
# components/local-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: local-secrets
  namespace: default
spec:
  type: secretstores.local.file
  version: v1
  metadata:
  - name: secretsFile
    value: "./secrets.json"
  - name: nestedSeparator
    value: ":"
```

**secrets.json:**

```json
{
  "COHERE_API_KEY": "your-cohere-api-key",
  "JWT_SECRET": "your-jwt-secret",
  "DATABASE_URL": "postgresql://user:pass@localhost:5432/db",
  "REDIS_PASSWORD": "your-redis-password",
  "KAFKA_USERNAME": "kafka-user",
  "KAFKA_PASSWORD": "kafka-password"
}
```

### Option C: Azure Key Vault (Production)

```yaml
# components/azure-keyvault.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: azure-keyvault
  namespace: production
spec:
  type: secretstores.azure.keyvault
  version: v1
  metadata:
  # Key Vault name
  - name: vaultName
    value: "task-management-keyvault"

  # Azure AD authentication
  - name: azureTenantId
    value: "your-tenant-id"
  - name: azureClientId
    value: "your-client-id"
  - name: azureClientSecret
    secretKeyRef:
      name: azure-credentials
      key: clientSecret

  # Or use Managed Identity (recommended)
  # - name: azureEnvironment
  #   value: "AZUREPUBLICCLOUD"
```

### Option D: AWS Secrets Manager (Production)

```yaml
# components/aws-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: aws-secrets
  namespace: production
spec:
  type: secretstores.aws.secretmanager
  version: v1
  metadata:
  # AWS region
  - name: region
    value: "us-east-1"

  # AWS credentials (or use IAM role)
  - name: accessKey
    secretKeyRef:
      name: aws-credentials
      key: accessKey
  - name: secretKey
    secretKeyRef:
      name: aws-credentials
      key: secretKey

  # Or use IAM role (recommended for EKS)
  # - name: sessionToken
  #   value: ""
```

### Option E: HashiCorp Vault (Production)

```yaml
# components/vault-secrets.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: vault-secrets
  namespace: production
spec:
  type: secretstores.hashicorp.vault
  version: v1
  metadata:
  # Vault address
  - name: vaultAddr
    value: "https://vault.prod.example.com:8200"

  # Authentication method: token, kubernetes, approle
  - name: vaultToken
    secretKeyRef:
      name: vault-credentials
      key: token

  # Or Kubernetes auth
  # - name: vaultKubernetesMountPath
  #   value: "kubernetes"
  # - name: vaultRole
  #   value: "task-service"

  # Skip TLS verification (dev only)
  - name: skipVerify
    value: "false"

  # CA certificate
  - name: caCert
    secretKeyRef:
      name: vault-tls
      key: ca.crt
```

---

## 5. Bindings - HTTP for Notifications

### Email Notification Binding (SMTP)

```yaml
# components/email-binding.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: email-binding
  namespace: default
spec:
  type: bindings.smtp
  version: v1
  metadata:
  # SMTP server
  - name: host
    value: "smtp.sendgrid.net"
  - name: port
    value: "587"

  # Authentication
  - name: user
    value: "apikey"
  - name: password
    secretKeyRef:
      name: email-credentials
      key: sendgrid-api-key

  # Email defaults
  - name: emailFrom
    value: "noreply@taskmanagement.com"
  - name: emailTo
    value: ""  # Set per request
  - name: subject
    value: "Task Reminder"

  # Skip TLS verification (dev only)
  - name: skipTLSVerify
    value: "false"
auth:
  secretStore: kubernetes-secrets
```

### Push Notification Binding (Firebase Cloud Messaging)

```yaml
# components/fcm-binding.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: fcm-binding
  namespace: default
spec:
  type: bindings.gcm
  version: v1
  metadata:
  # Firebase project ID
  - name: projectId
    value: "task-management-app"

  # Service account credentials
  - name: privateKeyId
    secretKeyRef:
      name: firebase-credentials
      key: privateKeyId
  - name: privateKey
    secretKeyRef:
      name: firebase-credentials
      key: privateKey
  - name: clientEmail
    secretKeyRef:
      name: firebase-credentials
      key: clientEmail
auth:
  secretStore: kubernetes-secrets
```

### Generic HTTP Binding (Webhook)

```yaml
# components/webhook-binding.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: webhook-binding
  namespace: default
spec:
  type: bindings.http
  version: v1
  metadata:
  # Target URL
  - name: url
    value: "https://api.example.com/webhooks/notifications"

  # HTTP method
  - name: method
    value: "POST"

  # Headers
  - name: headers
    value: "Content-Type: application/json, Authorization: Bearer {{.secret}}"

  # Secret reference for auth token
  - name: secret
    secretKeyRef:
      name: webhook-credentials
      key: auth-token

  # Timeout
  - name: timeout
    value: "30s"

  # Retry configuration
  - name: maxRetries
    value: "3"
  - name: retryDelay
    value: "1s"
auth:
  secretStore: kubernetes-secrets
```

### Twilio SMS Binding

```yaml
# components/twilio-binding.yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: twilio-binding
  namespace: default
spec:
  type: bindings.twilio.sms
  version: v1
  metadata:
  # Twilio credentials
  - name: accountSid
    secretKeyRef:
      name: twilio-credentials
      key: accountSid
  - name: authToken
    secretKeyRef:
      name: twilio-credentials
      key: authToken

  # From phone number
  - name: fromNumber
    value: "+1234567890"

  # To phone number (set per request)
  - name: toNumber
    value: ""
auth:
  secretStore: kubernetes-secrets
```

---

## Complete Component Directory Structure

```
components/
├── kafka-pubsub.yaml                    # Kafka Pub/Sub (dev)
├── kafka-pubsub-prod.yaml               # Kafka Pub/Sub (prod)
├── postgresql-statestore.yaml           # PostgreSQL state (dev)
├── postgresql-statestore-prod.yaml      # PostgreSQL state (prod)
├── redis-statestore.yaml                # Redis state (dev)
├── redis-statestore-prod.yaml           # Redis state (prod)
├── kubernetes-secrets.yaml              # Kubernetes secrets
├── local-secrets.yaml                   # Local file secrets (dev)
├── azure-keyvault.yaml                  # Azure Key Vault (prod)
├── aws-secrets.yaml                     # AWS Secrets Manager (prod)
├── vault-secrets.yaml                   # HashiCorp Vault (prod)
├── email-binding.yaml                   # SMTP email binding
├── fcm-binding.yaml                     # Firebase push notifications
├── webhook-binding.yaml                 # Generic HTTP webhook
├── twilio-binding.yaml                  # Twilio SMS binding
└── dapr-config.yaml                     # Dapr configuration

subscriptions/
├── task-events-subscription.yaml        # Task events subscription
├── reminders-subscription.yaml          # Reminders subscription
└── task-updates-subscription.yaml       # Real-time updates subscription
```

---

## Deployment Instructions

### Development (Docker Compose)

```yaml
# docker-compose.yml
version: '3'
services:
  task-service:
    build: ./task-service
    ports:
      - "3000:3000"
    environment:
      - DAPR_HTTP_PORT=3500
      - DAPR_GRPC_PORT=50001

  task-service-dapr:
    image: "daprio/daprd:latest"
    command: [
      "./daprd",
      "-app-id", "task-service",
      "-app-port", "3000",
      "-dapr-http-port", "3500",
      "-dapr-grpc-port", "50001",
      "-components-path", "/components",
      "-config", "/config/dapr-config.yaml"
    ]
    volumes:
      - "./components:/components"
      - "./config:/config"
    network_mode: "service:task-service"
    depends_on:
      - kafka
      - postgres
      - redis
```

### Production (Kubernetes)

```bash
# Install Dapr on Kubernetes
dapr init -k

# Apply components
kubectl apply -f components/

# Apply subscriptions
kubectl apply -f subscriptions/

# Deploy application with Dapr annotations
kubectl apply -f deployment.yaml
```

**deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: task-service
  namespace: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: task-service
  template:
    metadata:
      labels:
        app: task-service
      annotations:
        dapr.io/enabled: "true"
        dapr.io/app-id: "task-service"
        dapr.io/app-port: "3000"
        dapr.io/config: "dapr-config"
        dapr.io/log-level: "info"
        dapr.io/enable-metrics: "true"
        dapr.io/metrics-port: "9090"
    spec:
      containers:
      - name: task-service
        image: task-service:latest
        ports:
        - containerPort: 3000
        env:
        - name: DAPR_HTTP_PORT
          value: "3500"
        - name: DAPR_GRPC_PORT
          value: "50001"
```

---

## Testing Components

### Test Pub/Sub

```bash
# Publish test event
curl -X POST http://localhost:3500/v1.0/publish/kafka-pubsub/task-events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "task.created",
    "task_id": 123,
    "user_id": "test-user"
  }'
```

### Test State Store

```bash
# Save state
curl -X POST http://localhost:3500/v1.0/state/statestore \
  -H "Content-Type: application/json" \
  -d '[{
    "key": "test-key",
    "value": "test-value"
  }]'

# Get state
curl http://localhost:3500/v1.0/state/statestore/test-key
```

### Test Secrets

```bash
# Get secret
curl http://localhost:3500/v1.0/secrets/kubernetes-secrets/COHERE_API_KEY
```

### Test Bindings

```bash
# Invoke email binding
curl -X POST http://localhost:3500/v1.0/bindings/email-binding \
  -H "Content-Type: application/json" \
  -d '{
    "operation": "create",
    "data": {
      "emailTo": "user@example.com",
      "subject": "Test Email",
      "body": "This is a test email from Dapr"
    }
  }'
```

---

## Troubleshooting

### Component Not Loading

```bash
# Check Dapr logs
kubectl logs -l app=task-service -c daprd

# Verify component status
dapr components -k
```

### Connection Issues

```bash
# Test connectivity to Kafka
kubectl run -it --rm debug --image=confluentinc/cp-kafka:latest --restart=Never -- \
  kafka-broker-api-versions --bootstrap-server kafka:9092

# Test connectivity to PostgreSQL
kubectl run -it --rm debug --image=postgres:latest --restart=Never -- \
  psql -h postgres -U dapr -d dapr_state
```

### Secret Access Issues

```bash
# Verify secret exists
kubectl get secret kafka-credentials -o yaml

# Check Dapr service account permissions
kubectl describe serviceaccount default
```

---

## Security Best Practices

1. **Always use secrets for credentials** - Never hardcode passwords in component YAMLs
2. **Enable mTLS** - Use Dapr's built-in mTLS for service-to-service communication
3. **Use RBAC** - Restrict component access with Kubernetes RBAC
4. **Rotate secrets regularly** - Implement secret rotation policies
5. **Enable TLS** - Use TLS for all external connections (Kafka, Redis, PostgreSQL)
6. **Limit component scope** - Use namespace isolation and component scopes
7. **Audit logging** - Enable audit logs for secret access and component usage
