# Kubernetes SRE Monitoring Lab — Prometheus & Grafana on K3d

**Author:** `Charantej Akri Byna`
**Repository:** `SRE-tasks`
**Environment:** GitHub Codespaces
**Date:** `02-12-2026`

---

## 1. Project Overview

This document records my hands-on implementation of a lightweight Kubernetes monitoring lab. The environment is built inside GitHub Codespaces using **K3d** (K3s in Docker) as the Kubernetes cluster, **Prometheus** for metric collection and storage, and **Grafana** for visualization.

The lab covers the full basic monitoring workflow:

- Creating a Kubernetes cluster with K3d
- Deploying Prometheus with Helm
- Collecting node-level metrics with Node Exporter
- Collecting Kubernetes object metrics with Kube State Metrics
- Deploying Grafana with Helm
- Connecting Grafana to Prometheus as a data source
- Validating metrics with PromQL queries in Grafana Explore

### Objectives

1. Create a lightweight Kubernetes cluster using K3d.
2. Deploy Prometheus using Helm.
3. Configure Node Exporter to expose node-level metrics.
4. Configure Kube State Metrics to expose Kubernetes object metrics.
5. Deploy Grafana using Helm.
6. Integrate Grafana with Prometheus as its data source.
7. Validate metric collection using PromQL queries through Grafana.
8. Understand the basic monitoring architecture and component interactions.

---

## 2. Architecture

| Component | Responsibility |
|---|---|
| K3d | Creates and manages the lightweight Kubernetes cluster |
| K3s | Lightweight Kubernetes distribution running inside K3d |
| Prometheus | Collects and stores time-series metrics |
| Node Exporter | Exposes host-level metrics such as CPU, memory and disk |
| Kube State Metrics | Exposes Kubernetes object-state metrics |
| Grafana | Queries and visualizes metrics collected by Prometheus |
| Helm | Manages Kubernetes application deployments using charts |

### Architecture Diagram

```mermaid
flowchart TB
    subgraph K3d["K3d Kubernetes Cluster"]
        subgraph Monitoring["Monitoring Namespace"]
            NE["Node Exporter"]
            KSM["Kube State Metrics"]
            P["Prometheus Server"]
            G["Grafana"]
        end
    end

    NE -->|"Node metrics"| P
    KSM -->|"Kubernetes object metrics"| P
    P -->|"PromQL queries"| G

    U["User / Browser"] -->|"Port Forwarding"| G
```

### Monitoring Workflow

1. Node Exporter exposes host-level metrics.
2. Kube State Metrics exposes information about Kubernetes resources (pods, deployments, nodes).
3. Prometheus periodically scrapes metrics from its configured targets.
4. Prometheus stores the collected metrics as time-series data.
5. Grafana connects to Prometheus using its internal Kubernetes service DNS.
6. Users query and visualize the metrics through Grafana.

---

## 3. Environment and Prerequisites

| Requirement | Configuration |
|---|---|
| Development environment | GitHub Codespaces |
| Codespace machine type | 4 GB RAM (2-core) |
| Version control | Git / GitHub |
| Container runtime | Docker |
| Kubernetes distribution | K3s |
| Kubernetes cluster manager | K3d |
| Kubernetes CLI | kubectl |
| Package manager | Helm |
| Monitoring tool | Prometheus |
| Visualization tool | Grafana |

> **Note:** A 4 GB Codespace works for this lab, but Prometheus and Grafana together can be tight. If any pod stays in `Pending` or `CrashLoopBackOff`, switch the Codespace to a larger machine type and recreate the cluster.

### Step 1: Create the Codespace

Create a new GitHub repository (e.g. `k3d-sre-monitoring-lab`), open it in Codespaces, and confirm Docker is available.

> `<img width="1915" height="1000" alt="image" src="https://github.com/user-attachments/assets/eadd6d5a-9425-453a-aba9-765ca948601c" />`

### Step 2: Verify Prerequisite Tooling

```bash
docker version
docker ps
kubectl version --client
helm version --short
```

> `<img width="725" height="757" alt="image" src="https://github.com/user-attachments/assets/8107ae7e-024e-4d99-820c-e141eab41c07" />`

