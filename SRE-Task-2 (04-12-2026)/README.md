# Kubernetes SRE Monitoring Lab: K3d + Loki + Alloy + Grafana

**Author:** `Charantej Akri Byna`
**Repository:** `SRE-Task-2`
**Environment:** GitHub Codespaces
**Date:** `04-12-2026`

---

## 1. Project Overview

This lab extends the previous Prometheus/Grafana environment by adding **Grafana Loki** for log aggregation and **Grafana Alloy** for log collection. The goal is to build a lightweight, end-to-end logging pipeline inside a K3d Kubernetes cluster running in GitHub Codespaces.

The workflow covered:

- Creating a K3d cluster in GitHub Codespaces.
- Deploying Loki in monolithic mode using Helm.
- Configuring Loki to disable test schema and enable production-ready defaults.
- Deploying Grafana and configuring Loki as a log data source.
- Deploying Grafana Alloy to collect Kubernetes pod logs and ship them to Loki.
- Verifying log ingestion and querying through the Grafana UI.

---

## 2. Architecture

| Component | Responsibility |
|---|---|
| K3d | Creates and manages the lightweight Kubernetes cluster |
| Loki | Log aggregation system (monolithic mode) |
| Grafana Alloy | Collects Kubernetes pod logs and forwards them to Loki |
| Grafana | Queries and visualizes logs from Loki |
| Helm | Manages Kubernetes application deployments using charts |

### Architecture Diagram

```mermaid
flowchart TB
    subgraph K3d["K3d Kubernetes Cluster"]
        subgraph Monitoring["monitoring Namespace"]
            A["Grafana Alloy"]
            L["Loki"]
            G["Grafana"]
        end
    end

    PODS["Kubernetes Pod Logs"] -->|"stdout/stderr"| A
    A -->|"Loki Push API"| L
    G -->|"LogQL queries"| L
    U["User / Browser"] -->|"Port Forwarding"| G
```

### Logging Workflow

1. Kubernetes pods write logs to stdout/stderr.
2. Grafana Alloy runs as a DaemonSet on each node, discovering pods and reading their logs.
3. Alloy forwards logs to Loki using the `loki.write` component.
4. Loki stores logs as chunks and indexes them.
5. Grafana connects to Loki as a data source.
6. Users query logs using LogQL in Grafana Explore.

---

## 3. Environment and Prerequisites

| Requirement | Configuration |
|---|---|
| Development environment | GitHub Codespaces |
| Codespace machine type | 4 GB RAM (2-core) |
| Container runtime | Docker |
| Kubernetes distribution | K3s |
| Kubernetes cluster manager | K3d |
| Kubernetes CLI | kubectl |
| Package manager | Helm |
| Log aggregation | Loki |
| Log collector | Grafana Alloy |
| Visualization | Grafana |

> **Note:** A 4 GB Codespace is the minimum. Loki, Grafana, and Alloy together can be resource-intensive. If pods stay in `Pending` or `CrashLoopBackOff`, restart Codespaces with a larger machine type and recreate the cluster.

### Step 1: Create the Codespace

Create a new GitHub repository (e.g. `loki-grafana-lab`), open it in Codespaces, and confirm Docker is available.

**📸 SCREENSHOT 1 — Repository created and Codespace opened**

> `![Screenshot 01](./screenshots/01-codespace-opened.png)`

### Step 2: Verify Prerequisite Tooling

```bash
docker version
kubectl version --client
helm version --short
```

**📸 SCREENSHOT 2 — Tool version outputs**

> `![Screenshot 02](./screenshots/02-tool-versions.png)`

---

## 4. K3d Cluster Setup

### Step 1: Install K3d

```bash
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
k3d version
```

**📸 SCREENSHOT 3 — `k3d version` output**

> `![Screenshot 03](./screenshots/03-k3d-version.png)`

### Step 2: Create the Cluster

```bash
k3d cluster create k3d-sre-lab \
  --servers 1 \
  --agents 0 \
  --k3s-arg "--disable=traefik@server:0"
```

**📸 SCREENSHOT 4 — `k3d cluster create` output**

> `![Screenshot 04](./screenshots/04-k3d-cluster-create.png)`

### Step 3: Verify the Cluster

```bash
kubectl get nodes -o wide
kubectl get pods -A
```

**📸 SCREENSHOT 5 — `kubectl get nodes` (node Ready)**

> `![Screenshot 05](./screenshots/05-kubectl-get-nodes.png)`

**📸 SCREENSHOT 6 — `kubectl get pods -A` (system pods Running)**

> `![Screenshot 06](./screenshots/06-kubectl-get-pods-all.png)`

---

## 5. Helm Repository Configuration

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm repo list
```

**📸 SCREENSHOT 7 — `helm repo list`**

> `![Screenshot 07](./screenshots/07-helm-repo-list.png)`

### Create the Monitoring Namespace

```bash
kubectl create namespace monitoring
kubectl get namespaces
```

**📸 SCREENSHOT 8 — `kubectl get namespaces` with `monitoring`**

> `![Screenshot 08](./screenshots/08-kubectl-get-namespaces.png)`

---

## 6. Loki Deployment

### Step 1: `loki-values.yaml`

Create the file with the following content (see separate file provided):

```yaml
# loki-values.yaml
deploymentMode: SingleBinary
singleBinary:
  replicas: 1
  persistence:
    enabled: false
  extraVolumes:
    - name: loki-data-tmp
      emptyDir: {}
  extraVolumeMounts:
    - name: loki-data-tmp
      mountPath: /var/loki

