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

# --- 2. Send a Log to Alloy (which forwards to Loki) ---
def send_log():
    # CHANGED: Point to Alloy on port 9999 instead of Loki on 3100
    url = "http://localhost:9999/loki/api/v1/push"
    now_ns = str(int(time.time() * 1e9))
    payload = {
        "streams": [
            {
                "stream": {"job": "python-simulation", "source": "alloy-proxy"},
                "values": [
                    [now_ns, f"This log came from Python, went through Alloy, and landed in Loki at {time.strftime('%X')}."]
                ]
            }
        ]
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={"Content-Type": "application/json"}, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            print(f"[Logs] Sent to Alloy successfully. Status: {response.status}")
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

# --- Main Loop ---
if __name__ == "__main__":
    print("Starting continuous simulation... (Press Ctrl+C to stop)")
    
    try:
        while True:
            print(f"\n--- Starting 30-second transmission burst at {time.strftime('%X')} ---")
            burst_start_time = time.time()
            
            # Loop for 30 seconds
            while time.time() - burst_start_time < 30:
                send_metric()
                send_log()
                send_trace()
                time.sleep(2) # Wait 2 seconds before sending the next batch
                
            print(f"\n--- Burst complete. Sleeping for 2 minutes... ---")
            time.sleep(120) # Sleep for 120 seconds (2 minutes)
            
    except KeyboardInterrupt:
        print("\n\nSimulation stopped by user. Exiting.")