---

## 4. K3d Installation and Cluster Setup

### Step 1: Install K3d

K3d runs K3s clusters inside Docker containers.

```bash
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
k3d version
```

> `<img width="1100" height="290" alt="image" src="https://github.com/user-attachments/assets/bd46a262-e3a0-4227-b2b5-e4c240292367" />`

### Step 2: Create the Cluster

```bash
k3d cluster create k3d-sre-lab \
  --servers 1 \
  --agents 0 \
  --k3s-arg "--disable=traefik@server:0"
```

Flag meanings:

- `--servers 1` — one control-plane node.
- `--agents 0` — no additional worker nodes.
- `--disable=traefik@server:0` — disables the default Traefik ingress controller.

> `<img width="1073" height="645" alt="image" src="https://github.com/user-attachments/assets/102752b8-1b04-4dc5-98af-267ad3cb7760" />`

### Step 3: Verify the Cluster

```bash
k3d cluster list
kubectl get nodes -o wide
kubectl get pods -A
```

Wait until the system pods reach the `Running` state.

> `<img width="1073" height="670" alt="image" src="https://github.com/user-attachments/assets/cf755cc8-4b28-4d16-a48b-f56e4cda959c" />`

---

## 5. Helm Repository Configuration

### Step 1: Add the Helm Repositories

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm repo list
```

> `<img width="1077" height="327" alt="image" src="https://github.com/user-attachments/assets/ad7b12f1-612b-44e0-bd60-ef3cb96f2ffa" />`

### Step 2: Create the Monitoring Namespace

```bash
kubectl create namespace monitoring
kubectl get namespaces
```

> `<img width="877" height="233" alt="image" src="https://github.com/user-attachments/assets/5ad49be0-7a4f-4069-b790-e8e9abb7ab5b" />`

---

## 6. Prometheus Deployment

### Step 1: Create `prometheus-values.yaml`

Create the file in the repository root:

```yaml
# Prometheus configuration

alertmanager:
  enabled: false

prometheus-pushgateway:
  enabled: false

kube-state-metrics:
  enabled: true

prometheus-node-exporter:
  enabled: true

server:
  persistentVolume:
    enabled: false

  service:
    type: ClusterIP
```

| Setting | Purpose |
|---|---|
| `alertmanager.enabled: false` | Disables Alertmanager for this lab |
| `prometheus-pushgateway.enabled: false` | Disables Pushgateway |
| `kube-state-metrics.enabled: true` | Enables Kubernetes object metrics |
| `prometheus-node-exporter.enabled: true` | Enables node-level metrics |
| `server.persistentVolume.enabled: false` | Disables persistent storage for Prometheus |
| `server.service.type: ClusterIP` | Exposes Prometheus internally only |

> **Important:** The keys must match the chart's actual value keys. `pushgateway:` and `nodeExporter:` are **wrong** for this chart — Helm silently ignores unknown keys, and the Pushgateway pod will still be deployed. Use `prometheus-pushgateway:` and `prometheus-node-exporter:` as shown above.

> `<img width="867" height="977" alt="image" src="https://github.com/user-attachments/assets/4f4405a1-3fa6-4bdf-b6c3-2cf1e1c7c36a" />`

### Step 2: Install Prometheus

```bash
helm upgrade --install prometheus prometheus-community/prometheus \
  --namespace monitoring \
  --values prometheus-values.yaml
