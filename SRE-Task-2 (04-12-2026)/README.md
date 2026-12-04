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

![Screenshot 1](./Screenshots/1.png)

### Step 2: Verify Prerequisite Tooling

```bash
docker version
kubectl version --client
helm version --short
```

![Screenshot 2](./Screenshots/2.png)

---

## 4. K3d Cluster Setup

### Step 1: Install K3d

```bash
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
k3d version
```

![Screenshot 3](./Screenshots/3.png)

### Step 2: Create the Cluster

```bash
k3d cluster create k3d-sre-lab \
  --servers 1 \
  --agents 0 \
  --k3s-arg "--disable=traefik@server:0"
```
![Screenshot 4](./Screenshots/4.png)

### Step 3: Verify the Cluster

```bash
kubectl get nodes -o wide
kubectl get pods -A
```

![Screenshot 5](./Screenshots/5.png)

---

## 5. Helm Repository Configuration

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm repo list
```

![Screenshot 6](./Screenshots/6.png)

### Create the Monitoring Namespace

```bash
kubectl create namespace monitoring
kubectl get namespaces
```

![Screenshot 7](./Screenshots/7.png)

---

## 6. Loki Deployment

### Step 1: `loki-values.yaml`

Create the file with the provided configuration. This configuration sets `useTestSchema: false` and `volume_enabled: false`, while setting `gateway`, `lokiCanary`, `test`, `chunksCache`, and `resultsCache` to `true`.

![Screenshot 8](./Screenshots/8.png)

### Step 2: Install Loki

```bash
helm upgrade --install loki grafana/loki \
  --namespace monitoring \
  --values loki-values.yaml
```

![Screenshot 9](./Screenshots/9.png)

### Step 3: Verify Loki (Scale Up All Pods)

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

Because all components are enabled, you will see multiple pods spinning up (e.g., `loki-0`, `loki-gateway`, `loki-chunks-cache`, `loki-results-cache`, `loki-canary`, `loki-test`). Confirm they all reach the `Running` state.

![Screenshot 10](./Screenshots/10.png)

---

## 7. Grafana Deployment

### Step 1: `grafana-values.yaml`

Create the file with the provided configuration. This configures Grafana to connect to Loki via port `3100`.

![Screenshot 11](./Screenshots/11.png)

### Step 2: Install Grafana

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

![Screenshot 12](./Screenshots/12.png)

### Step 3: Verify Grafana

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

![Screenshot 13](./Screenshots/13.png)

---

## 8. Grafana Alloy Deployment

### Step 1: `alloy-values.yaml`

Create the file with the provided configuration. It sets up pod discovery, relabels metadata into clean Loki streams, and pushes to Loki on port `3100`.

![Screenshot 14](./Screenshots/14.png)

### Step 2: Install Alloy

```bash
helm upgrade --install alloy grafana/alloy \
  --namespace monitoring \
  --values alloy-values.yaml
```

![Screenshot 15](./Screenshots/15.png)

### Step 3: Verify Alloy

```bash
kubectl get pods -n monitoring
kubectl get daemonsets -n monitoring
```

Confirm the `alloy` DaemonSet has the desired pods ready.

![Screenshot 16](./Screenshots/16.png)

---

## 9. Accessing the Grafana UI

### Step 1: Port Forward

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```

![Screenshot 17](./Screenshots/17.png)

### Step 2: Open in Codespaces

Go to the **Ports** tab, find port `3000`, and click the globe icon to open the forwarded URL.

![Screenshot 18](./Screenshots/18.png)

### Step 3: Log In

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin123` |

![Screenshot 19](./Screenshots/19.png)

![Screenshot 20](./Screenshots/20.png)

---

## 10. Verifying Loki Data Source and Logs

### Step 1: Check Data Sources

Go to **Connections → Data sources**. Confirm both **Prometheus** and **Loki** are listed and configured.

![Screenshot 21](./Screenshots/21.png)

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

![Screenshot 22](./Screenshots/22.png)

### Step 3: Verify Log Ingestion

You should see log lines from various pods (e.g. `alloy`, `loki`, `grafana`). If no logs appear, wait 30–60 seconds for Alloy to discover and ship logs.

![Screenshot 23](./Screenshots/23.png)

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

---

## 13. Cleanup

```bash
k3d cluster delete k3d-sre-lab
```

![Screenshot 24](./Screenshots/24.png)

---

## 14. Conclusion

This lab successfully demonstrated how to deploy Loki, Grafana, and Grafana Alloy inside a K3d Kubernetes cluster running in GitHub Codespaces.

Loki was configured in monolithic mode with the test schema and volume limits disabled, while all auxiliary components (gateway, caches, canary, and tests) were scaled up and enabled. Grafana Alloy was deployed as a DaemonSet to collect pod logs, relabel metadata, and forward them to Loki. Grafana was integrated with both Prometheus and Loki, and logs were verified using LogQL queries in Explore.

The environment provides a complete lightweight logging stack suitable for development, testing, and learning SRE monitoring workflows.

---

**Tools used:** K3d | K3s | Kubernetes | Helm | Loki | Grafana Alloy | Grafana | GitHub Codespaces
