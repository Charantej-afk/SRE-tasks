# Kubernetes SRE Tracing Lab: OpenTelemetry, Tempo & Grafana

**Author:** `Charantej Akri Byna`
**Repository:** `SRE-Task`
**Environment:** GitHub Codespaces
**Date:** `09-12-2026`

---

## 1. Project Overview

This lab focuses strictly on **Distributed Tracing** inside a lightweight K3d Kubernetes cluster running in GitHub Codespaces. We will deploy **Grafana Tempo** as the tracing backend, the **OpenTelemetry (OTel) Collector** to receive and route traces, and **Grafana** for visualization. 

The workflow covered:
- Creating a K3d cluster in GitHub Codespaces.
- Deploying Tempo with local storage and OTLP receivers.
- Deploying the OpenTelemetry Collector to process and forward spans to Tempo.
- Deploying Grafana and configuring Tempo as the sole data source.
- Accessing the Grafana UI to verify trace ingestion.

---

## 2. Architecture

| Component | Responsibility |
|---|---|
| K3d | Creates and manages the lightweight Kubernetes cluster |
| OpenTelemetry (OTel) | Receives traces and forwards them to the backend |
| Tempo | Distributed tracing backend |
| Grafana | Queries and visualizes traces from Tempo |

### Architecture Diagram

```mermaid
flowchart LR
    App["Application (OTel SDK)"] -->|"OTLP (gRPC/HTTP)"| OTel["OpenTelemetry Collector"]
    OTel -->|"OTLP"| Tempo["Grafana Tempo"]
    Grafana["Grafana UI"] -->|"TraceQL / Search"| Tempo
```

---

## 3. File Differences & Modifications

To ensure a clean deployment, the YAML files provided in this repository have been modified from the original drafts:

1. **Comments Removed:** All inline comments and explanations have been stripped from the `.yaml` files to make them production-ready and easier to read.
2. **Grafana Data Sources:** The original `grafana-values.yaml` included Prometheus and Loki. These have been removed so that **Tempo is the only configured data source**, keeping the lab focused strictly on tracing.
3. **Tempo Extra Components:** The last two options in `tempo-values.yaml` (`tempoQuery` and `serviceMonitor`) have been explicitly set to `true` as requested.
4. **OTel Pipelines:** The OTel Collector config has been trimmed to route traces to Tempo, while metrics and logs are only sent to the debug exporter.

---

## 4. Environment Setup

### Step 1: Create the Codespace and Cluster

Create the GitHub repository, open it in Codespaces, install K3d, and start the cluster. Verify the cluster is running.

```bash
# Install K3d
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash

# Create cluster
k3d cluster create trace-lab --servers 1 --agents 0

# Verify
kubectl get nodes
```

**📸 SCREENSHOT 1 — Codespace terminal showing K3d cluster created and node is Ready**
> `![Screenshot 1](./Screenshots/1.png)`

### Step 2: Helm Repository and Namespace Setup

Add the Grafana Helm repository and create the `monitoring` namespace for our tracing stack.

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update
kubectl create namespace monitoring
```

---

## 5. Deploying the Tracing Stack

### Step 1: Deploy OpenTelemetry Collector

Apply the `otel-traces-values.yaml` file provided.

```bash
helm upgrade --install otel-collector open-telemetry/opentelemetry-collector \
  --namespace monitoring \
  --values otel-traces-values.yaml
```

**📸 SCREENSHOT 2 — OTel Collector pod is Running**
> `![Screenshot 2](./Screenshots/2.png)`

### Step 2: Deploy Tempo

Apply the `tempo-values.yaml` file provided.

```bash
helm upgrade --install tempo grafana/tempo \
  --namespace monitoring \
  --values tempo-values.yaml
```

Verify Tempo is running:
```bash
kubectl get pods -n monitoring
```

**📸 SCREENSHOT 3 — Tempo pod (`tempo-0`) is Running**
> `![Screenshot 3](./Screenshots/3.png)`

### Step 3: Deploy Grafana

Apply the `grafana-values.yaml` file provided.

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

**📸 SCREENSHOT 4 — Grafana pod (`grafana-...`) is Running**
> `![Screenshot 4](./Screenshots/4.png)`

---

## 6. Accessing Grafana and Verifying Traces

### Step 1: Port Forward

Forward the Grafana port to your Codespace to access the UI:

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```
Open the forwarded port from the Codespaces **Ports** tab. Log in with `admin` / `admin123`.

### Step 2: Verify Tempo Data Source and Traces

1. Go to **Connections → Data sources**. Confirm **Tempo** is the only listed data source.
2. Go to **Explore**, select **Tempo** as the data source.
3. You can verify the connection is working by exploring the Tempo UI or viewing the trace search tab.

**📸 SCREENSHOT 5 — Grafana Explore showing the Tempo data source successfully queried**
> `![Screenshot 5](./Screenshots/5.png)`

---

## 7. Conclusion

This lab successfully demonstrated how to deploy a lightweight distributed tracing stack using K3d, Grafana Tempo, and Grafana. The OpenTelemetry Collector was configured to route spans to Tempo via OTLP gRPC. Grafana was seamlessly integrated with Tempo to allow for trace visualization and querying.

---
**Tools used:** K3d | Kubernetes | Helm | Grafana Tempo | OpenTelemetry | Grafana