```

> `<img width="1083" height="722" alt="image" src="https://github.com/user-attachments/assets/a19eb4e3-cb29-4d42-82a2-f39001d520da" />`

### Step 3: Verify Pods

```bash
kubectl get pods -n monitoring
```

Expected components: Prometheus Server, Node Exporter, Kube State Metrics (no Pushgateway, no Alertmanager).

> `<img width="772" height="155" alt="image" src="https://github.com/user-attachments/assets/5b0285d4-ed98-4e20-a686-ab62d257381c" />`

### Step 4: Verify Services, Deployments and DaemonSets

```bash
kubectl get svc -n monitoring
kubectl get deployments -n monitoring
kubectl get daemonsets -n monitoring
```

The Prometheus server service is exposed internally via ClusterIP on port 80. Node Exporter runs as a **DaemonSet**, not a Deployment.

> `<img width="1072" height="371" alt="image" src="https://github.com/user-attachments/assets/f2706eb2-0f73-44ff-bec0-c972001445c5" />`

---

## 7. Node Exporter vs Kube State Metrics

| Feature | Node Exporter | Kube State Metrics |
|---|---|---|
| Main purpose | Host-level monitoring | Kubernetes object-state monitoring |
| Data source | Operating system | Kubernetes API objects |
| Example metrics | `node_cpu_seconds_total` | `kube_pod_info` |
| Monitors | CPU, memory, disk, network | Pods, deployments, nodes and other objects |

- **Node Exporter** exposes hardware and OS metrics: CPU usage/time, memory, filesystem usage, disk and network statistics.
- **Kube State Metrics** exposes metrics generated from Kubernetes object state: pod info and status, deployment replicas, node conditions. It does **not** report OS-level CPU/memory utilization — that is Node Exporter's job.

---

## 8. Grafana Deployment

### Step 1: Create `grafana-values.yaml`

```yaml
# Grafana configuration

replicas: 1

adminUser: admin
adminPassword: admin123

service:
  enabled: true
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
```

| Setting | Purpose |
|---|---|
| `replicas: 1` | Runs one Grafana replica |
| `adminUser` | Grafana administrator username |
| `adminPassword` | Lab administrator password |
| `service.type: ClusterIP` | Exposes Grafana internally |
| `service.port: 80` | Grafana service port |
| `persistence.enabled: false` | Disables persistent storage |
| `datasources` | Configures Prometheus as the default Grafana data source |

> **Security note:** These credentials are for a disposable learning lab only. Never reuse them in production. Replace hardcoded credentials with Kubernetes Secrets or a proper secret-management solution, and never commit real credentials to a public repository.

> `<img width="700" height="873" alt="image" src="https://github.com/user-attachments/assets/a052bbd8-2245-4d5d-9bfc-e67961220be0" />`

### Step 2: Install Grafana

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

> `<img width="1080" height="737" alt="image" src="https://github.com/user-attachments/assets/f479abfc-967a-48f4-999b-84227e7f24d5" />`

### Step 3: Verify Grafana

```bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
```

Confirm the Grafana pod reaches `1/1 Running` and the service is ClusterIP on port 80.

> `<img width="1008" height="326" alt="image" src="https://github.com/user-attachments/assets/a9825542-5e76-4f8f-bdda-cc1ad40441e7" />`

---

## 9. Accessing the Grafana UI

### Step 1: Port Forward

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```

This forwards local port `3000` to port `80` of the Grafana service. Then open the forwarded port from the Codespaces **Ports** tab.

> `<img width="966" height="127" alt="image" src="https://github.com/user-attachments/assets/c1446f5b-bb7d-4d30-a446-225266212503" />`