read:
  replicas: 0
write:
  replicas: 0
backend:
  replicas: 0

gateway:
  enabled: false

test:
  enabled: false

chunksCache:
  enabled: false
resultsCache:
  enabled: false

lokiCanary:
  enabled: false

monitoring:
  selfMonitoring:
    enabled: false
  grafanaAgent:
    installOperator: false

loki:
  useTestSchema: false
  auth_enabled: false
  commonConfig:
    replication_factor: 1
  schemaConfig:
    configs:
      - from: "2024-04-01"
        store: tsdb
        object_store: filesystem
        schema: v13
        index:
          prefix: loki_index_
          period: 24h
  storage:
    type: filesystem
    filesystem:
      chunks_directory: /var/loki/chunks
      rules_directory: /var/loki/rules
  limits_config:
    reject_old_samples: true
    reject_old_samples_max_age: 168h
    volume_enabled: true
    allow_structured_metadata: true

service:
  type: ClusterIP
```

**Key settings explained:**

| Setting | Value | Purpose |
|---|---|---|
| `deploymentMode` | `SingleBinary` | Monolithic mode for lightweight lab |
| `singleBinary.replicas` | `1` | Single replica |
| `test.enabled` | `false` | Disables Helm test pods |
| `loki.useTestSchema` | `false` | Disables test schema; uses production `schemaConfig` |
| `loki.schemaConfig` | v13 / tsdb / filesystem | Production-ready schema |
| `lokiCanary.enabled` | `false` | Disables canary DaemonSet to save resources |
| `chunksCache.enabled` | `false` | Disables cache to save resources |
| `gateway.enabled` | `false` | Disables NGINX gateway; Loki service exposed directly |

**📸 SCREENSHOT 9 — `loki-values.yaml` file contents**

> `![Screenshot 09](./screenshots/09-loki-values-file.png)`

### Step 2: Install Loki

```bash
helm upgrade --install loki grafana/loki \
  --namespace monitoring \
  --values loki-values.yaml
```

**📸 SCREENSHOT 10 — Helm install output for Loki**

> `![Screenshot 10](./screenshots/10-loki-helm-install.png)`

### Step 3: Verify Loki

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

Confirm `loki-0` is `1/1 Running` and the `loki` service exists.

**📸 SCREENSHOT 11 — Loki pod and service**

> `![Screenshot 11](./screenshots/11-loki-pod-service.png)`

---

## 7. Grafana Deployment

### Step 1: `grafana-values.yaml`

Create the file with the following content (see separate file provided):

```yaml
# grafana-values.yaml
replicas: 1

adminUser: admin
adminPassword: admin123

service:
  type: ClusterIP
  port: 80

persistence:
  enabled: false

datasources:
  datasources.yaml:
    apiVersion: 1
    datasources:
      - name: Prometheus
        type: prometheus
        access: proxy
        url: http://prometheus-server.monitoring.svc.cluster.local
        isDefault: true
        editable: true
      - name: Loki
        type: loki
        access: proxy
        url: http://loki.monitoring.svc.cluster.local:3100
        isDefault: false
        editable: true
```

**Key settings:**

| Setting | Purpose |
|---|---|
| `adminPassword` | Lab credentials |
| `datasources` | Configures Prometheus and Loki as data sources |
| `url` (Loki) | Points to Loki service DNS on port 3100 |

**📸 SCREENSHOT 12 — `grafana-values.yaml` file contents**

> `![Screenshot 12](./screenshots/12-grafana-values-file.png)`

### Step 2: Install Grafana

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

**📸 SCREENSHOT 13 — Helm install output for Grafana**

> `![Screenshot 13](./screenshots/13-grafana-helm-install.png)`

### Step 3: Verify Grafana

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

**📸 SCREENSHOT 14 — Grafana pod and service**

> `![Screenshot 14](./screenshots/14-grafana-pod-service.png)`

---

## 8. Grafana Alloy Deployment

### Step 1: `alloy-values.yaml`

Create the file with the following content (see separate file provided):

```yaml
# alloy-values.yaml
alloy:
  configMap:
    content: |
      discovery.kubernetes "pods" {
        role = "pod"
      }

      loki.source.kubernetes "pods" {
        targets    = discovery.kubernetes.pods.targets
        forward_to = [loki.write.default.receiver]
      }

      loki.write "default" {
        endpoint {
          url = "http://loki.monitoring.svc.cluster.local:3100/loki/api/v1/push"
        }
      }

controller:
  type: daemonset
