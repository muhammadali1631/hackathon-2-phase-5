# Monitoring & Logging Skill

A comprehensive monitoring and logging strategy for the task management system using Kubernetes Events, kubectl-ai, Dapr Dashboard, Prometheus, Grafana, and centralized logging with Loki.

## Purpose

Implement production-grade observability for the task management system with real-time monitoring, intelligent log analysis, metrics collection, and visualization to ensure system health, performance, and rapid incident response.

## Tools Overview

1. **Kubernetes Events + kubectl-ai** - Intelligent event analysis and troubleshooting
2. **Dapr Dashboard** - Real-time Dapr component and application monitoring
3. **Prometheus + Grafana** - Metrics collection and visualization (optional but recommended)
4. **Application Logs** - Centralized logging with kubectl logs and Loki

---

## 1. Kubernetes Events + kubectl-ai

### Kubernetes Events

Kubernetes events provide real-time information about cluster activities, pod lifecycle, and resource issues.

#### Viewing Events

```bash
# Get all events in namespace
kubectl get events -n task-management

# Watch events in real-time
kubectl get events -n task-management --watch

# Get events sorted by timestamp
kubectl get events -n task-management --sort-by='.lastTimestamp'

# Get events for specific resource
kubectl get events -n task-management --field-selector involvedObject.name=task-service-pod-xyz

# Get warning events only
kubectl get events -n task-management --field-selector type=Warning

# Get events in JSON format
kubectl get events -n task-management -o json
```

#### Event Types

**Normal Events:**
- Pod scheduled
- Container started
- Image pulled
- Volume mounted

**Warning Events:**
- Pod failed to schedule
- Container crashed (CrashLoopBackOff)
- Image pull failed
- Resource limits exceeded
- Liveness/Readiness probe failed

#### Event Monitoring Script

```bash
#!/bin/bash
# monitor-events.sh - Monitor and alert on critical events

NAMESPACE="task-management"
ALERT_WEBHOOK="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"

while true; do
  # Get warning events from last 5 minutes
  WARNINGS=$(kubectl get events -n $NAMESPACE \
    --field-selector type=Warning \
    --sort-by='.lastTimestamp' \
    -o json | jq -r '.items[] | select(.lastTimestamp > (now - 300 | todate)) | "\(.reason): \(.message)"')

  if [ -n "$WARNINGS" ]; then
    echo "⚠️ Warning events detected:"
    echo "$WARNINGS"

    # Send alert
    curl -X POST $ALERT_WEBHOOK \
      -H 'Content-Type: application/json' \
      -d "{\"text\":\"⚠️ Kubernetes Warning Events:\n$WARNINGS\"}"
  fi

  sleep 60
done
```

### kubectl-ai Integration

kubectl-ai uses AI to analyze Kubernetes resources and provide intelligent insights.

#### Installation

```bash
# Install kubectl-ai
curl -LO https://github.com/sozercan/kubectl-ai/releases/latest/download/kubectl-ai_linux_amd64.tar.gz
tar -xzf kubectl-ai_linux_amd64.tar.gz
sudo mv kubectl-ai /usr/local/bin/
chmod +x /usr/local/bin/kubectl-ai

# Configure OpenAI API key
export OPENAI_API_KEY="your-openai-api-key"

# Or use Azure OpenAI
export AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
export AZURE_OPENAI_API_KEY="your-azure-key"
```

#### Usage Examples

```bash
# Analyze pod issues
kubectl-ai "Why is my task-service pod crashing?"

# Check resource usage
kubectl-ai "Which pods in task-management namespace are using the most memory?"

# Troubleshoot networking
kubectl-ai "Why can't my frontend pod connect to the backend service?"

# Analyze events
kubectl-ai "What are the recent warning events in task-management namespace?"

# Check Dapr sidecars
kubectl-ai "Are all Dapr sidecars running correctly in task-management namespace?"

# Performance analysis
kubectl-ai "Which pods are experiencing high CPU usage and why?"

# Security analysis
kubectl-ai "Are there any security issues in my task-management deployment?"

# Configuration review
kubectl-ai "Review the configuration of my task-service deployment and suggest improvements"
```

