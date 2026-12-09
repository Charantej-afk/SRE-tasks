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
- Accessing the Grafana UI to verify and view ingested API trace requests.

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
    App["Application / Trace Generator"] -->|"OTLP (gRPC/HTTP)"| OTel["OpenTelemetry Collector"]
    OTel -->|"OTLP gRPC"| Tempo["Grafana Tempo"]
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
- **Extra Components:** The original file had `tempoQuery: enabled: false` and `serviceMonitor: enabled: false`. In the finalized file, `tempoQuery` is set to `true` to provide the trace UI. However, `serviceMonitor` remains `false` (see Troubleshooting section below).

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

![Screenshot 1](./Screenshots/1.png)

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

![Screenshot 2](./Screenshots/2.png)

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

![Screenshot 3](./Screenshots/3.png)

### Step 3: Deploy Grafana

Apply the `grafana-values.yaml` file provided.

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

![Screenshot 4](./Screenshots/4.png)

---

## 6. Accessing Grafana and Verifying Traces

### Step 1: Port Forward

Forward the Grafana port to your Codespace to access the UI:

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```
Open the forwarded port from the Codespaces **Ports** tab. Log in with `admin` / `admin123`.

### Step 2: Verify Tempo Data Source

1. Go to **Connections → Data sources**. Confirm **Tempo** is the only listed data source.
2. Go to **Explore**, select **Tempo** as the data source. Verify the connection is working by exploring the Tempo UI.

![Screenshot 5](./Screenshots/5.png)

### Step 3: View Traces in Grafana

Once your application or trace generator starts sending data to the OTel Collector, the traces will automatically flow into Tempo. 

1. Open **Grafana** and go to **Explore**.
2. Select **Tempo** as the data source.
3. Switch the query type to **Search** or **TraceQL** to locate your service (e.g., `{ resource.service.name = "my-api-service" }`).
4. Click on the Trace ID to open the waterfall view, showing the API request timing, spans, and attributes.

![Screenshot 6](./Screenshots/6.png)

---

## 7. Troubleshooting Encountered During Deployment

During the deployment of the Tempo Helm chart, the installation initially failed. Here is the exact error, the root cause, and how it was resolved.

### The Error
When running the `helm upgrade --install tempo` command, the following error was thrown:
```text
level=WARN msg="this chart is deprecated"
Error: unable to build kubernetes objects from release manifest: resource mapping not found for name: "tempo" namespace: "monitoring" from "": no matches for kind "ServiceMonitor" in version "monitoring.coreos.com/v1"
ensure CRDs are installed first
```

### Root Cause
1. **ServiceMonitor CRD Missing:** The `ServiceMonitor` is a custom resource provided by the **Prometheus Operator**. Because this lightweight K3d cluster is strictly focused on tracing (and does not have Prometheus Operator installed), Kubernetes does not recognize the `monitoring.coreos.com/v1` API version, causing the deployment to fail.
2. **Deprecation Warning:** Grafana is currently migrating its Helm charts. The `level=WARN msg="this chart is deprecated"` is just an informational warning and does not stop the installation.

### Resolution
To fix the issue, the `serviceMonitor` functionality was disabled in the `tempo-values.yaml` file, as it is not required for Tempo to receive and store traces. 

In the finalized `tempo-values.yaml`, we explicitly set:
```yaml
serviceMonitor:
  enabled: false
```
After applying this change, the Helm installation succeeded, and the Tempo pod started successfully.

---

## 8. Conclusion

This lab successfully demonstrated how to deploy a lightweight distributed tracing stack using K3d, Grafana Tempo, and Grafana. The OpenTelemetry Collector was configured to route spans to Tempo via OTLP. Grafana was seamlessly integrated with Tempo to allow for trace visualization and API request querying. The troubleshooting process also highlighted the importance of understanding CRD dependencies when deploying Helm charts in lightweight Kubernetes environments.

---
**Tools used:** K3d | Kubernetes | Helm | Grafana Tempo | OpenTelemetry | Grafana
