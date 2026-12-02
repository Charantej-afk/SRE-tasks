Kubernetes SRE Monitoring Lab — Prometheus & Grafana on K3d
Author: <Your Name>
Repository: <your-repo-name>
Environment: GitHub Codespaces
Date: <date>

1. Project Overview
This document records my hands-on implementation of a lightweight Kubernetes monitoring lab. The environment is built inside GitHub Codespaces using K3d (K3s in Docker) as the Kubernetes cluster, Prometheus for metric collection and storage, and Grafana for visualization.

The lab covers the full basic monitoring workflow:

Creating a Kubernetes cluster with K3d

Deploying Prometheus with Helm

Collecting node-level metrics with Node Exporter

Collecting Kubernetes object metrics with Kube State Metrics

Deploying Grafana with Helm

Connecting Grafana to Prometheus as a data source

Validating metrics with PromQL queries in Grafana Explore

Objectives
Create a lightweight Kubernetes cluster using K3d.

Deploy Prometheus using Helm.

Configure Node Exporter to expose node-level metrics.

Configure Kube State Metrics to expose Kubernetes object metrics.

Deploy Grafana using Helm.

Integrate Grafana with Prometheus as its data source.

Validate metric collection using PromQL queries through Grafana.

Understand the basic monitoring architecture and component interactions.

2. Architecture
Component	Responsibility
K3d	Creates and manages the lightweight Kubernetes cluster
K3s	Lightweight Kubernetes distribution running inside K3d
Prometheus	Collects and stores time-series metrics
Node Exporter	Exposes host-level metrics such as CPU, memory and disk
Kube State Metrics	Exposes Kubernetes object-state metrics
Grafana	Queries and visualizes metrics collected by Prometheus
Helm	Manages Kubernetes application deployments using charts
Architecture Diagram











Monitoring Workflow
Node Exporter exposes host-level metrics.

Kube State Metrics exposes information about Kubernetes resources (pods, deployments, nodes).

Prometheus periodically scrapes metrics from its configured targets.

Prometheus stores the collected metrics as time-series data.

Grafana connects to Prometheus using its internal Kubernetes service DNS.

Users query and visualize the metrics through Grafana.

3. Environment and Prerequisites
Requirement	Configuration
Development environment	GitHub Codespaces
Codespace machine type	4 GB RAM (2-core)
Version control	Git / GitHub
Container runtime	Docker
Kubernetes distribution	K3s
Kubernetes cluster manager	K3d
Kubernetes CLI	kubectl
Package manager	Helm
Monitoring tool	Prometheus
Visualization tool	Grafana
Note: A 4 GB Codespace works for this lab, but Prometheus and Grafana together can be tight. If any pod stays in Pending or CrashLoopBackOff, switch the Codespace to a larger machine type and recreate the cluster.

Step 1: Create the Codespace
Create a new GitHub repository (e.g. k3d-sre-monitoring-lab), open it in Codespaces, and confirm Docker is available.

📸 SCREENSHOT 1 — Repository created and Codespace opened

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Verify Prerequisite Tooling
bash
docker version
docker ps
kubectl version --client
helm version --short
📸 SCREENSHOT 2 — Tool version outputs (docker, kubectl, helm)

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
4. K3d Installation and Cluster Setup
Step 1: Install K3d
K3d runs K3s clusters inside Docker containers.

bash
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
k3d version
📸 SCREENSHOT 3 — k3d version output after installation

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Create the Cluster
bash
k3d cluster create k3d-sre-lab \
  --servers 1 \
  --agents 0 \
  --k3s-arg "--disable=traefik@server:0"
Flag meanings:

--servers 1 — one control-plane node.

--agents 0 — no additional worker nodes.

--disable=traefik@server:0 — disables the default Traefik ingress controller.

📸 SCREENSHOT 4 — k3d cluster create output

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 3: Verify the Cluster
bash
k3d cluster list
kubectl get nodes -o wide
kubectl get pods -A
Wait until the system pods reach the Running state.

📸 SCREENSHOT 5 — kubectl get nodes -o wide (node Ready)

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
📸 SCREENSHOT 6 — kubectl get pods -A (system pods Running)

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
5. Helm Repository Configuration
Step 1: Add the Helm Repositories
bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm repo list
📸 SCREENSHOT 7 — helm repo list showing both repositories

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Create the Monitoring Namespace
bash
kubectl create namespace monitoring
kubectl get namespaces
📸 SCREENSHOT 8 — kubectl get namespaces with monitoring present

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
6. Prometheus Deployment
Step 1: Create prometheus-values.yaml
Create the file in the repository root:

yaml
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
Setting	Purpose
alertmanager.enabled: false	Disables Alertmanager for this lab
prometheus-pushgateway.enabled: false	Disables Pushgateway
kube-state-metrics.enabled: true	Enables Kubernetes object metrics
prometheus-node-exporter.enabled: true	Enables node-level metrics
server.persistentVolume.enabled: false	Disables persistent storage for Prometheus
server.service.type: ClusterIP	Exposes Prometheus internally only
Important: The keys must match the chart's actual value keys. pushgateway: and nodeExporter: are wrong for this chart — Helm silently ignores unknown keys, and the Pushgateway pod will still be deployed. Use prometheus-pushgateway: and prometheus-node-exporter: as shown above.

📸 SCREENSHOT 9 — prometheus-values.yaml file contents

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Install Prometheus
bash
helm upgrade --install prometheus prometheus-community/prometheus \
  --namespace monitoring \
  --values prometheus-values.yaml
📸 SCREENSHOT 10 — Helm install output for Prometheus

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 3: Verify Pods
bash
kubectl get pods -n monitoring
Expected components: Prometheus Server, Node Exporter, Kube State Metrics (no Pushgateway, no Alertmanager).

📸 SCREENSHOT 11 — kubectl get pods -n monitoring (all Running)

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 4: Verify Services, Deployments and DaemonSets
bash
kubectl get svc -n monitoring
kubectl get deployments -n monitoring
kubectl get daemonsets -n monitoring
The Prometheus server service is exposed internally via ClusterIP on port 80. Node Exporter runs as a DaemonSet, not a Deployment.

📸 SCREENSHOT 12 — kubectl get svc -n monitoring

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
📸 SCREENSHOT 13 — Deployments and DaemonSets in monitoring

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
7. Node Exporter vs Kube State Metrics
Feature	Node Exporter	Kube State Metrics
Main purpose	Host-level monitoring	Kubernetes object-state monitoring
Data source	Operating system	Kubernetes API objects
Example metrics	node_cpu_seconds_total	kube_pod_info
Monitors	CPU, memory, disk, network	Pods, deployments, nodes and other objects
Node Exporter exposes hardware and OS metrics: CPU usage/time, memory, filesystem usage, disk and network statistics.

Kube State Metrics exposes metrics generated from Kubernetes object state: pod info and status, deployment replicas, node conditions. It does not report OS-level CPU/memory utilization — that is Node Exporter's job.

8. Grafana Deployment
Step 1: Create grafana-values.yaml
yaml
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
Setting	Purpose
replicas: 1	Runs one Grafana replica
adminUser	Grafana administrator username
adminPassword	Lab administrator password
service.type: ClusterIP	Exposes Grafana internally
service.port: 80	Grafana service port
persistence.enabled: false	Disables persistent storage
datasources	Configures Prometheus as the default Grafana data source
Security note: These credentials are for a disposable learning lab only. Never reuse them in production. Replace hardcoded credentials with Kubernetes Secrets or a proper secret-management solution, and never commit real credentials to a public repository.

📸 SCREENSHOT 14 — grafana-values.yaml file contents

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Install Grafana
bash
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values grafana-values.yaml
📸 SCREENSHOT 15 — Helm install output for Grafana

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 3: Verify Grafana
bash
kubectl get pods -n monitoring
kubectl get svc -n monitoring
Confirm the Grafana pod reaches 1/1 Running and the service is ClusterIP on port 80.

📸 SCREENSHOT 16 — Grafana pod and service

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
9. Accessing the Grafana UI
Step 1: Port Forward
bash
kubectl port-forward -n monitoring svc/grafana 3000:80
This forwards local port 3000 to port 80 of the Grafana service. Then open the forwarded port from the Codespaces Ports tab.

📸 SCREENSHOT 17 — Port forwarding active and port visibility in Codespaces

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 2: Log In
Field	Value
Username	admin
Password	admin123
📸 SCREENSHOT 18 — Grafana login page

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
📸 SCREENSHOT 19 — Grafana home page after login

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Step 3: Verify the Prometheus Data Source
Navigate to Connections → Data sources → Prometheus.

Confirm the URL:

text
http://prometheus-server.monitoring.svc.cluster.local
Click Save & test.

📸 SCREENSHOT 20 — Data source configuration with "Save & test" success message

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
10. Metric Verification Using Grafana Explore
Open Explore in Grafana, select the Prometheus data source, and run each query below.

Query 1: Scrape Target Availability
promql
up
1 = scrape succeeded

0 = scrape failed