#### Automated kubectl-ai Monitoring

```bash
#!/bin/bash
# kubectl-ai-monitor.sh - Automated AI-powered monitoring

NAMESPACE="task-management"
export OPENAI_API_KEY="your-openai-api-key"

echo "🤖 Running kubectl-ai health checks..."

# Check overall health
echo "1. Overall Health Check"
kubectl-ai "Analyze the health of all resources in namespace $NAMESPACE and report any issues"

# Check pod status
echo "2. Pod Status Analysis"
kubectl-ai "Are there any pods in $NAMESPACE that are not running correctly? If so, diagnose the issue."

# Check resource usage
echo "3. Resource Usage Analysis"
kubectl-ai "Identify any pods in $NAMESPACE that are close to their resource limits"

# Check Dapr components
echo "4. Dapr Component Health"
kubectl-ai "Check if all Dapr components in $NAMESPACE are functioning correctly"

# Check recent events
echo "5. Recent Events Analysis"
kubectl-ai "Summarize any important events in $NAMESPACE from the last hour"

# Generate report
echo "6. Generating Health Report"
kubectl-ai "Generate a comprehensive health report for namespace $NAMESPACE including recommendations"
```

---

## 2. Dapr Dashboard

### Installation

```bash
# Install Dapr Dashboard
dapr dashboard -k

# Access dashboard (default port 8080)
# Open browser: http://localhost:8080

# Install as Kubernetes deployment (persistent)
kubectl apply -f https://raw.githubusercontent.com/dapr/dashboard/master/deploy/dashboard.yaml

# Port-forward to access
kubectl port-forward -n dapr-system svc/dapr-dashboard 8080:8080
```

### Dashboard Features

#### 1. Applications View
- List all Dapr-enabled applications
- View application status and health
- See Dapr sidecar version
- Monitor application metrics

#### 2. Components View
- List all Dapr components (Pub/Sub, State Store, Secrets, Bindings)
- View component configuration
- Check component health status
- See which apps are using each component

#### 3. Configurations View
- View Dapr configurations
- Check tracing settings
- Review mTLS configuration
- See access control policies

#### 4. Control Plane View
- Monitor Dapr system components
- Check Dapr Operator status
- View Dapr Sentry (mTLS) status
- Monitor Dapr Placement service

### Accessing Dapr Dashboard in Production

```yaml
# dapr-dashboard-ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: dapr-dashboard
  namespace: dapr-system
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/auth-type: basic
    nginx.ingress.kubernetes.io/auth-secret: dapr-dashboard-auth
    nginx.ingress.kubernetes.io/auth-realm: 'Authentication Required'
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - dapr-dashboard.example.com
    secretName: dapr-dashboard-tls
  rules:
  - host: dapr-dashboard.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: dapr-dashboard
            port:
              number: 8080
```

```bash
# Create basic auth secret
htpasswd -c auth admin
kubectl create secret generic dapr-dashboard-auth \
  --from-file=auth \
  -n dapr-system
```

### Dapr Metrics

Dapr exposes Prometheus metrics on port 9090 by default.

```bash
# View Dapr metrics
kubectl port-forward -n dapr-system svc/dapr-dashboard 9090:9090
curl http://localhost:9090/metrics
```

**Key Metrics:**
- `dapr_http_server_request_count` - HTTP request count
- `dapr_http_server_request_duration_ms` - Request duration
- `dapr_component_loaded` - Component load status
- `dapr_runtime_service_invocation_req_sent_total` - Service invocation count
- `dapr_runtime_pubsub_published_total` - Published messages count
- `dapr_runtime_state_store_operation_total` - State store operations

