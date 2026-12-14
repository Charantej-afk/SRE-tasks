# SRE Observability Labs

A collection of hands-on Site Reliability Engineering labs focused on Kubernetes observability. The exercises cover metrics, logs, distributed traces, Helm deployments, and Grafana visualization using lightweight local and playground environments.

## Labs

| Lab | Date | Focus | Technologies |
|---|---|---|---|
| [SRE Task 1](./SRE-Task-1%20(02-12-2026)/README.md) | 02-12-2026 | Kubernetes metrics monitoring | K3d, Prometheus, Node Exporter, Kube State Metrics, Grafana |
| [SRE Task 2](./SRE-Task-2%20(04-12-2026)/README.md) | 04-12-2026 | Kubernetes log aggregation | Loki, Grafana Alloy, Grafana |
| [SRE Task 3](./SRE-Task-3%20(09-12-2026)/README.md) | 09-12-2026 | Distributed tracing | OpenTelemetry, Tempo, Grafana |
| [SRE Task 4](./SRE-Task-4%20(11-12-2026)/README.md) | 11-12-2026 | Unified observability stack | Prometheus, Loki, Tempo, OpenTelemetry, Grafana |

## Repository Structure

- Each lab has its own directory, README, Helm values, scripts, and screenshots.
- Lab READMEs document setup, architecture, configuration, verification, troubleshooting, and cleanup.
- Helm values files contain the Kubernetes configuration used for each lab.

## Common Tools

- Kubernetes and `kubectl`
- K3d or Killercoda
- Helm
- Docker
- Prometheus
- Grafana Loki and Alloy
- OpenTelemetry
- Grafana Tempo
- Grafana
- GitHub Codespaces

## Getting Started

Choose a lab from the table above and follow its README.

For the local K3d labs, verify that Docker, `kubectl`, Helm, and K3d are available:

```bash
docker version
kubectl version --client
helm version
k3d version
```

Create or destroy the lab cluster according to the commands in the selected lab:

```bash
k3d cluster create <cluster-name> --servers 1 --agents 0
k3d cluster delete <cluster-name>
```

## Author

Charantej Akri Byna
