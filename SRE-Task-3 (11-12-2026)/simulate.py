import urllib.request
import json
import time
import random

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

# --- 3. Send a Trace to OTel Collector ---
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
