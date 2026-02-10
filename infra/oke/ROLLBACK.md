# Rollback Procedures

This document provides step-by-step procedures for rolling back deployments in case of issues.

## Quick Rollback

### Helm Rollback (Recommended)

```bash
# View deployment history
helm history todo-app -n default

# Rollback to previous version
helm rollback todo-app -n default

# Rollback to specific revision
helm rollback todo-app <revision-number> -n default

# Verify rollback
kubectl rollout status deployment/todo-app-backend -n default
```

### Kubernetes Rollback

```bash
# Rollback specific deployment
kubectl rollout undo deployment/todo-app-backend -n default

# Rollback to specific revision
kubectl rollout undo deployment/todo-app-backend -n default --to-revision=2

# Check rollout status
kubectl rollout status deployment/todo-app-backend -n default
```

## Rollback Scenarios

### Scenario 1: Failed Deployment

**Symptoms:**
- Pods not starting
- CrashLoopBackOff errors
- Application not accessible

**Procedure:**
```bash
# 1. Check deployment status
kubectl get pods -n default
kubectl get deployments -n default

# 2. View recent events
kubectl get events -n default --sort-by='.lastTimestamp' | tail -20

# 3. Rollback with Helm
helm rollback todo-app -n default

# 4. Wait for rollback to complete
kubectl rollout status deployment/todo-app-backend -n default

# 5. Verify application is working
curl http://<app-url>/api/health
```

### Scenario 2: Bad Configuration

**Symptoms:**
- Application running but not functioning correctly
- Configuration errors in logs

**Procedure:**
```bash
# 1. Identify the issue
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default --tail=100

# 2. Check current Helm values
helm get values todo-app -n default

# 3. Rollback to previous version
helm rollback todo-app -n default

# 4. Verify configuration
helm get values todo-app -n default

# 5. Test application
kubectl port-forward svc/todo-app-backend 8000:8000 -n default
curl http://localhost:8000/api/health
```

### Scenario 3: Database Migration Issues

**Symptoms:**
- Backend pods crashing
- Database connection errors
- Migration errors in logs

**Procedure:**
```bash
# 1. Check backend logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep migration

# 2. Rollback application
helm rollback todo-app -n default

# 3. Rollback database migration (if needed)
# Connect to database and run rollback SQL
# Or restore from backup

# 4. Verify database state
kubectl exec -it <backend-pod> -n default -- python -c "from src.database import engine; print(engine.url)"

# 5. Restart backend pods
kubectl rollout restart deployment/todo-app-backend -n default
```

### Scenario 4: Secrets Issues

**Symptoms:**
- Pods failing to start
- Secret not found errors
- Authentication failures

**Procedure:**
```bash
# 1. Verify secrets exist
kubectl get secrets -n default

# 2. Rollback application
helm rollback todo-app -n default

# 3. Recreate secrets if needed
cd infra/oke
./create-secrets.sh

# 4. Restart all deployments
kubectl rollout restart deployment -n default

# 5. Verify secrets are loaded
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep secret
```

### Scenario 5: Dapr Component Failures

**Symptoms:**
- Events not flowing
- Dapr sidecar errors
- Component not found errors

**Procedure:**
```bash
# 1. Check Dapr components
kubectl get components -n default

# 2. Check Dapr sidecar logs
kubectl logs <pod-name> -n default -c daprd

# 3. Rollback application
helm rollback todo-app -n default

# 4. Reapply Dapr components
kubectl apply -f infra/dapr-components/

# 5. Restart deployments
kubectl rollout restart deployment -n default

# 6. Verify Dapr components loaded
kubectl logs <pod-name> -n default -c daprd | grep "component loaded"
```

## Automated Rollback (CI/CD)

The GitHub Actions workflow includes automatic rollback on failure:

```yaml
rollback:
  name: Rollback on Failure
  runs-on: ubuntu-latest
  needs: deploy
  if: failure()
  steps:
    - name: Rollback Helm release
      run: |
        helm rollback todo-app -n default
```

## Manual Rollback Steps

### 1. Assess the Situation

```bash
# Check overall cluster health
kubectl get nodes
kubectl get pods -n default
kubectl get deployments -n default

# Check recent events
kubectl get events -n default --sort-by='.lastTimestamp' | tail -20

# Check application logs
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default --tail=100
```

### 2. Determine Rollback Target

```bash
# View Helm history
helm history todo-app -n default

# Identify last known good revision
# Look for STATUS: deployed and DESCRIPTION: Upgrade complete
```

### 3. Execute Rollback

```bash
# Rollback to previous version
helm rollback todo-app -n default

# Or rollback to specific revision
helm rollback todo-app <revision> -n default
```

### 4. Verify Rollback

```bash
# Check rollout status
kubectl rollout status deployment/todo-app-backend -n default
kubectl rollout status deployment/todo-app-frontend -n default

# Check pod status
kubectl get pods -n default

# Verify application health
curl http://<app-url>/api/health
```

### 5. Post-Rollback Validation

```bash
# Test core functionality
# 1. Create a task
# 2. List tasks
# 3. Update a task
# 4. Delete a task

# Check event flow
kubectl logs -l app.kubernetes.io/name=todo-app-backend -n default | grep "Event published"
kubectl logs -l app.kubernetes.io/name=todo-app-audit -n default | grep "Auditing"

# Verify all services are healthy
for service in backend frontend notification recurring audit websocket; do
  echo "=== $service ==="
  kubectl get pods -l app.kubernetes.io/name=todo-app-$service -n default
done
```

## Rollback Checklist

Before rollback:
- [ ] Identify the issue and root cause
- [ ] Determine target revision for rollback
- [ ] Notify team of rollback action
- [ ] Take snapshot of current state (logs, events)

During rollback:
- [ ] Execute rollback command
- [ ] Monitor rollout status
- [ ] Watch for errors in logs
- [ ] Verify pods are starting correctly

After rollback:
- [ ] Test application functionality
- [ ] Verify event flow
- [ ] Check all services are healthy
- [ ] Document the incident
- [ ] Plan fix for the issue

## Prevention

To minimize the need for rollbacks:

1. **Test thoroughly before deployment**
   - Run tests in CI/CD pipeline
   - Test in staging environment
   - Perform smoke tests

2. **Use gradual rollouts**
   - Deploy to subset of pods first
   - Monitor for issues
   - Gradually increase rollout

3. **Implement health checks**
   - Liveness probes
   - Readiness probes
   - Startup probes

4. **Monitor deployments**
   - Watch logs during deployment
   - Check metrics and alerts
   - Verify functionality immediately

5. **Have rollback plan ready**
   - Document rollback procedures
   - Test rollback process
   - Keep team informed

## Emergency Contacts

In case of critical issues:
- Team Lead: [Contact Info]
- DevOps Engineer: [Contact Info]
- On-Call: [Contact Info]

## Incident Log

Document all rollbacks:
- Date/Time
- Reason for rollback
- Target revision
- Who performed rollback
- Outcome
- Root cause
- Prevention measures

## References

- [Helm Rollback Documentation](https://helm.sh/docs/helm/helm_rollback/)
- [Kubernetes Rollout Documentation](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment)
- [Troubleshooting Guide](TROUBLESHOOTING.md)