📸 SCREENSHOT 21 — up query results

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Query 2: Node Exporter Metrics
promql
node_uname_info
Verifies Node Exporter is exposing node information (system, architecture).

📸 SCREENSHOT 22 — node_uname_info query results

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Query 3: Kube State Metrics
promql
kube_pod_info
Verifies Kube State Metrics is exposing Kubernetes pod information.

📸 SCREENSHOT 23 — kube_pod_info query results

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Results Summary
Prometheus is collecting metrics.

Node Exporter metrics are available.

Kubernetes pod information is available through Kube State Metrics.

Grafana can successfully query Prometheus.

11. Troubleshooting Notes
Pushgateway Deployed Despite Being Disabled
Symptom: The Pushgateway pod was created even though the values file appeared to disable it.

Cause: The keys used did not match the keys expected by the Prometheus Community Helm chart. Helm silently ignores unrecognized keys, so the chart's defaults stayed in effect.

Diagnostic commands:

bash
helm get values prometheus -n monitoring
helm get values prometheus -n monitoring --all
Fix: Replace the incorrect keys with the chart's real keys:

yaml
prometheus-pushgateway:
  enabled: false

prometheus-node-exporter:
  enabled: true
Then re-sync and re-apply:

bash
git pull origin main
cat prometheus-values.yaml

helm upgrade prometheus prometheus-community/prometheus \
  --namespace monitoring \
  --values prometheus-values.yaml

helm get values prometheus -n monitoring
kubectl get pods -n monitoring
📸 SCREENSHOT 24 — helm get values output before/after the fix (optional)

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
Key Learnings
Understand the values a Helm chart actually supports.

Always verify the configuration that was actually applied to a release.

Keep local Codespaces files synchronized with GitHub (git pull).

Compare desired configuration against real Kubernetes resources.

Re-verify results after every change.

Other Common Issues
Symptom	Likely Cause	Fix
Pods stuck Pending	Insufficient Codespace resources	Restart with a larger machine type, recreate cluster
Port forward disconnects	Codespace or shell session dropped	Re-run the kubectl port-forward command
Grafana data source test fails	Wrong service URL or Prometheus not ready	Check kubectl get svc -n monitoring, retry after pods are Running
12. Final Verification Checklist
Verification	Result
K3d cluster created	☐
Kubernetes node reached Ready state	☐
Monitoring namespace created	☐
Prometheus installed using Helm	☐
Node Exporter pod running	☐
Kube State Metrics pod running	☐
Prometheus server running	☐
Pushgateway disabled	☐
Grafana installed using Helm	☐
Grafana pod running	☐
Grafana service accessible	☐
Grafana UI accessed	☐
Prometheus configured as Grafana data source	☐
up PromQL query executed	☐
node_uname_info query executed	☐
kube_pod_info query executed	☐
📸 SCREENSHOT 25 — Final state: kubectl get pods -n monitoring / Grafana Explore summary

text
┌──────────────────────────────────────────────────────┐
│                                                      │
│              [Paste screenshot here]                 │
│                                                      │
└──────────────────────────────────────────────────────┘
13. Cleanup
Delete the cluster when finished to free resources:

bash
k3d cluster delete k3d-sre-lab
14. Limitations and Future Improvements
Intentionally out of scope for this lab:

Alertmanager and alert notification configuration

Persistent storage for Prometheus and Grafana

Custom Grafana dashboards

Application-specific metrics and instrumentation

Log aggregation using Loki

Distributed tracing using Tempo or OpenTelemetry

Production-grade authentication, access control and secret management

Possible future improvements:

Configure persistent storage for monitoring data.

Create Kubernetes CPU, memory and pod-health dashboards.

Configure Prometheus alerting rules and Alertmanager.

Integrate application-level metrics.

Extend monitoring to logs and distributed tracing.

15. Conclusion
This lab demonstrated how to build a lightweight Kubernetes monitoring environment using K3d, Prometheus, Node Exporter, Kube State Metrics and Grafana.

Prometheus was deployed with Helm and configured to scrape node-level and Kubernetes object metrics. Grafana was deployed separately and integrated with Prometheus using its internal Kubernetes service DNS. Metric availability and connectivity were validated using PromQL queries in Grafana Explore.

The lab also provided practical experience with Kubernetes Deployments, Services, DaemonSets, Helm chart configuration, port forwarding, Git synchronization and troubleshooting.

Final outcome: a working Prometheus and Grafana monitoring environment running inside a K3d Kubernetes cluster.

Tools used: K3d | K3s | Kubernetes | Helm | Prometheus | Node Exporter | Kube State Metrics | Grafana | GitHub Codespaces