```

**Key settings:**

| Setting | Purpose |
|---|---|
| `discovery.kubernetes "pods"` | Discovers all pods in the cluster |
| `loki.source.kubernetes` | Reads logs from discovered pods |
| `loki.write` | Pushes logs to Loki service DNS |
| `controller.type` | Runs Alloy as a DaemonSet (one per node) |

**📸 SCREENSHOT 15 — `alloy-values.yaml` file contents**

> `![Screenshot 15](./screenshots/15-alloy-values-file.png)`

### Step 2: Install Alloy

```bash
helm upgrade --install alloy grafana/alloy \
  --namespace monitoring \
  --values alloy-values.yaml
```

**📸 SCREENSHOT 16 — Helm install output for Alloy**

> `![Screenshot 16](./screenshots/16-alloy-helm-install.png)`

### Step 3: Verify Alloy

```bash
kubectl get pods -n monitoring
kubectl get daemonsets -n monitoring
```

Confirm `alloy` DaemonSet has desired pods ready.

**📸 SCREENSHOT 17 — Alloy DaemonSet and pod status**

> `![Screenshot 17](./screenshots/17-alloy-daemonset.png)`

---

## 9. Accessing the Grafana UI

### Step 1: Port Forward

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```

**📸 SCREENSHOT 18 — Port forwarding active**

> `![Screenshot 18](./screenshots/18-port-forward-grafana.png)`

### Step 2: Open in Codespaces

Go to the **Ports** tab, find port `3000`, and click the globe icon to open the forwarded URL.

**📸 SCREENSHOT 19 — Ports tab with Grafana URL**

> `![Screenshot 19](./screenshots/19-codespaces-ports-tab.png)`

### Step 3: Log In

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin123` |

**📸 SCREENSHOT 20 — Grafana login page**

> `![Screenshot 20](./screenshots/20-grafana-login.png)`

**📸 SCREENSHOT 21 — Grafana home page**

> `![Screenshot 21](./screenshots/21-grafana-home.png)`

---

## 10. Verifying Loki Data Source and Logs

### Step 1: Check Data Sources

Go to **Connections → Data sources**. Confirm both **Prometheus** and **Loki** are listed and configured.

**📸 SCREENSHOT 22 — Data sources list with Loki**

> `![Screenshot 22](./screenshots/22-grafana-datasources.png)`

### Step 2: Query Logs in Explore

1. Open **Explore** (compass icon).
2. Select **Loki** as the data source.
3. Run a simple LogQL query:

```logql
{job="monitoring/alloy"}
```

Or use the label browser to select a namespace/pod.

**📸 SCREENSHOT 23 — Grafana Explore showing Loki logs**

> `![Screenshot 23](./screenshots/23-grafana-explore-loki.png)`

### Step 3: Verify Log Ingestion

You should see log lines from various pods (e.g. `alloy`, `loki`, `grafana`). If no logs appear, wait 30–60 seconds for Alloy to discover and ship logs.

**📸 SCREENSHOT 24 — Log results confirming ingestion**

> `![Screenshot 24](./screenshots/24-loki-logs-ingested.png)`

---

## 11. Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Loki pod `CrashLoopBackOff` | Missing `schemaConfig` or `useTestSchema` mismatch | Verify `loki.useTestSchema: false` and `loki.schemaConfig` is defined |
| Alloy DaemonSet not ready | Resource limits or node taints | Check `kubectl describe daemonset alloy -n monitoring` |
| Grafana can't connect to Loki | Wrong service URL | Ensure URL is `http://loki.monitoring.svc.cluster.local:3100` |
| No logs in Explore | Alloy not shipping or labels wrong | Check Alloy logs: `kubectl logs -n monitoring daemonset/alloy` |
| `test.enabled` still creates test pods | Old chart values cached | Run `helm upgrade` with `--reuse-values` or check `helm get values` |

---

## 12. Final Verification Checklist

| Verification | Result |
|---|---|
| K3d cluster created | ☐ |
| Monitoring namespace created | ☐ |
| Loki installed and pod Running | ☐ |
| Loki `useTestSchema` disabled | ☐ |
| Loki `test.enabled` disabled | ☐ |
| Grafana installed and pod Running | ☐ |
| Grafana Loki data source configured | ☐ |
| Alloy DaemonSet installed and ready | ☐ |
| Logs visible in Grafana Explore | ☐ |
| Port forwarding to Grafana works | ☐ |

**📸 SCREENSHOT 25 — Final state: `kubectl get pods -n monitoring` and Grafana Explore logs**

> `![Screenshot 25](./screenshots/25-final-state.png)`

---

## 13. Cleanup

```bash
k3d cluster delete k3d-sre-lab
```

---

## 14. Conclusion

This lab successfully demonstrated how to deploy Loki, Grafana, and Grafana Alloy inside a K3d Kubernetes cluster running in GitHub Codespaces.

Loki was configured in monolithic mode with production-ready schema settings and test schema disabled. Grafana Alloy was deployed as a DaemonSet to collect pod logs and forward them to Loki. Grafana was integrated with both Prometheus and Loki, and logs were verified using LogQL queries in Explore.

The environment provides a complete lightweight logging stack suitable for development, testing, and learning SRE monitoring workflows.

---

**Tools used:** K3d | K3s | Kubernetes | Helm | Loki | Grafana Alloy | Grafana | GitHub Codespaces
