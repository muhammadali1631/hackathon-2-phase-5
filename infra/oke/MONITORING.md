# Monitoring and Observability Guide

This guide covers monitoring, logging, and troubleshooting for the Todo App on Oracle OKE.

## Dapr Dashboard

The Dapr Dashboard provides visibility into Dapr components, applications, and configurations.

### Access Dapr Dashboard

```bash
# Start Dapr dashboard (port-forward to localhost)
dapr dashboard -k

# Access at: http://localhost:8080
```

### Dashboard Features

**Components Tab:**
- View all Dapr components (Pub/Sub, State Store, Secrets)
- Check component status and configuration
- Verify component scopes

**Applications Tab:**
- View all Dapr-enabled applications
- Check application health and status
- View application metadata

**Configurations Tab:**
- View Dapr configuration resources
- Check tracing and metrics settings

## Kubernetes Monitoring

### Pod Status

```bash
# List all pods
kubectl get pods -n default

# Watch pod status in real-time
kubectl get pods -n default -w

# Get detailed pod information
kubectl describe pod <pod-name> -n default

# Check pod resource usage
kubectl top pods -n default
```

### Deployment Status

```bash
# Check deployment status
kubectl get deployments -n default

# Check rollout status
kubectl rollout status deployment/todo-app-backend -n default

# View deployment history
kubectl rollout history deployment/todo-app-backend -n default

# Check replica sets
kubectl get rs -n default
```

## Logging

### Application Logs

```bash
# View backend logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default --tail=100

# View microservice logs
kubectl logs -l app.kubernetes.io/name=todo-app-notification -n default --tail=100

# Follow logs in real-time
kubectl logs -f -l app.kubernetes.io/name=todo-app-backend -n default
```

### Dapr Sidecar Logs

```bash
# View Dapr sidecar logs for backend
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default -c daprd

# Follow Dapr logs
kubectl logs -f <pod-name> -n default -c daprd
```

## Event Flow Tracing

### Verify Event Publishing

```bash
# Check backend logs for event publishing
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep "Event published"

# Check Dapr Pub/Sub component
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default -c daprd | grep pubsub
```

## Health Checks

### Application Health

```bash
# Check backend health
kubectl exec -it <backend-pod> -n default -- curl http://localhost:8000/health

# Check Dapr health
kubectl exec -it <backend-pod> -n default -- curl http://localhost:3500/v1.0/healthz
```

## Metrics

### Resource Usage

```bash
# Check pod resource usage
kubectl top pods -n default

# Check node resource usage
kubectl top nodes
```

## Common Issues

### Pod Not Starting

**Symptoms:**
- Pod stuck in Pending, CrashLoopBackOff, or ImagePullBackOff

**Diagnosis:**
```bash
kubectl describe pod <pod-name> -n default
kubectl logs <pod-name> -n default
```

### Events Not Flowing

**Symptoms:**
- Events published but not consumed

**Diagnosis:**
```bash
# Check Kafka component
kubectl get component kafka-pubsub -n default -o yaml

# Check Dapr subscriptions
kubectl logs <microservice-pod> -n default -c daprd | grep subscribe
```

## Best Practices

1. Use structured logging with correlation IDs
2. Set appropriate log levels
3. Monitor resource usage regularly
4. Track error rates
5. Use health checks
6. Trace requests across services
7. Regular log review
8. Document incidents
