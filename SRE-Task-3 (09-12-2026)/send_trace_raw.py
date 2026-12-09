import json
import urllib.request
import time
import random

# 1. Generate random Trace ID (16 bytes / 32 hex chars) and Span ID (8 bytes / 16 hex chars)
trace_id = ''.join(random.choices('0123456789abcdef', k=32))
span_id = ''.join(random.choices('0123456789abcdef', k=16))

# 2. Get current time in nanoseconds (OTLP requires nanosecond precision)
now_ns = int(time.time() * 1e9)
# Simulate a span that took 100 milliseconds (100,000,000 ns)
end_ns = now_ns + 100000000

# 3. Construct the OTLP JSON Payload
payload = {
    "resourceSpans": [
        {
            "resource": {
                "attributes": [
                    {
                        "key": "service.name",
                        "value": {"stringValue": "manual-api-service"}
                    }
                ]
            },
            "scopeSpans": [
                {
                    "scope": {"name": "manual-tracer"},
                    "spans": [
                        {
                            "traceId": trace_id,
                            "spanId": span_id,
                            "name": "manual-test-span",
                            "kind": 2, # 2 = SERVER span
                            "startTimeUnixNano": str(now_ns),
                            "endTimeUnixNano": str(end_ns),
                            "attributes": [
                                {
                                    "key": "http.method",
                                    "value": {"stringValue": "GET"}
                                },
                                {
                                    "key": "http.route",
                                    "value": {"stringValue": "/api/test"}
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    ]
}

# 4. Send the HTTP POST request to the OTel Collector
url = "http://localhost:4318/v1/traces"
headers = {"Content-Type": "application/json"}

print(f"Sending trace {trace_id} to Collector...")
req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')

try:
    with urllib.request.urlopen(req) as response:
        print(f"Success! Status Code: {response.status}")
        print("Check Grafana Explore to view the trace.")
except Exception as e:
    print(f"Failed to send trace: {e}")
