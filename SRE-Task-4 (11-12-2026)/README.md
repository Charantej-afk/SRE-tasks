# Unified Kubernetes SRE Lab: Metrics, Logs & Traces (Killercoda)

**Author:** `Charantej Akri Byna`
**Environment:** Killercoda Kubernetes Playground (1-hour)
**Date:** `11-12-2026`

---

## 1. Project Overview

This comprehensive lab demonstrates a full **Observability Stack** inside a Killercoda Kubernetes cluster. We will deploy and integrate the three pillars of observability: **Metrics, Logs, and Traces**.

The workflow covered:
- Setting up the Killercoda environment.
- Deploying **Prometheus** (and Pushgateway) for metrics.
- Deploying **Loki** for log aggregation.
- Deploying **Tempo** and the **OpenTelemetry (OTel) Collector** for distributed tracing.
- Deploying **Grafana** and configuring all three data sources.
- Using a Python script to simulate and push telemetry data.
- Visualizing the data in Grafana via NodePort.

---

## 2. Architecture

| Component | Responsibility |
|---|---|
| Prometheus + Pushgateway | Collects and stores metric time-series data |
| Loki | Aggregates logs |
| Tempo | Stores distributed traces |
| OpenTelemetry (OTel) | Receives traces and forwards them to Tempo |
| Grafana | Queries and visualizes all three data sources |

### Architecture Diagram

```mermaid
flowchart TD
    Py["Python Simulation Script"]

    Py -->|"Metrics (HTTP)"| PG["Prometheus Pushgateway"]
    PG -->|"Scrapes"| P["Prometheus Server"]

    Py -->|"Logs (JSON)"| L["Loki"]

    Py -->|"Traces (OTLP JSON)"| O["OpenTelemetry Collector"]
    O -->|"OTLP gRPC"| T["Tempo"]

    G["Grafana (NodePort)"]
    P --> G
    L --> G
    T --> G
```

---

## 3. Environment Setup (Killercoda)