---

## 3. Prometheus + Grafana (Optional)

### Installation via Helm

```bash
# Add Prometheus Helm repository
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus + Grafana stack
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false \
  --set grafana.adminPassword=admin \
  --set prometheus.prometheusSpec.retention=30d \
  --set prometheus.prometheusSpec.storageSpec.volumeClaimTemplate.spec.resources.requests.storage=50Gi

# Verify installation
kubectl get pods -n monitoring
```

### Accessing Prometheus

```bash
# Port-forward Prometheus
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090

# Access Prometheus UI
# Open browser: http://localhost:9090
```

### Accessing Grafana

```bash
# Port-forward Grafana
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80

# Access Grafana UI
# Open browser: http://localhost:3000
# Username: admin
# Password: admin (or the one you set)
```

### ServiceMonitor for Application Metrics

```yaml
# servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: task-service-metrics
  namespace: task-management
  labels:
    app: task-service
spec:
  selector:
    matchLabels:
      app: task-service
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

### ServiceMonitor for Dapr Metrics

```yaml
# dapr-servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: dapr-metrics
  namespace: dapr-system
  labels:
    app: dapr
spec:
  selector:
    matchLabels:
      app: dapr
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

### Grafana Dashboards

#### Import Pre-built Dashboards

```bash
# Dapr Dashboard ID: 19837
# Kubernetes Cluster Monitoring: 7249
# Node Exporter Full: 1860
# PostgreSQL Database: 9628
# Redis Dashboard: 11835
# Kafka Overview: 7589
```

**Import via Grafana UI:**
1. Go to Dashboards → Import
2. Enter dashboard ID
3. Select Prometheus data source
4. Click Import

#### Custom Dashboard for Task Management

```json
{
  "dashboard": {
    "title": "Task Management System",
    "panels": [
      {
        "title": "Total Tasks",
        "targets": [
          {
            "expr": "sum(task_total)"
          }
        ]
      },
      {
        "title": "Tasks Created (Rate)",
        "targets": [
          {
            "expr": "rate(task_created_total[5m])"
          }
        ]
      },
      {
        "title": "API Request Duration (p95)",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
          }
        ]
      },
      {
        "title": "Error Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])"
          }
        ]
      },
      {
        "title": "Dapr Sidecar CPU Usage",
        "targets": [
          {
            "expr": "rate(container_cpu_usage_seconds_total{container=\"daprd\"}[5m])"
          }
        ]
      },
      {
        "title": "Dapr Sidecar Memory Usage",
        "targets": [
          {
            "expr": "container_memory_usage_bytes{container=\"daprd\"}"
          }
        ]
      }
    ]
  }
}
```

### Alerting Rules

```yaml
# prometheus-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: task-management-alerts
  namespace: monitoring
spec:
  groups:
  - name: task-management
    interval: 30s
    rules:
    # High error rate
    - alert: HighErrorRate
      expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "High error rate detected"
        description: "Error rate is {{ $value }} requests/sec"

    # Pod down
    - alert: PodDown
      expr: up{job="task-service"} == 0
      for: 2m
      labels:
        severity: critical
      annotations:
        summary: "Pod is down"
        description: "{{ $labels.pod }} has been down for more than 2 minutes"

    # High CPU usage
    - alert: HighCPUUsage
      expr: rate(container_cpu_usage_seconds_total{container="task-service"}[5m]) > 0.8
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "High CPU usage"
        description: "CPU usage is {{ $value }}%"

    # High memory usage
    - alert: HighMemoryUsage
      expr: container_memory_usage_bytes{container="task-service"} / container_spec_memory_limit_bytes{container="task-service"} > 0.9
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High memory usage"
        description: "Memory usage is {{ $value }}%"

    # Dapr sidecar down
    - alert: DaprSidecarDown
      expr: up{container="daprd"} == 0
      for: 2m
      labels:
        severity: critical
      annotations:
        summary: "Dapr sidecar is down"
        description: "Dapr sidecar in {{ $labels.pod }} is down"

    # High request latency
    - alert: HighRequestLatency
      expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High request latency"
        description: "P95 latency is {{ $value }}s"
```

