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
