# GitHub Actions CI/CD Pipeline Skill

A comprehensive CI/CD pipeline using GitHub Actions for automated testing, building, and deploying the task management system to multiple environments (Minikube staging, cloud production) with health checks.

## Purpose

Automate the entire software delivery lifecycle from code commit to production deployment with automated testing, Docker image building, multi-environment deployment, and intelligent health checks using kubectl-ai and kagent.

## Pipeline Overview

### Jobs
1. **Test** - Run unit tests, integration tests, and linting
2. **Build & Push** - Build Docker images and push to container registry
3. **Deploy to Minikube (Staging)** - Deploy to local Minikube for staging validation
4. **Deploy to Production** - Deploy to cloud Kubernetes (AKS/GKE/OKE)
5. **Health Checks** - Run kubectl-ai and kagent health checks

---

## Complete CI/CD Workflow

### .github/workflows/ci-cd.yml

```yaml
name: CI/CD Pipeline

on:
  push:
    branches:
      - main
      - develop
  pull_request:
    branches:
      - main
      - develop
  workflow_dispatch:
    inputs:
      environment:
        description: 'Deployment environment'
        required: true
        default: 'staging'
        type: choice
        options:
          - staging
          - production

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}
  NODE_VERSION: '18'
  PYTHON_VERSION: '3.11'

jobs:
  # ============================================
  # Job 1: Test
  # ============================================
  test:
    name: Run Tests
    runs-on: ubuntu-latest

    strategy:
      matrix:
        service: [frontend, backend]

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Node.js (Frontend)
        if: matrix.service == 'frontend'
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Set up Python (Backend)
        if: matrix.service == 'backend'
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'

      - name: Install dependencies (Frontend)
        if: matrix.service == 'frontend'
        working-directory: ./frontend
        run: |
          npm ci
          npm install --save-dev @types/node

      - name: Install dependencies (Backend)
        if: matrix.service == 'backend'
        working-directory: ./backend
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run linting (Frontend)
        if: matrix.service == 'frontend'
        working-directory: ./frontend
        run: |
          npm run lint
          npm run type-check

      - name: Run linting (Backend)
        if: matrix.service == 'backend'
        working-directory: ./backend
        run: |
          pip install flake8 black mypy
          flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
          black --check .
          mypy . --ignore-missing-imports

      - name: Run unit tests (Frontend)
        if: matrix.service == 'frontend'
        working-directory: ./frontend
        run: npm run test:unit -- --coverage

      - name: Run unit tests (Backend)
        if: matrix.service == 'backend'
        working-directory: ./backend
        run: pytest tests/unit --cov=. --cov-report=xml --cov-report=term

      - name: Run integration tests (Backend)
        if: matrix.service == 'backend'
        working-directory: ./backend
        run: pytest tests/integration --cov=. --cov-report=xml --cov-report=term

      - name: Upload coverage reports
        uses: codecov/codecov-action@v4
        with:
          files: ./**/coverage.xml
          flags: ${{ matrix.service }}
          name: ${{ matrix.service }}-coverage

      - name: Test summary
        run: |
          echo "✅ Tests passed for ${{ matrix.service }}"

  # ============================================
  # Job 2: Build & Push Docker Images
  # ============================================
  build:
    name: Build & Push Docker Images
    runs-on: ubuntu-latest
    needs: test
    if: github.event_name == 'push' || github.event_name == 'workflow_dispatch'

    permissions:
      contents: read
      packages: write

    strategy:
      matrix:
        service: [frontend, backend]

    outputs:
      frontend-tag: ${{ steps.meta-frontend.outputs.tags }}
      backend-tag: ${{ steps.meta-backend.outputs.tags }}

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Log in to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Extract metadata (Frontend)
        id: meta-frontend
        if: matrix.service == 'frontend'
        uses: docker/metadata-action@v5
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-frontend
          tags: |
            type=ref,event=branch
            type=ref,event=pr
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=sha,prefix={{branch}}-
            type=raw,value=latest,enable={{is_default_branch}}

      - name: Extract metadata (Backend)
        id: meta-backend
        if: matrix.service == 'backend'
        uses: docker/metadata-action@v5
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-backend
          tags: |
            type=ref,event=branch
            type=ref,event=pr
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=sha,prefix={{branch}}-
            type=raw,value=latest,enable={{is_default_branch}}

      - name: Build and push Docker image (Frontend)
        if: matrix.service == 'frontend'
        uses: docker/build-push-action@v5
        with:
          context: ./frontend
          file: ./frontend/Dockerfile
          push: true
          tags: ${{ steps.meta-frontend.outputs.tags }}
          labels: ${{ steps.meta-frontend.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
          build-args: |
            NODE_ENV=production
            NEXT_PUBLIC_API_URL=${{ secrets.API_URL }}

      - name: Build and push Docker image (Backend)
        if: matrix.service == 'backend'
        uses: docker/build-push-action@v5
        with:
          context: ./backend
          file: ./backend/Dockerfile
          push: true
          tags: ${{ steps.meta-backend.outputs.tags }}
          labels: ${{ steps.meta-backend.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

      - name: Image digest
        run: echo "Image pushed with digest ${{ steps.docker_build.outputs.digest }}"

  # ============================================
  # Job 3: Deploy to Minikube (Staging)
  # ============================================
  deploy-staging:
    name: Deploy to Minikube (Staging)
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/develop' || github.event.inputs.environment == 'staging'

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Start Minikube
        uses: medyagh/setup-minikube@latest
        with:
          kubernetes-version: 'v1.28.0'
          driver: docker
          cpus: 2
          memory: 4096

      - name: Verify Minikube
        run: |
          kubectl cluster-info
          kubectl get nodes

      - name: Install Dapr on Minikube
        run: |
          wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash
          dapr init -k --wait
          dapr status -k

      - name: Create namespace
        run: kubectl create namespace staging --dry-run=client -o yaml | kubectl apply -f -

      - name: Create secrets
        run: |
          kubectl create secret generic app-secrets \
            --namespace staging \
            --from-literal=COHERE_API_KEY=${{ secrets.COHERE_API_KEY }} \
            --from-literal=JWT_SECRET=${{ secrets.JWT_SECRET }} \
            --dry-run=client -o yaml | kubectl apply -f -

      - name: Apply Dapr components
        run: |
          kubectl apply -f components/ -n staging
          kubectl apply -f subscriptions/ -n staging

      - name: Install Helm
        uses: azure/setup-helm@v3
        with:
          version: 'v3.13.0'

      - name: Deploy with Helm
        run: |
          helm upgrade --install task-management ./helm \
            --namespace staging \
            --values ./helm/values-staging.yaml \
            --set image.tag=${{ github.sha }} \
            --wait \
            --timeout 5m

      - name: Wait for deployment
        run: |
          kubectl wait --for=condition=ready pod \
            -l app=task-management \
            -n staging \
            --timeout=300s

      - name: Get deployment status
        run: |
          kubectl get pods -n staging
          kubectl get svc -n staging
          kubectl get ingress -n staging

      - name: Run smoke tests
        run: |
          # Port-forward to test service
          kubectl port-forward -n staging svc/task-management 8080:80 &
          sleep 5

          # Test health endpoint
          curl -f http://localhost:8080/health || exit 1

          echo "✅ Staging deployment successful"

  # ============================================
  # Job 4: Deploy to Production (Cloud K8s)
  # ============================================
  deploy-production:
    name: Deploy to Production
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/main' || github.event.inputs.environment == 'production'
    environment:
      name: production
      url: https://tasks.example.com

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up kubectl
        uses: azure/setup-kubectl@v3
        with:
          version: 'v1.28.0'

      - name: Configure kubectl (Azure AKS)
        if: vars.CLOUD_PROVIDER == 'azure'
        uses: azure/aks-set-context@v3
        with:
          resource-group: ${{ secrets.AZURE_RESOURCE_GROUP }}
          cluster-name: ${{ secrets.AZURE_CLUSTER_NAME }}
          creds: ${{ secrets.AZURE_CREDENTIALS }}

      - name: Configure kubectl (Google GKE)
        if: vars.CLOUD_PROVIDER == 'gcp'
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_CREDENTIALS }}

      - name: Get GKE credentials
        if: vars.CLOUD_PROVIDER == 'gcp'
        uses: google-github-actions/get-gke-credentials@v2
        with:
          cluster_name: ${{ secrets.GKE_CLUSTER_NAME }}
          location: ${{ secrets.GKE_REGION }}

      - name: Configure kubectl (Oracle OKE)
        if: vars.CLOUD_PROVIDER == 'oracle'
        run: |
          mkdir -p ~/.kube
          echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > ~/.kube/config
          chmod 600 ~/.kube/config

      - name: Verify cluster connection
        run: |
          kubectl cluster-info
          kubectl get nodes

      - name: Install Helm
        uses: azure/setup-helm@v3
        with:
          version: 'v3.13.0'

      - name: Create namespace
        run: kubectl create namespace production --dry-run=client -o yaml | kubectl apply -f -

      - name: Create secrets
        run: |
          kubectl create secret generic kafka-credentials \
            --namespace production \
            --from-literal=username=${{ secrets.KAFKA_USERNAME }} \
            --from-literal=password=${{ secrets.KAFKA_PASSWORD }} \
            --dry-run=client -o yaml | kubectl apply -f -

          kubectl create secret generic postgres-credentials \
            --namespace production \
            --from-literal=connectionString="${{ secrets.POSTGRES_CONNECTION_STRING }}" \
            --dry-run=client -o yaml | kubectl apply -f -

          kubectl create secret generic app-secrets \
            --namespace production \
            --from-literal=COHERE_API_KEY=${{ secrets.COHERE_API_KEY }} \
            --from-literal=JWT_SECRET=${{ secrets.JWT_SECRET }} \
            --dry-run=client -o yaml | kubectl apply -f -

      - name: Apply Dapr components
        run: |
          kubectl apply -f components/ -n production
          kubectl apply -f subscriptions/ -n production

      - name: Deploy with Helm
        run: |
          helm upgrade --install task-management ./helm \
            --namespace production \
            --values ./helm/values-prod.yaml \
            --set image.tag=${{ github.sha }} \
            --set ingress.hosts[0].host=${{ secrets.PRODUCTION_DOMAIN }} \
            --wait \
            --timeout 10m

      - name: Wait for deployment
        run: |
          kubectl wait --for=condition=ready pod \
            -l app=task-management \
            -n production \
            --timeout=600s

      - name: Get deployment status
        run: |
          kubectl get pods -n production
          kubectl get svc -n production
          kubectl get ingress -n production

      - name: Deployment summary
        run: |
          echo "✅ Production deployment successful"
          echo "🌐 Application URL: https://${{ secrets.PRODUCTION_DOMAIN }}"

  # ============================================
  # Job 5: Health Checks (kubectl-ai & kagent)
  # ============================================
  health-checks:
    name: Run Health Checks
    runs-on: ubuntu-latest
    needs: [deploy-staging, deploy-production]
    if: always() && (needs.deploy-staging.result == 'success' || needs.deploy-production.result == 'success')

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up kubectl
        uses: azure/setup-kubectl@v3
        with:
          version: 'v1.28.0'

      - name: Configure kubectl (determine environment)
        run: |
          if [ "${{ needs.deploy-production.result }}" == "success" ]; then
            echo "ENVIRONMENT=production" >> $GITHUB_ENV
            echo "NAMESPACE=production" >> $GITHUB_ENV
          else
            echo "ENVIRONMENT=staging" >> $GITHUB_ENV
            echo "NAMESPACE=staging" >> $GITHUB_ENV
          fi

      - name: Configure kubectl for environment
        run: |
          # Configure based on environment
          if [ "${{ env.ENVIRONMENT }}" == "production" ]; then
            # Production cluster config
            if [ "${{ vars.CLOUD_PROVIDER }}" == "azure" ]; then
              az aks get-credentials \
                --resource-group ${{ secrets.AZURE_RESOURCE_GROUP }} \
                --name ${{ secrets.AZURE_CLUSTER_NAME }}
            elif [ "${{ vars.CLOUD_PROVIDER }}" == "gcp" ]; then
              gcloud container clusters get-credentials \
                ${{ secrets.GKE_CLUSTER_NAME }} \
                --region ${{ secrets.GKE_REGION }}
            elif [ "${{ vars.CLOUD_PROVIDER }}" == "oracle" ]; then
              echo "${{ secrets.OKE_KUBECONFIG }}" | base64 -d > ~/.kube/config
            fi
          else
            # Staging (Minikube) - already configured in deploy-staging job
            echo "Using staging cluster configuration"
          fi

      - name: Install kubectl-ai
        run: |
          # Install kubectl-ai plugin
          curl -LO https://github.com/sozercan/kubectl-ai/releases/latest/download/kubectl-ai_linux_amd64.tar.gz
          tar -xzf kubectl-ai_linux_amd64.tar.gz
          sudo mv kubectl-ai /usr/local/bin/
          chmod +x /usr/local/bin/kubectl-ai

      - name: Install kagent
        run: |
          # Install kagent CLI
          curl -LO https://github.com/kagent/kagent/releases/latest/download/kagent_linux_amd64.tar.gz
          tar -xzf kagent_linux_amd64.tar.gz
          sudo mv kagent /usr/local/bin/
          chmod +x /usr/local/bin/kagent

      - name: Run kubectl-ai health checks
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          echo "🔍 Running kubectl-ai health checks..."

          # Check pod health
          kubectl-ai "Are all pods in namespace ${{ env.NAMESPACE }} healthy?" || true

          # Check resource usage
          kubectl-ai "What is the CPU and memory usage of pods in namespace ${{ env.NAMESPACE }}?" || true

          # Check for errors
          kubectl-ai "Are there any errors or warnings in namespace ${{ env.NAMESPACE }}?" || true

          # Check Dapr sidecars
          kubectl-ai "Are all Dapr sidecars running correctly in namespace ${{ env.NAMESPACE }}?" || true

      - name: Run kagent health checks
        run: |
          echo "🤖 Running kagent health checks..."

          # Initialize kagent
          kagent init --namespace ${{ env.NAMESPACE }}

          # Run health check
          kagent health-check --namespace ${{ env.NAMESPACE }} || true

          # Check deployment status
          kagent check deployment task-management --namespace ${{ env.NAMESPACE }} || true

          # Check service connectivity
          kagent check service task-management --namespace ${{ env.NAMESPACE }} || true

          # Check ingress configuration
          kagent check ingress task-management --namespace ${{ env.NAMESPACE }} || true

      - name: Run custom health checks
        run: |
          echo "🏥 Running custom health checks..."

          # Check pod status
          UNHEALTHY_PODS=$(kubectl get pods -n ${{ env.NAMESPACE }} \
            --field-selector=status.phase!=Running \
            -o jsonpath='{.items[*].metadata.name}')

          if [ -n "$UNHEALTHY_PODS" ]; then
            echo "⚠️ Unhealthy pods found: $UNHEALTHY_PODS"
            exit 1
          else
            echo "✅ All pods are healthy"
          fi

          # Check Dapr components
          DAPR_COMPONENTS=$(kubectl get components -n ${{ env.NAMESPACE }} -o json | \
            jq -r '.items[] | select(.status.conditions[].status != "True") | .metadata.name')

          if [ -n "$DAPR_COMPONENTS" ]; then
            echo "⚠️ Unhealthy Dapr components: $DAPR_COMPONENTS"
            exit 1
          else
            echo "✅ All Dapr components are healthy"
          fi

          # Check service endpoints
          kubectl get endpoints -n ${{ env.NAMESPACE }}

          # Check ingress
          kubectl get ingress -n ${{ env.NAMESPACE }}

      - name: Run application health check
        run: |
          echo "🌐 Testing application endpoints..."

          if [ "${{ env.ENVIRONMENT }}" == "production" ]; then
            # Production health check
            HEALTH_URL="https://${{ secrets.PRODUCTION_DOMAIN }}/health"
          else
            # Staging health check (port-forward)
            kubectl port-forward -n ${{ env.NAMESPACE }} svc/task-management 8080:80 &
            sleep 5
            HEALTH_URL="http://localhost:8080/health"
          fi

          # Test health endpoint
          RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" $HEALTH_URL)

          if [ "$RESPONSE" == "200" ]; then
            echo "✅ Application health check passed"
          else
            echo "❌ Application health check failed (HTTP $RESPONSE)"
            exit 1
          fi

      - name: Generate health report
        if: always()
        run: |
          echo "# Health Check Report" > health-report.md
          echo "" >> health-report.md
          echo "**Environment:** ${{ env.ENVIRONMENT }}" >> health-report.md
          echo "**Namespace:** ${{ env.NAMESPACE }}" >> health-report.md
          echo "**Timestamp:** $(date -u +"%Y-%m-%d %H:%M:%S UTC")" >> health-report.md
          echo "" >> health-report.md

          echo "## Pod Status" >> health-report.md
          kubectl get pods -n ${{ env.NAMESPACE }} >> health-report.md
          echo "" >> health-report.md

          echo "## Service Status" >> health-report.md
          kubectl get svc -n ${{ env.NAMESPACE }} >> health-report.md
          echo "" >> health-report.md

          echo "## Dapr Components" >> health-report.md
          kubectl get components -n ${{ env.NAMESPACE }} >> health-report.md
          echo "" >> health-report.md

          cat health-report.md

      - name: Upload health report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: health-report-${{ env.ENVIRONMENT }}
          path: health-report.md

      - name: Health check summary
        run: |
          echo "✅ Health checks completed for ${{ env.ENVIRONMENT }}"

  # ============================================
  # Job 6: Notify
  # ============================================
  notify:
    name: Send Notifications
    runs-on: ubuntu-latest
    needs: [test, build, deploy-staging, deploy-production, health-checks]
    if: always()

    steps:
      - name: Determine status
        id: status
        run: |
          if [ "${{ needs.test.result }}" == "failure" ] || \
             [ "${{ needs.build.result }}" == "failure" ] || \
             [ "${{ needs.deploy-staging.result }}" == "failure" ] || \
             [ "${{ needs.deploy-production.result }}" == "failure" ] || \
             [ "${{ needs.health-checks.result }}" == "failure" ]; then
            echo "status=failure" >> $GITHUB_OUTPUT
            echo "emoji=❌" >> $GITHUB_OUTPUT
          else
            echo "status=success" >> $GITHUB_OUTPUT
            echo "emoji=✅" >> $GITHUB_OUTPUT
          fi

      - name: Send Slack notification
        if: always()
        uses: slackapi/slack-github-action@v1
        with:
          webhook-url: ${{ secrets.SLACK_WEBHOOK_URL }}
          payload: |
            {
              "text": "${{ steps.status.outputs.emoji }} CI/CD Pipeline ${{ steps.status.outputs.status }}",
              "blocks": [
                {
                  "type": "section",
                  "text": {
                    "type": "mrkdwn",
                    "text": "*CI/CD Pipeline ${{ steps.status.outputs.status }}*\n\n*Repository:* ${{ github.repository }}\n*Branch:* ${{ github.ref_name }}\n*Commit:* ${{ github.sha }}\n*Author:* ${{ github.actor }}"
                  }
                },
                {
                  "type": "section",
                  "fields": [
                    {
                      "type": "mrkdwn",
                      "text": "*Test:* ${{ needs.test.result }}"
                    },
                    {
                      "type": "mrkdwn",
                      "text": "*Build:* ${{ needs.build.result }}"
                    },
                    {
                      "type": "mrkdwn",
                      "text": "*Deploy Staging:* ${{ needs.deploy-staging.result }}"
                    },
                    {
                      "type": "mrkdwn",
                      "text": "*Deploy Production:* ${{ needs.deploy-production.result }}"
                    },
                    {
                      "type": "mrkdwn",
                      "text": "*Health Checks:* ${{ needs.health-checks.result }}"
                    }
                  ]
                },
                {
                  "type": "actions",
                  "elements": [
                    {
                      "type": "button",
                      "text": {
                        "type": "plain_text",
                        "text": "View Workflow"
                      },
                      "url": "${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"
                    }
                  ]
                }
              ]
            }
```

