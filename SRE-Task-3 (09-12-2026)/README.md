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

## 3. File Configuration Differences

During the setup, the configuration files were refined to make the lab more focused and to strictly follow the requirements. Here are the key differences between the initial files and the finalized versions:

### OpenTelemetry Collector (`otel-traces-values.yaml`)
- **Exporter Naming:** The original file named the Tempo exporter `otlp_grpc/tempo`. The finalized file simplifies this to `otlp/tempo`.
- **Pipelines Added:** The finalized file explicitly adds `metrics` and `logs` pipelines, routing them to the `debug` exporter. This ensures that if metrics or logs are sent to the collector, they won't crash it, even though we are only storing traces in Tempo.

### Tempo (`tempo-values.yaml`)
- **Storage Configuration:** The finalized file explicitly defines the `storage.trace` block (`backend: local`, WAL path, and traces path) to ensure Tempo knows exactly where to store data in the container.
- **Persistence:** Added `persistence: enabled: false` to ensure it runs cleanly in K3d without needing external volume provisioning.
- **Extra Components:** The original file had `tempoQuery: enabled: false` and `serviceMonitor: enabled: false`. In the finalized file, **both of these are set to `true`**.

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

Add the Grafana and OpenTelemetry Helm repositories, then create the `monitoring` namespace.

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
3. Verify the connection is working by exploring the Tempo UI or viewing the trace search tab.

**📸 SCREENSHOT 5 — Grafana Explore showing the Tempo data source successfully queried**
> `![Screenshot 5](./Screenshots/5.png)`

---

## 7. Conclusion

This lab successfully demonstrated how to deploy a lightweight distributed tracing stack using K3d, Grafana Tempo, and Grafana. The OpenTelemetry Collector was configured to route spans to Tempo via OTLP gRPC. Grafana was seamlessly integrated with Tempo to allow for trace visualization and querying.

---
**Tools used:** K3d | Kubernetes | Helm | Grafana Tempo | OpenTelemetry | Grafana
