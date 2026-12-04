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
- Configuring Loki to disable test schema and volume limits, while enabling all other components (gateway, caches, canary, and tests).
- Deploying Grafana and configuring Loki as a log data source.
- Deploying Grafana Alloy as a DaemonSet to collect Kubernetes pod logs and ship them to Loki.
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
            L["Loki (with Gateway & Caches)"]
            G["Grafana"]
        end
    end

    PODS["Kubernetes Pod Logs"] -->|"stdout/stderr"| A
    A -->|"Loki Push API (Port 3100)"| L
    G -->|"LogQL queries"| L
    U["User / Browser"] -->|"Port Forwarding"| G
```

### Logging Workflow

1. Kubernetes pods write logs to stdout/stderr.
2. Grafana Alloy runs as a DaemonSet on each node, discovering pods via the Kubernetes API.
3. Alloy relabels the metadata to create clean Loki labels (`namespace`, `pod`, `container`, `job`).
4. Alloy forwards logs to Loki on port 3100.
5. Loki stores logs as chunks and indexes them.
6. Grafana connects to Loki as a data source.
7. Users query logs using LogQL in Grafana Explore.

---

## 3. Environment and Prerequisites

| Requirement | Configuration |
|---|---|
| Development environment | GitHub Codespaces |
| Codespace machine type | 4 GB RAM (2-core) or higher |
| Container runtime | Docker |
| Kubernetes distribution | K3s |
| Kubernetes cluster manager | K3d |
| Kubernetes CLI | kubectl |
| Package manager | Helm |
| Log aggregation | Loki |
| Log collector | Grafana Alloy |
| Visualization | Grafana |

> **Note:** Enabling all Loki components (gateway, caches, canary, test) requires significant memory. If pods stay in `Pending` or `CrashLoopBackOff` due to OOM (Out of Memory), restart Codespaces with an 8 GB machine type and recreate the cluster.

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

Create the file with the provided configuration. This configuration sets `useTestSchema: false` and `volume_enabled: false`, while setting `gateway`, `lokiCanary`, `test`, `chunksCache`, and `resultsCache` to `true`.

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

### Step 3: Verify Loki (Scale Up All Pods)

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

Because all components are enabled, you will see multiple pods spinning up (e.g., `loki-0`, `loki-gateway`, `loki-chunks-cache`, `loki-results-cache`, `loki-canary`, `loki-test`). Confirm they all reach the `Running` state.

**📸 SCREENSHOT 11 — Loki pods and services (all components scaled up)**

> `![Screenshot 11](./screenshots/11-loki-pod-service.png)`

---

## 7. Grafana Deployment

### Step 1: `grafana-values.yaml`

Create the file with the provided configuration. This configures Grafana to connect to Loki via port `3100`.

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

Create the file with the provided configuration. It sets up pod discovery, relabels metadata into clean Loki streams, and pushes to Loki on port `3100`.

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

Confirm the `alloy` DaemonSet has the desired pods ready.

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
3. Run a simple LogQL query based on the labels created by Alloy:

```logql
{namespace="monitoring"}
```

Or filter by a specific pod:

```logql
{namespace="monitoring", container="loki"}
```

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
| Pods stuck in `Pending` or `OOMKilled` | Allowing all components (caches, canary, gateway) uses significant memory | Resize Codespace to 8GB or higher and recreate the cluster |
| Loki pod `CrashLoopBackOff` | Missing `schemaConfig` or `useTestSchema` mismatch | Verify `loki.useTestSchema: false` and `loki.schemaConfig` is defined |
| Alloy DaemonSet not ready | Resource limits or node taints | Check `kubectl describe daemonset alloy -n monitoring` |
| Grafana can't connect to Loki | Wrong service URL or port | Ensure URL is `http://loki.monitoring.svc.cluster.local:3100` |
| No logs in Explore | Alloy not shipping or labels wrong | Check Alloy logs: `kubectl logs -n monitoring daemonset/alloy` |

---

## 12. Final Verification Checklist

| Verification | Result |
|---|---|
| K3d cluster created | ☐ |
| Monitoring namespace created | ☐ |
| Loki installed and all pods Running | ☐ |
| Loki `useTestSchema` disabled | ☐ |
| Loki `volume_enabled` disabled | ☐ |
| All other Loki components enabled | ☐ |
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

Loki was configured in monolithic mode with the test schema and volume limits disabled, while all auxiliary components (gateway, caches, canary, and tests) were scaled up and enabled. Grafana Alloy was deployed as a DaemonSet to collect pod logs, relabel metadata, and forward them to Loki. Grafana was integrated with both Prometheus and Loki, and logs were verified using LogQL queries in Explore.

The environment provides a complete lightweight logging stack suitable for development, testing, and learning SRE monitoring workflows.

---

**Tools used:** K3d | K3s | Kubernetes | Helm | Loki | Grafana Alloy | Grafana | GitHub Codespaces