### AlertManager Configuration

```yaml
# alertmanager-config.yaml
apiVersion: v1
kind: Secret
metadata:
  name: alertmanager-monitoring-kube-prometheus-alertmanager
  namespace: monitoring
type: Opaque
stringData:
  alertmanager.yaml: |
    global:
      resolve_timeout: 5m
      slack_api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'

    route:
      group_by: ['alertname', 'cluster', 'service']
      group_wait: 10s
      group_interval: 10s
      repeat_interval: 12h
      receiver: 'slack-notifications'
      routes:
      - match:
          severity: critical
        receiver: 'slack-critical'
      - match:
          severity: warning
        receiver: 'slack-warnings'

    receivers:
    - name: 'slack-notifications'
      slack_configs:
      - channel: '#alerts'
        title: 'Alert: {{ .GroupLabels.alertname }}'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'

    - name: 'slack-critical'
      slack_configs:
      - channel: '#critical-alerts'
        title: '🚨 Critical Alert: {{ .GroupLabels.alertname }}'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'

    - name: 'slack-warnings'
      slack_configs:
      - channel: '#warnings'
        title: '⚠️ Warning: {{ .GroupLabels.alertname }}'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
```

---

## 4. Application Logs

### kubectl logs

#### Basic Log Viewing

```bash
# Get logs from pod
kubectl logs -n task-management task-service-pod-xyz

# Get logs from specific container
kubectl logs -n task-management task-service-pod-xyz -c task-service

# Get logs from Dapr sidecar
kubectl logs -n task-management task-service-pod-xyz -c daprd

# Follow logs in real-time
kubectl logs -n task-management task-service-pod-xyz -f

# Get logs from previous container instance (after crash)
kubectl logs -n task-management task-service-pod-xyz --previous

# Get logs with timestamps
kubectl logs -n task-management task-service-pod-xyz --timestamps

# Get logs from last hour
kubectl logs -n task-management task-service-pod-xyz --since=1h

# Get last 100 lines
kubectl logs -n task-management task-service-pod-xyz --tail=100

# Get logs from all pods with label
kubectl logs -n task-management -l app=task-service --all-containers=true
```

#### Log Aggregation Script

```bash
#!/bin/bash
# aggregate-logs.sh - Aggregate logs from all pods

NAMESPACE="task-management"
APP_LABEL="app=task-service"
OUTPUT_DIR="./logs"

mkdir -p $OUTPUT_DIR

# Get all pods
PODS=$(kubectl get pods -n $NAMESPACE -l $APP_LABEL -o jsonpath='{.items[*].metadata.name}')

for POD in $PODS; do
  echo "Collecting logs from $POD..."

  # Application logs
  kubectl logs -n $NAMESPACE $POD -c task-service > "$OUTPUT_DIR/${POD}-app.log"

  # Dapr sidecar logs
  kubectl logs -n $NAMESPACE $POD -c daprd > "$OUTPUT_DIR/${POD}-dapr.log"
done

echo "✅ Logs collected in $OUTPUT_DIR"
```

### Loki for Centralized Logging

#### Installation

```bash
# Add Grafana Loki Helm repository
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install Loki stack (Loki + Promtail + Grafana)
helm install loki grafana/loki-stack \
  --namespace logging \
  --create-namespace \
  --set grafana.enabled=true \
  --set prometheus.enabled=true \
  --set promtail.enabled=true \
  --set loki.persistence.enabled=true \
  --set loki.persistence.size=50Gi

# Verify installation
kubectl get pods -n logging
```

#### Accessing Loki via Grafana