1. Go to [killercoda.com](https://killercoda.com) and select **Playgrounds** → **Kubernetes 1.30**.
2. Open the terminal. You will have a 2-node cluster with `kubectl` pre-installed. You may need to install `helm`:
   ```bash
   curl -fsSL -o get_helm.sh https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3
   chmod 700 get_helm.sh
   ./get_helm.sh
   ```
3. Verify the cluster and Helm:
   ```bash
   kubectl get nodes
   helm version
   ```

![Screenshot 1](./Screenshots/1.png)

### Add Helm Repositories and Create Namespace

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update
kubectl create namespace monitoring
```

---

## 4. Deploying the Observability Stack

### Step 1: Deploy Prometheus (with Pushgateway)

Apply the `prometheus-values.yaml` file provided.

```bash
helm upgrade --install prometheus prometheus-community/prometheus \
  --namespace monitoring \
  --values prometheus-values.yaml
```

Verify the pods are running:
```bash
kubectl get pods -n monitoring -l app.kubernetes.io/name=prometheus
```

![Screenshot 2](./Screenshots/2.png)

### Step 2: Deploy Loki

Apply the `loki-values.yaml` file provided.

```bash
helm upgrade --install loki grafana/loki \
  --namespace monitoring \
  --values loki-values.yaml
```

Verify Loki:
```bash
kubectl get pods -n monitoring -l app=loki
```

![Screenshot 3](./Screenshots/3.png)

### Step 3: Deploy OpenTelemetry Collector

Apply the `otel-values.yaml` file provided.

```bash
helm upgrade --install otel-collector open-telemetry/opentelemetry-collector \
  --namespace monitoring \
  --values otel-values.yaml
```

Verify OTel Collector:
```bash
kubectl get pods -n monitoring -l app.kubernetes.io/name=opentelemetry-collector
```

![Screenshot 4](./Screenshots/4.png)

### Step 4: Deploy Tempo

Apply the `tempo-values.yaml` file provided.

```bash
helm upgrade --install tempo grafana/tempo \
  --namespace monitoring \
  --values tempo-values.yaml
```

Verify Tempo:
```bash
kubectl get pods -n monitoring -l app.kubernetes.io/name=tempo
```

![Screenshot 5](./Screenshots/5.png)

### Step 5: Deploy Grafana

Apply the `grafana-values.yaml` file provided. This configures Grafana to connect to all three data sources.

```bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
```

Verify Grafana:
```bash
kubectl get pods -n monitoring -l app.kubernetes.io/name=grafana
```

![Screenshot 6](./Screenshots/6.png)

---

## 5. Accessing Grafana (Killercoda)

Grafana is configured with a `NodePort` service. 

1. Find the IP of your control plane node:
   ```bash
   kubectl get nodes -o wide
   ```
2. In the Killercoda UI, click the **Traffic / Ports** button (usually a hamburger icon or a ports icon).
3. Access Grafana at `http://<Node-IP>:30300`. Log in with `admin` / `admin123`.

![Screenshot 7](./Screenshots/7.png)

---

## 6. Simulating Metrics, Logs, and Traces (Python)

This Python script uses only built-in libraries to send data to all three backends.

### Step 1: Port-Forward the Services

In a **new terminal tab** in Killercoda, forward the necessary ports to your local environment:

```bash
nohup kubectl port-forward -n monitoring svc/prometheus-pushgateway 9091:9091 > /dev/null 2>&1 &

nohup kubectl port-forward -n monitoring svc/loki 3100:3100 > /dev/null 2>&1 &

nohup kubectl port-forward -n monitoring svc/otel-collector-opentelemetry-collector 4318:4318 > /dev/null 2>&1 &
```
*(Keep this terminal open).*

### Step 2: The Python Script

Create a file named `simulate.py` and paste the following code:

```python
import urllib.request
import json
import time
import random
import datetime

# --- 1. Send a Metric to Prometheus Pushgateway ---
def send_metric():
    url = "http://localhost:9091/metrics/job/simulation_job"
    metric_data = f"""
# TYPE api_requests_total counter
api_requests_total{{service="my-api", method="GET"}} {random.randint(1, 100)}
"""
    req = urllib.request.Request(url, data=metric_data.encode('utf-8'), method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            print(f"[Metrics] Sent successfully. Status: {response.status}")
    except Exception as e:
        print(f"[Metrics] Failed: {e}")

# --- 2. Send a Log to Loki ---
def send_log():
    url = "http://localhost:3100/loki/api/v1/push"
    # Loki requires timestamps in nanoseconds
    now_ns = str(int(time.time() * 1e9))
    payload = {
        "streams": [
            {
                "stream": {"job": "simulation_job", "level": "info"},
                "values": [
                    [now_ns, "This is a simulated log message from the API."]
                ]
            }
        ]
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={"Content-Type": "application/json"}, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            print(f"[Logs] Sent successfully. Status: {response.status}")
    except Exception as e:
        print(f"[Logs] Failed: {e}")

# --- 3. Send a Trace to OTel Collector (which forwards to Tempo) ---
def send_trace():
    url = "http://localhost:4318/v1/traces"
    trace_id = ''.join(random.choices('0123456789abcdef', k=32))
    span_id = ''.join(random.choices('0123456789abcdef', k=16))
    
    now_ns = int(time.time() * 1e9)
    end_ns = now_ns + 100000000 # 100ms later

    payload = {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "simulation-service"}}
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "simulation-tracer"},
                        "spans": [
                            {
                                "traceId": trace_id,
                                "spanId": span_id,
                                "name": "simulated-span",
                                "kind": 2,
                                "startTimeUnixNano": str(now_ns),
                                "endTimeUnixNano": str(end_ns),
                                "attributes": [
                                    {"key": "http.method", "value": {"stringValue": "GET"}}
                                ]
                            }
                        ]
                    }
                ]
            }
        ]
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={"Content-Type": "application/json"}, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            print(f"[Traces] Sent successfully. Status: {response.status}")
    except Exception as e:
        print(f"[Traces] Failed: {e}")

if __name__ == "__main__":
    print("Starting simulation...")
    send_metric()
    send_log()
    send_trace()
    print("Simulation complete. Check Grafana!")
```

Run the script:
```bash
python3 simulate.py
```

![Screenshot 8](./Screenshots/8.png)

---

## 7. Visualizing Data in Grafana

1. **Metrics:** Go to **Explore** → Select **Prometheus**. Query `api_requests_total`.
2. **Logs:** Go to **Explore** → Select **Loki**. Query `{job="simulation_job"}`.
3. **Traces:** Go to **Explore** → Select **Tempo**. Use TraceQL: `{ resource.service.name = "simulation-service" }`.

![Screenshot 9](./Screenshots/9.png)
![Screenshot 10](./Screenshots/10.png)
![Screenshot 11](./Screenshots/11.png)
![Screenshot 12](./Screenshots/12.png)
---
## 8. Troubleshooting & Errors Encountered

During the deployment and execution of this lab, several issues were encountered due to the resource-constrained nature of the Killercoda environment and Helm chart defaults. Here is how they were resolved:

### 1. Loki Chunks Cache Stuck in `Pending`
- **Error:** `0/2 nodes are available: 2 Insufficient memory.`
- **Cause:** The Loki `chunksCache` (Memcached) requires a significant amount of RAM. The Killercoda nodes ran out of allocatable memory, preventing Kubernetes from scheduling the pod.
- **Resolution:** Disabled the chunks cache (`chunksCache.enabled: false`) in `loki-values.yaml` to free up memory for the core components.

### 2. Tempo Health Probes Failed (503)
- **Error:** `Readiness probe failed: HTTP probe failed with statuscode: 503` and `Liveness probe failed: 503`.
- **Cause:** In single-binary mode, Tempo takes 30-60 seconds to initialize its ring and WAL. The default Kubernetes probes were too aggressive and kept restarting the pod before it could finish booting.
- **Resolution:** Increased the `initialDelaySeconds` and `failureThreshold` for both liveness and readiness probes.

### 3. Background Port-Forwards Failed Immediately (`Exit 1`)
- **Error:** The `nohup kubectl port-forward` commands exited with code `1`.
- **Cause:** Incorrect service names. For example, using `loki` instead of `loki-gateway`, or missing the `prometheus-` prefix on the Pushgateway service.
- **Resolution:** Ran `kubectl get svc -n monitoring` to find the exact generated service names and updated the port-forward commands accordingly.

### 4. Grafana DNS Lookup Failed for Loki
- **Error:** `dial tcp: lookup loki.monitoring.svc.cluster.local on 10.96.0.10:53: no such host`
- **Cause:** The `grafana-values.yaml` was pointing to a service named `loki`, but because the gateway was initially enabled, the actual service was named `loki-gateway`.
- **Resolution:** Updated the Grafana datasource URL to point to the correct service name, and later bypassed the gateway entirely by exposing the Loki pod directly.

### 5. Python Script Logs Failed (`502 Bad Gateway`)
- **Error:** The script successfully sent metrics and traces, but logs returned a `502 Bad Gateway`.
- **Cause:** The `loki-gateway` could not route the logs to the backend because `loki-values.yaml` was set to Monolithic mode, but the read, write, and backend replicas were set to `0`.
- **Resolution:** Disabled the gateway entirely (`gateway.enabled: false`) in `loki-values.yaml` and connected directly to the `loki` service on port `3100`.

### 6. Loki Pod Not Created (`NotFound`)
- **Error:** `Error from server (NotFound): pods "loki-0" not found`
- **Cause:** A misconfiguration in the `loki-values.yaml` mixed Monolithic mode settings with distributed component settings, causing the Helm chart to deploy the caches but fail to deploy the actual Loki server pod.
- **Resolution:** Cleaned up the values file to strictly use `deploymentMode: SingleBinary` and explicitly disabled the read/write/backend replicas.

### 7. Loki CrashLoopBackOff (Read-Only File System)
- **Error:** `mkdir /var/loki: read-only file system`
- **Cause:** Because persistence was disabled, Kubernetes mounted the container's root filesystem as read-only. Loki attempted to create its data directory (`/var/loki`) and crashed.
- **Resolution:** Added an `emptyDir` volume in `loki-values.yaml` and mounted it to `/var/loki` so Loki has a writable temporary directory.

### 8. Git Commit Ignored Folder Rename
- **Error:** After renaming a folder using `mv`, running `git commit` resulted in "no changes added to commit".
- **Cause:** Git does not automatically track folder renames. It saw the old folder as "deleted" and the new one as "untracked", but they were not staged.
- **Resolution:** Ran `git add .` before committing to stage the deletions and the new directory.
---
## 9. Conclusion

This lab successfully demonstrated a complete observability pipeline in a Killercoda Kubernetes cluster. Prometheus, Loki, and Tempo were deployed and integrated into Grafana. A lightweight Python script simulated metrics, logs, and traces, proving the end-to-end data flow.

---
**Tools used:** Killercoda | Kubernetes | Helm | Prometheus | Pushgateway | Loki | Tempo | OpenTelemetry | Grafana | Python