### Step 2: Log In

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin123` |

> `<img width="1917" height="917" alt="image" src="https://github.com/user-attachments/assets/f4918341-5680-4111-b368-f68edcd0c15f" />`

> `<img width="1862" height="1007" alt="image" src="https://github.com/user-attachments/assets/6196a6a9-8f86-4af8-a7b1-41dee2f2110d" />`

### Step 3: Verify the Prometheus Data Source

Navigate to **Connections → Data sources → Prometheus**.

Confirm the URL:

```text
http://prometheus-server.monitoring.svc.cluster.local
```

Click **Save & test**.

> `<img width="1917" height="967" alt="image" src="https://github.com/user-attachments/assets/57c12fc0-1133-4985-a50d-1ad978c5fe83" />`

---

## 10. Metric Verification Using Grafana Explore

Open **Explore** in Grafana, select the **Prometheus** data source, and run each query below.

### Query 1: Scrape Target Availability

```promql
up
```

- `1` = scrape succeeded
- `0` = scrape failed

> `<img width="1906" height="1002" alt="image" src="https://github.com/user-attachments/assets/8555778a-cac7-4415-afe5-fed952abd405" />`

### Query 2: Node Exporter Metrics

```promql
node_uname_info
```

Verifies Node Exporter is exposing node information (system, architecture).

> `<img width="1896" height="1018" alt="image" src="https://github.com/user-attachments/assets/cf63c418-fd3b-41be-a83a-ba8b4e73ff1b" />`

### Query 3: Kube State Metrics

```promql
kube_pod_info
```

Verifies Kube State Metrics is exposing Kubernetes pod information.

> `<img width="1907" height="1005" alt="image" src="https://github.com/user-attachments/assets/24c8500a-2ecb-40e1-9608-d10f61accee5" />`

### Results Summary

- Prometheus is collecting metrics.
- Node Exporter metrics are available.
- Kubernetes pod information is available through Kube State Metrics.
- Grafana can successfully query Prometheus.

---

### Key Learnings

- Understand the values a Helm chart actually supports.
- Always verify the configuration that was **actually applied** to a release.
- Keep local Codespaces files synchronized with GitHub (`git pull`).
- Compare desired configuration against real Kubernetes resources.
- Re-verify results after every change.

### Other Common Issues

| Symptom | Likely Cause | Fix |
|---|---|---|
| Pods stuck `Pending` | Insufficient Codespace resources | Restart with a larger machine type, recreate cluster |
| Port forward disconnects | Codespace or shell session dropped | Re-run the `kubectl port-forward` command |
| Grafana data source test fails | Wrong service URL or Prometheus not ready | Check `kubectl get svc -n monitoring`, retry after pods are Running |

---

## 11. Final Verification Checklist

| Verification | Result |
|---|---|
| K3d cluster created | ☐ |
| Kubernetes node reached Ready state | ☐ |
| Monitoring namespace created | ☐ |
| Prometheus installed using Helm | ☐ |
| Node Exporter pod running | ☐ |
| Kube State Metrics pod running | ☐ |
| Prometheus server running | ☐ |
| Pushgateway disabled | ☐ |
| Grafana installed using Helm | ☐ |
| Grafana pod running | ☐ |
| Grafana service accessible | ☐ |
| Grafana UI accessed | ☐ |
| Prometheus configured as Grafana data source | ☐ |
| `up` PromQL query executed | ☐ |
| `node_uname_info` query executed | ☐ |
| `kube_pod_info` query executed | ☐ |

> `<img width="857" height="243" alt="image" src="https://github.com/user-attachments/assets/f744262e-32d1-445d-9d74-d0592432758f" />`

---

## 12. Cleanup

Delete the cluster when finished to free resources:

```bash
k3d cluster delete k3d-sre-lab
```
> `<img width="922" height="192" alt="image" src="https://github.com/user-attachments/assets/5c016d1e-6245-410f-a3e0-0a9aad675827" />`

---

## 13. Limitations and Future Improvements

Intentionally out of scope for this lab:

- Alertmanager and alert notification configuration
- Persistent storage for Prometheus and Grafana
- Custom Grafana dashboards
- Application-specific metrics and instrumentation
- Log aggregation using Loki
- Distributed tracing using Tempo or OpenTelemetry
- Production-grade authentication, access control and secret management

Possible future improvements:

1. Configure persistent storage for monitoring data.
2. Create Kubernetes CPU, memory and pod-health dashboards.
3. Configure Prometheus alerting rules and Alertmanager.
4. Integrate application-level metrics.
5. Extend monitoring to logs and distributed tracing.

---

## 14. Conclusion

This lab demonstrated how to build a lightweight Kubernetes monitoring environment using K3d, Prometheus, Node Exporter, Kube State Metrics and Grafana.

Prometheus was deployed with Helm and configured to scrape node-level and Kubernetes object metrics. Grafana was deployed separately and integrated with Prometheus using its internal Kubernetes service DNS. Metric availability and connectivity were validated using PromQL queries in Grafana Explore.

The lab also provided practical experience with Kubernetes Deployments, Services, DaemonSets, Helm chart configuration, port forwarding, Git synchronization and troubleshooting.

**Final outcome: a working Prometheus and Grafana monitoring environment running inside a K3d Kubernetes cluster.**

---

**Tools used:** Docker | K3d | K3s | Kubernetes | Helm | Prometheus | Node Exporter | Kube State Metrics | Grafana | GitHub Codespaces