```bash
# Port-forward Grafana
kubectl port-forward -n logging svc/loki-grafana 3000:80

# Get Grafana admin password
kubectl get secret -n logging loki-grafana -o jsonpath="{.data.admin-password}" | base64 --decode

# Access Grafana
# Open browser: http://localhost:3000
# Username: admin
# Password: [from above command]
```

#### Loki Data Source Configuration

Loki is automatically configured as a data source in Grafana when installed via loki-stack.

**Manual configuration:**
1. Go to Configuration → Data Sources
2. Add Loki data source
3. URL: `http://loki:3100`
4. Save & Test

#### LogQL Queries

```logql
# Get all logs from namespace
{namespace="task-management"}

# Get logs from specific app
{namespace="task-management", app="task-service"}

# Get logs from Dapr sidecar
{namespace="task-management", container="daprd"}

# Filter logs by level
{namespace="task-management"} |= "ERROR"

# Filter logs with regex
{namespace="task-management"} |~ "error|exception|failed"

# Get logs from last hour
{namespace="task-management"} [1h]

# Count error logs
count_over_time({namespace="task-management"} |= "ERROR" [5m])

# Rate of error logs
rate({namespace="task-management"} |= "ERROR" [5m])

# Parse JSON logs
{namespace="task-management"} | json | level="error"

# Filter by specific field
{namespace="task-management"} | json | user_id="123"

# Aggregate by label
sum by (pod) (count_over_time({namespace="task-management"} [5m]))
```

#### Loki Alerting

```yaml
# loki-alerts.yaml
groups:
  - name: task-management-logs
    interval: 1m
    rules:
      - alert: HighErrorRate
        expr: |
          sum(rate({namespace="task-management"} |= "ERROR" [5m])) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate in logs"
          description: "Error rate is {{ $value }} errors/sec"

      - alert: ApplicationCrash
        expr: |
          count_over_time({namespace="task-management"} |= "panic" [5m]) > 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Application crash detected"
          description: "Panic detected in logs"

      - alert: DaprComponentFailure
        expr: |
          count_over_time({namespace="task-management", container="daprd"} |= "component failed" [5m]) > 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Dapr component failure"
          description: "Dapr component failure detected"
```

### Structured Logging Best Practices

#### Application Logging (Node.js/TypeScript)

```typescript
// logger.ts
import winston from 'winston';

const logger = winston.createLogger({
  level: process.env.LOG_LEVEL || 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.errors({ stack: true }),
    winston.format.json()
  ),
  defaultMeta: {
    service: 'task-service',
    environment: process.env.NODE_ENV
  },
  transports: [
    new winston.transports.Console({
      format: winston.format.combine(
        winston.format.colorize(),
        winston.format.simple()
      )
    })
  ]
});

// Usage
logger.info('Task created', {
  task_id: 123,
  user_id: 'user-456',
  priority: 'high'
});

logger.error('Failed to create task', {
  error: error.message,
  stack: error.stack,
  user_id: 'user-456'
});
```

#### Application Logging (Python/FastAPI)

```python
# logger.py
import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'message': record.getMessage(),
            'service': 'task-service',
            'environment': os.getenv('ENVIRONMENT', 'development')
        }

        if hasattr(record, 'task_id'):
            log_data['task_id'] = record.task_id
        if hasattr(record, 'user_id'):
            log_data['user_id'] = record.user_id

        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)

# Configure logger
logger = logging.getLogger('task-service')
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)

# Usage
logger.info('Task created', extra={'task_id': 123, 'user_id': 'user-456'})
logger.error('Failed to create task', exc_info=True, extra={'user_id': 'user-456'})
```

---

## Complete Monitoring Stack Deployment

### deploy-monitoring.sh

