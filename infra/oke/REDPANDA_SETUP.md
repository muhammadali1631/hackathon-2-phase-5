# Redpanda Cloud Setup Guide

This guide walks you through setting up Redpanda Cloud for the Todo App event-driven architecture.

## Why Redpanda?

Redpanda is a Kafka-compatible streaming platform that's simpler to operate and offers:
- **Serverless tier**: Free tier with 10GB storage and 10MB/s throughput
- **Kafka API compatibility**: Works with Dapr's Kafka Pub/Sub component
- **No ZooKeeper**: Simpler architecture, easier to manage
- **Cloud-native**: Designed for Kubernetes and cloud deployments

## Step 1: Create Redpanda Cloud Account

1. Go to [Redpanda Cloud](https://redpanda.com/try-redpanda)
2. Sign up for a free account
3. Verify your email address

## Step 2: Create a Serverless Cluster

1. Log in to Redpanda Cloud Console
2. Click **Create Cluster**
3. Select **Serverless** tier (free)
4. Choose a region close to your OKE cluster (e.g., `us-east-1`)
5. Name your cluster: `todo-app-events`
6. Click **Create**

Wait 2-3 minutes for the cluster to be provisioned.

## Step 3: Create Topics

Create the following topics for the application:

### Topic: task-events
- **Purpose**: All task CRUD operations (created, updated, completed, deleted)
- **Partitions**: 3
- **Retention**: 7 days (604800000 ms)

```bash
# Via Redpanda Console UI:
# 1. Go to Topics
# 2. Click "Create Topic"
# 3. Name: task-events
# 4. Partitions: 3
# 5. Retention: 604800000 ms
```

### Topic: reminders
- **Purpose**: Reminder due notifications
- **Partitions**: 1
- **Retention**: 1 day (86400000 ms)

```bash
# Via Redpanda Console UI:
# 1. Go to Topics
# 2. Click "Create Topic"
# 3. Name: reminders
# 4. Partitions: 1
# 5. Retention: 86400000 ms
```

### Topic: task-updates
- **Purpose**: Real-time task updates for WebSocket broadcasting
- **Partitions**: 3
- **Retention**: 1 hour (3600000 ms)

```bash
# Via Redpanda Console UI:
# 1. Go to Topics
# 2. Click "Create Topic"
# 3. Name: task-updates
# 4. Partitions: 3
# 5. Retention: 3600000 ms
```

## Step 4: Create SASL Credentials

1. In Redpanda Console, go to **Security** → **SASL**
2. Click **Create User**
3. Username: `todo-app-producer`
4. Generate a strong password (save it securely)
5. Grant permissions:
   - **Produce**: task-events, reminders, task-updates
   - **Consume**: task-events, reminders, task-updates
   - **Create**: (if you want app to auto-create topics)

## Step 5: Get Bootstrap URL

1. In Redpanda Console, go to **Overview**
2. Copy the **Bootstrap Server** URL
3. Format: `seed-abc123.cloud.redpanda.com:9092`

Example:
```
seed-f8a2b1c3.cloud.redpanda.com:9092
```

## Step 6: Configure Kubernetes Secrets

Update your Kubernetes secrets with Redpanda credentials:

```bash
export KAFKA_USERNAME=todo-app-producer
export KAFKA_PASSWORD=your-generated-password

kubectl create secret generic kafka-secrets \
    --from-literal=username="$KAFKA_USERNAME" \
    --from-literal=password="$KAFKA_PASSWORD" \
    --namespace=default \
    --dry-run=client -o yaml | kubectl apply -f -
```

## Step 7: Update Helm Values

Update `infra/helm/todo-app/values-oke.yaml`:

```yaml
dapr:
  enabled: true
  kafka:
    bootstrapUrl: "seed-f8a2b1c3.cloud.redpanda.com"  # Your actual bootstrap URL (without :9092)
```

## Step 8: Update Dapr Component

The Dapr Kafka Pub/Sub component is automatically configured via Helm.

Verify the component after deployment:

```bash
kubectl get component kafka-pubsub -o yaml
```

Should show:

```yaml
spec:
  metadata:
  - name: brokers
    value: "seed-f8a2b1c3.cloud.redpanda.com:9092"
  - name: authType
    value: "password"
  - name: saslUsername
    secretKeyRef:
      name: kafka-secrets
      key: username
  - name: saslPassword
    secretKeyRef:
      name: kafka-secrets
      key: password
```

## Step 9: Test Connectivity

After deploying the application, test Kafka connectivity:

```bash
# Check backend pod logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -c daprd | grep kafka

# Should see:
# "component loaded. name: kafka-pubsub, type: pubsub.kafka/v1"
```

## Step 10: Monitor Events

Use Redpanda Console to monitor events:

1. Go to **Topics** → **task-events**
2. Click **Messages**
3. Create a task in the UI
4. Verify event appears in the topic

## Troubleshooting

### Connection Refused

**Symptom**: `Failed to connect to Kafka` in Dapr logs

**Solutions**:
1. Verify bootstrap URL is correct (check Redpanda Console)
2. Ensure port 9092 is included in the URL
3. Check SASL credentials are correct
4. Verify network connectivity from OKE to Redpanda Cloud

```bash
# Test connectivity from a pod
kubectl run -it --rm debug --image=alpine --restart=Never -- sh
apk add curl
curl -v telnet://seed-f8a2b1c3.cloud.redpanda.com:9092
```

### Authentication Failed

**Symptom**: `SASL authentication failed` in logs

**Solutions**:
1. Verify username and password in Kubernetes secret
2. Check user has correct permissions in Redpanda Console
3. Regenerate credentials if needed

```bash
# Verify secret
kubectl get secret kafka-secrets -o yaml
echo "<base64-password>" | base64 -d
```

### Topic Not Found

**Symptom**: `Topic does not exist` errors

**Solutions**:
1. Verify topics are created in Redpanda Console
2. Check topic names match exactly (case-sensitive)
3. Grant CREATE permission to SASL user if auto-creation is desired

### Messages Not Appearing

**Symptom**: Events published but not consumed

**Solutions**:
1. Check consumer group in Redpanda Console
2. Verify microservices are subscribed correctly
3. Check microservice logs for errors

```bash
# Check notification service subscription
kubectl logs -l app.kubernetes.io/name=todo-app-notification -c notification

# Should see subscription to "reminders" topic
```

## Cost Management

Redpanda Serverless free tier includes:
- **Storage**: 10GB
- **Throughput**: 10MB/s
- **Retention**: Up to 7 days

To stay within free tier:
- Use appropriate retention periods (shorter for high-volume topics)
- Monitor usage in Redpanda Console
- Clean up old topics if not needed

## Alternative: Self-Hosted Redpanda

If you prefer self-hosting on OKE:

```bash
# Install Redpanda Operator
kubectl apply -k https://github.com/redpanda-data/redpanda-operator/config/default

# Deploy Redpanda cluster
kubectl apply -f - <<EOF
apiVersion: cluster.redpanda.com/v1alpha1
kind: Redpanda
metadata:
  name: redpanda
spec:
  replicas: 1
  resources:
    requests:
      cpu: 500m
      memory: 1Gi
    limits:
      cpu: 1000m
      memory: 2Gi
EOF
```

**Note**: Self-hosting requires more resources and may exceed Always Free tier limits.

## Next Steps

1. Verify events are flowing: Create a task and check Redpanda Console
2. Monitor consumer lag in Redpanda Console
3. Set up alerts for high lag or errors
4. Review retention policies based on actual usage

## Resources

- [Redpanda Documentation](https://docs.redpanda.com/)
- [Redpanda Cloud Console](https://cloud.redpanda.com/)
- [Dapr Kafka Pub/Sub Component](https://docs.dapr.io/reference/components-reference/supported-pubsub/setup-apache-kafka/)