---

## Separate Workflow Files (Alternative Structure)

### .github/workflows/test.yml

```yaml
name: Test

on:
  pull_request:
    branches: [main, develop]
  push:
    branches: [main, develop]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        service: [frontend, backend]
    steps:
      # ... test steps from main workflow ...
```

### .github/workflows/build.yml

```yaml
name: Build & Push

on:
  push:
    branches: [main, develop]
    tags: ['v*']

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      # ... build steps from main workflow ...
```

### .github/workflows/deploy-staging.yml

```yaml
name: Deploy to Staging

on:
  push:
    branches: [develop]
  workflow_dispatch:

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      # ... staging deployment steps ...
```

### .github/workflows/deploy-production.yml

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      # ... production deployment steps ...
```

---

## Required GitHub Secrets

### Repository Secrets

```bash
# Container Registry
GITHUB_TOKEN  # Automatically provided

# Cloud Provider Credentials
AZURE_CREDENTIALS
AZURE_RESOURCE_GROUP
AZURE_CLUSTER_NAME

GCP_CREDENTIALS
GKE_CLUSTER_NAME
GKE_REGION

OKE_KUBECONFIG

# Application Secrets
COHERE_API_KEY
JWT_SECRET
OPENAI_API_KEY  # For kubectl-ai

# Database & Services
POSTGRES_CONNECTION_STRING
KAFKA_USERNAME
KAFKA_PASSWORD
REDIS_PASSWORD