```bash
#!/bin/bash
set -e

echo "🚀 Deploying monitoring stack..."

# Install Prometheus + Grafana
echo "📊 Installing Prometheus + Grafana..."
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set grafana.adminPassword=admin \
  --wait

# Install Loki
echo "📝 Installing Loki..."
helm install loki grafana/loki-stack \
  --namespace logging \
  --create-namespace \
  --set grafana.enabled=false \
  --set promtail.enabled=true \
  --wait

# Install Dapr Dashboard
echo "🎛️ Installing Dapr Dashboard..."
kubectl apply -f https://raw.githubusercontent.com/dapr/dashboard/master/deploy/dashboard.yaml

# Apply ServiceMonitors
echo "🔍 Applying ServiceMonitors..."
kubectl apply -f servicemonitors/

# Apply Prometheus Rules
echo "⚠️ Applying Prometheus Rules..."
kubectl apply -f prometheus-rules.yaml

# Configure Loki data source in Grafana
echo "🔗 Configuring Loki data source..."
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-datasources
  namespace: monitoring
data:
  loki.yaml: |
    apiVersion: 1
    datasources:
    - name: Loki
      type: loki
      access: proxy
      url: http://loki.logging:3100
      isDefault: false
EOF

echo "✅ Monitoring stack deployed successfully!"
echo ""
echo "Access URLs:"
echo "  Prometheus: kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090"
echo "  Grafana: kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80"
echo "  Dapr Dashboard: kubectl port-forward -n dapr-system svc/dapr-dashboard 8080:8080"
echo ""
echo "Grafana credentials:"
echo "  Username: admin"
echo "  Password: admin"
```

---

## Monitoring Checklist

### Daily Checks
- [ ] Review Kubernetes events for warnings
- [ ] Check Dapr Dashboard for component health
- [ ] Review Grafana dashboards for anomalies
- [ ] Check error logs in Loki
- [ ] Verify all pods are running

### Weekly Checks
- [ ] Review resource usage trends
- [ ] Analyze slow queries and API endpoints
- [ ] Check for security vulnerabilities
- [ ] Review and update alerting rules
- [ ] Verify backup and retention policies

### Monthly Checks
- [ ] Review and optimize resource limits
- [ ] Analyze cost and usage patterns
- [ ] Update monitoring dashboards
- [ ] Review incident response procedures
- [ ] Conduct chaos engineering tests

---

## Troubleshooting

### Common Issues

**Issue: Prometheus not scraping metrics**
```bash
# Check ServiceMonitor
kubectl get servicemonitor -n task-management

# Check Prometheus targets
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090
# Open http://localhost:9090/targets
```

**Issue: Grafana dashboard not showing data**
```bash
# Check data source connection
# Grafana → Configuration → Data Sources → Test

# Check Prometheus queries
# Grafana → Explore → Select Prometheus → Run query
```

**Issue: Loki not receiving logs**
```bash
# Check Promtail pods
kubectl get pods -n logging -l app=promtail

# Check Promtail logs
kubectl logs -n logging -l app=promtail

# Test Loki query
kubectl port-forward -n logging svc/loki 3100:3100
curl http://localhost:3100/loki/api/v1/query?query={namespace="task-management"}
```

---

## Best Practices

1. **Use structured logging** (JSON format) for easier parsing
2. **Set appropriate log levels** (DEBUG, INFO, WARN, ERROR)
3. **Include correlation IDs** for distributed tracing
4. **Set up alerts** for critical metrics
5. **Regularly review dashboards** and update as needed
6. **Implement log retention policies** to manage storage
7. **Use sampling** for high-volume logs
8. **Secure monitoring endpoints** with authentication
9. **Monitor the monitors** (meta-monitoring)
10. **Document runbooks** for common alerts

---

## Next Steps

1. Set up distributed tracing with Jaeger or Zipkin
2. Implement custom metrics in application code
3. Create SLO/SLI dashboards
4. Set up on-call rotation and escalation policies
5. Implement automated remediation for common issues
6. Create incident response playbooks
7. Set up cost monitoring and optimization
8. Implement chaos engineering practices
