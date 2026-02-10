# Troubleshooting Runbook

Quick reference guide for common issues and their solutions.

## Quick Diagnostics

```bash
# Check overall cluster health
kubectl get nodes
kubectl get pods -n default
kubectl get deployments -n default

# Check Dapr status
dapr status -k

# Check recent events
kubectl get events -n default --sort-by='.lastTimestamp' | tail -20
```

## Issue: Pods Not Starting

### Symptoms
- Pods stuck in Pending, CrashLoopBackOff, or ImagePullBackOff
- Application not accessible

### Diagnosis
```bash
kubectl describe pod <pod-name> -n default
kubectl logs <pod-name> -n default
kubectl get events -n default | grep <pod-name>
```

### Solutions

**ImagePullBackOff:**
```bash
# Check image name and tag
kubectl get pod <pod-name> -n default -o jsonpath='{.spec.containers[*].image}'

# Verify registry access
docker pull <image-name>

# Check image pull secrets
kubectl get secrets -n default
```

**CrashLoopBackOff:**
```bash
# Check application logs
kubectl logs <pod-name> -n default --previous

# Check environment variables
kubectl exec <pod-name> -n default -- env

# Verify secrets exist
kubectl get secret app-secrets -n default
```

**Pending:**
```bash
# Check node resources
kubectl describe node <node-name>

# Check resource requests
kubectl describe pod <pod-name> -n default | grep -A 5 "Requests"
```

## Issue: Dapr Sidecar Not Injecting

### Symptoms
- Pod has only 1 container instead of 2
- Dapr functionality not working

### Diagnosis
```bash
# Check container count
kubectl get pod <pod-name> -n default -o jsonpath='{.spec.containers[*].name}'

# Check Dapr annotations
kubectl get pod <pod-name> -n default -o yaml | grep dapr.io
```

### Solutions
```bash
# Verify Dapr is installed
dapr status -k

# Check deployment annotations
kubectl get deployment <deployment-name> -n default -o yaml | grep dapr.io

# Restart deployment
kubectl rollout restart deployment/<deployment-name> -n default
```

## Issue: Events Not Flowing

### Symptoms
- Tasks created but microservices not processing
- No logs in microservice pods

### Diagnosis
```bash
# Check if events are being published
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep "Event published"

# Check Kafka component
kubectl get component kafka-pubsub -n default

# Check microservice subscriptions
kubectl logs <microservice-pod> -n default -c daprd | grep subscribe
```

### Solutions
```bash
# Verify Kafka credentials
kubectl get secret kafka-secrets -n default -o yaml

# Check Redpanda connectivity
kubectl exec <backend-pod> -n default -c daprd -- curl http://localhost:3500/v1.0/healthz

# Restart microservices
kubectl rollout restart deployment/todo-app-notification -n default
```

## Issue: Database Connection Failures

### Symptoms
- Backend pods crashing
- Database connection errors in logs

### Diagnosis
```bash
# Check database secret
kubectl get secret database-secrets -n default

# Check backend logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep database
```

### Solutions
```bash
# Verify DATABASE_URL format
kubectl get secret database-secrets -n default -o jsonpath='{.data.connection-string}' | base64 -d

# Test database connectivity
kubectl exec <backend-pod> -n default -- curl <database-host>:5432
```

## Issue: High Memory/CPU Usage

### Symptoms
- Pods being OOMKilled
- Slow response times

### Diagnosis
```bash
# Check resource usage
kubectl top pods -n default

# Check resource limits
kubectl describe pod <pod-name> -n default | grep -A 10 "Limits"
```

### Solutions
```bash
# Increase resource limits in values-oke.yaml
# Then upgrade Helm release
helm upgrade todo-app ./infra/helm/todo-app -f ./infra/helm/todo-app/values-oke.yaml

# Scale horizontally
kubectl scale deployment/todo-app-backend -n default --replicas=3
```

## Issue: Ingress Not Working

### Symptoms
- Cannot access application via domain
- 404 or 502 errors

### Diagnosis
```bash
# Check ingress status
kubectl get ingress -n default

# Check ingress controller
kubectl get pods -n ingress-nginx

# Check backend service
kubectl get svc todo-app-backend -n default
```

### Solutions
```bash
# Verify ingress configuration
kubectl describe ingress -n default

# Check DNS resolution
nslookup <your-domain>

# Test backend directly
kubectl port-forward svc/todo-app-backend 8000:8000 -n default
curl http://localhost:8000/health
```

## Emergency Procedures

### Rollback Deployment
```bash
# View rollout history
helm history todo-app -n default

# Rollback to previous version
helm rollback todo-app -n default

# Rollback to specific revision
helm rollback todo-app <revision> -n default
```

### Restart All Services
```bash
# Restart all deployments
kubectl rollout restart deployment -n default

# Wait for rollout to complete
kubectl rollout status deployment/todo-app-backend -n default
```

### Clear and Recreate Secrets
```bash
# Delete existing secrets
kubectl delete secret app-secrets database-secrets kafka-secrets -n default

# Recreate secrets
cd infra/oke
./create-secrets.sh
```

## Useful Commands

```bash
# Get all resources
kubectl get all -n default

# Describe all pods
kubectl describe pods -n default

# Get logs from all containers
kubectl logs -l app=todo-app -n default --all-containers=true

# Execute command in pod
kubectl exec -it <pod-name> -n default -- /bin/sh

# Port forward for local testing
kubectl port-forward <pod-name> 8000:8000 -n default

# Copy files from pod
kubectl cp <pod-name>:/path/to/file ./local-file -n default
```

## Contact and Escalation

For issues not covered in this runbook:
1. Check application logs for detailed error messages
2. Review Dapr documentation: https://docs.dapr.io/
3. Check OKE documentation: https://docs.oracle.com/en-us/iaas/Content/ContEng/home.htm
4. Contact team lead or DevOps engineer