# Domain & Ingress
PRODUCTION_DOMAIN

# Notifications
SLACK_WEBHOOK_URL
```

### Repository Variables

```bash
CLOUD_PROVIDER=azure  # or gcp, oracle
```

---

## Local Testing

### Test workflow locally with act

```bash
# Install act
curl https://raw.githubusercontent.com/nektos/act/master/install.sh | sudo bash

# Run workflow locally
act -j test

# Run specific job
act -j build

# Run with secrets
act -j deploy-staging --secret-file .secrets
```

---

## Best Practices

1. **Use matrix strategy** for parallel testing
2. **Cache dependencies** to speed up builds
3. **Use environments** for production deployments with approvals
4. **Implement health checks** before marking deployment as successful
5. **Send notifications** on failures
6. **Use semantic versioning** for Docker image tags
7. **Implement rollback** mechanisms
8. **Monitor pipeline metrics** (duration, success rate)
9. **Use reusable workflows** for common tasks
10. **Secure secrets** with GitHub Secrets and environment protection

---

## Monitoring & Observability

### Pipeline Metrics Dashboard

Create a GitHub Actions dashboard to track:
- Build success rate
- Average build duration
- Deployment frequency
- Mean time to recovery (MTTR)
- Change failure rate

### Alerts

Set up alerts for:
- Failed deployments
- Long-running pipelines
- Health check failures
- Security vulnerabilities in dependencies

---

## Troubleshooting

### Common Issues

**Issue: Tests failing intermittently**
```yaml
# Add retry logic
- name: Run tests with retry
  uses: nick-invision/retry@v2
  with:
    timeout_minutes: 10
    max_attempts: 3
    command: npm test
```

**Issue: Docker build timeout**
```yaml
# Increase timeout and use cache
- name: Build Docker image
  uses: docker/build-push-action@v5
  with:
    cache-from: type=gha
    cache-to: type=gha,mode=max
  timeout-minutes: 30
```

**Issue: Kubectl connection timeout**
```yaml
# Add connection verification
- name: Verify cluster connection
  run: |
    kubectl cluster-info
    kubectl get nodes
  timeout-minutes: 5
```

---

## Security Considerations

1. **Scan Docker images** for vulnerabilities
2. **Use least privilege** for service accounts
3. **Rotate secrets** regularly
4. **Enable branch protection** rules
5. **Require code review** before merging
6. **Use signed commits**
7. **Implement SAST/DAST** scanning
8. **Audit pipeline logs** regularly

---

## Next Steps

1. Set up branch protection rules
2. Configure required status checks
3. Implement automated rollback
4. Add performance testing
5. Set up canary deployments
6. Implement blue-green deployment strategy
7. Add chaos engineering tests
8. Configure auto-scaling based on metrics
