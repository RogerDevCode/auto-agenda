# Prometheus & Grafana Setup for AutoAgenda

## MED-02: Prometheus Metrics Integration

### Step 1: Enable n8n Metrics

Add to your n8n environment configuration:

**Docker Compose (`docker-compose.yml`):**

```yaml
services:
  n8n:
    image: n8nio/n8n:latest
    environment:
      - N8N_METRICS=true
      - N8N_METRICS_INCLUDE_WORKFLOW_ID_LABEL=true
      - N8N_METRICS_INCLUDE_NODE_TYPE_LABEL=true
      - N8N_METRICS_INCLUDE_CREDENTIAL_TYPE_LABEL=false
      - NODE_FUNCTION_ALLOW_EXTERNAL=luxon,moment-timezone
    ports:
      - "5678:5678"
```

**Or Environment Variables (`.env`):**

```bash
N8N_METRICS=true
N8N_METRICS_INCLUDE_WORKFLOW_ID_LABEL=true
N8N_METRICS_INCLUDE_NODE_TYPE_LABEL=true
```

Restart n8n:

```bash
docker-compose restart n8n
```

### Step 2: Verify Metrics Endpoint

```bash
curl http://localhost:5678/metrics
```

Expected output (sample):

```
# HELP n8n_workflow_executions_total Total number of workflow executions
# TYPE n8n_workflow_executions_total counter
n8n_workflow_executions_total{workflow_id="sBzPHYWsDWMdBE3L",workflow_name="01_Telegram_Gateway",status="success"} 142
n8n_workflow_executions_total{workflow_id="SJmdilLwF2IV7X9l",workflow_name="02_Security_Firewall",status="success"} 138
n8n_workflow_executions_total{workflow_id="c7Xlz-N2aAA2YENP5nGQg",workflow_name="03_Availability_Engine",status="success"} 87

# HELP n8n_workflow_execution_duration_seconds Workflow execution duration
# TYPE n8n_workflow_execution_duration_seconds histogram
n8n_workflow_execution_duration_seconds_bucket{workflow_id="sBzPHYWsDWMdBE3L",le="0.1"} 45
n8n_workflow_execution_duration_seconds_bucket{workflow_id="sBzPHYWsDWMdBE3L",le="0.5"} 98
n8n_workflow_execution_duration_seconds_bucket{workflow_id="sBzPHYWsDWMdBE3L",le="1"} 135
```

### Step 3: Configure Prometheus

Create `prometheus.yml`:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'n8n'
    static_configs:
      - targets: ['n8n:5678']  # Use service name if in Docker network
    metrics_path: '/metrics'
    
  - job_name: 'autoagenda-health'
    static_configs:
      - targets: ['n8n:5678']
    metrics_path: '/webhook/health'
    scrape_interval: 30s
```

Run Prometheus with Docker:

```bash
docker run -d \
  --name prometheus \
  --network n8n_network \
  -p 9090:9090 \
  -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml \
  prom/prometheus
```

Verify Prometheus is scraping:

```bash
# Open browser
http://localhost:9090/targets
```

### Step 4: Install Grafana

```bash
docker run -d \
  --name grafana \
  --network n8n_network \
  -p 3000:3000 \
  grafana/grafana
```

Access Grafana:

- URL: `http://localhost:3000`
- Default credentials: `admin` / `admin`

### Step 5: Add Prometheus Data Source

1. Go to Configuration → Data Sources
2. Add Prometheus
3. URL: `http://prometheus:9090`
4. Save & Test

### Step 6: Import AutoAgenda Dashboard

Create `autoagenda-dashboard.json`:

```json
{
  "dashboard": {
    "title": "AutoAgenda Monitoring",
    "timezone": "America/Santiago",
    "panels": [
      {
        "id": 1,
        "title": "Total Workflow Executions (24h)",
        "type": "stat",
        "targets": [{
          "expr": "sum(increase(n8n_workflow_executions_total[24h]))"
        }]
      },
      {
        "id": 2,
        "title": "Success Rate by Workflow",
        "type": "graph",
        "targets": [{
          "expr": "sum(rate(n8n_workflow_executions_total{status=\"success\"}[5m])) by (workflow_name) / sum(rate(n8n_workflow_executions_total[5m])) by (workflow_name)"
        }]
      },
      {
        "id": 3,
        "title": "Booking Success Rate",
        "type": "gauge",
        "targets": [{
          "expr": "sum(rate(n8n_workflow_executions_total{workflow_id=\"ZjW2rAm1rMJoBLZfzKqb2\",status=\"success\"}[5m])) / sum(rate(n8n_workflow_executions_total{workflow_id=\"ZjW2rAm1rMJoBLZfzKqb2\"}[5m]))"
        }],
        "fieldConfig": {
          "defaults": {
            "min": 0,
            "max": 1,
            "thresholds": {
              "steps": [
                {"value": 0, "color": "red"},
                {"value": 0.8, "color": "yellow"},
                {"value": 0.95, "color": "green"}
              ]
            }
          }
        }
      },
      {
        "id": 4,
        "title": "Availability Query Latency (p95)",
        "type": "graph",
        "targets": [{
          "expr": "histogram_quantile(0.95, rate(n8n_workflow_execution_duration_seconds_bucket{workflow_id=\"c7Xlz-N2aAA2YENP5nGQg\"}[5m]))"
        }]
      },
      {
        "id": 5,
        "title": "Error Rate (Last Hour)",
        "type": "graph",
        "targets": [{
          "expr": "sum(rate(n8n_workflow_executions_total{status=\"error\"}[1h])) by (workflow_name)"
        }]
      },
      {
        "id": 6,
        "title": "Health Check Status",
        "type": "stat",
        "targets": [{
          "expr": "up{job=\"autoagenda-health\"}"
        }]
      }
    ]
  }
}
```

Import in Grafana:

1. Dashboards → Import
2. Upload `autoagenda-dashboard.json`
3. Select Prometheus data source

### Step 7: Set Up Alerts

In Grafana, create alerts for:

1. **High Error Rate:**

   ```promql
   sum(rate(n8n_workflow_executions_total{status="error"}[5m])) > 0.1
   ```

2. **Low Success Rate:**

   ```promql
   sum(rate(n8n_workflow_executions_total{status="success"}[5m])) / sum(rate(n8n_workflow_executions_total[5m])) < 0.9
   ```

3. **Health Check Down:**

   ```promql
   up{job="autoagenda-health"} == 0
   ```

Configure notification channels (Telegram, Email, Slack).

---

## Key Metrics to Monitor

### Workflow Performance

- `n8n_workflow_executions_total` - Total executions by status
- `n8n_workflow_execution_duration_seconds` - Execution time distribution

### Business Metrics

- Booking conversion rate (Gateway → Booking success)
- Availability query latency
- Rate limit violations (from `request_logs`)

### System Health

- Database connection status
- Workflow error rate
- API timeout occurrences

---

## Querying Metrics

### PromQL Examples

**Total bookings today:**

```promql
sum(increase(n8n_workflow_executions_total{workflow_name="04_Booking_Transaction",status="success"}[24h]))
```

**Average availability query time:**

```promql
rate(n8n_workflow_execution_duration_seconds_sum{workflow_name="03_Availability_Engine"}[5m]) / rate(n8n_workflow_execution_duration_seconds_count{workflow_name="03_Availability_Engine"}[5m])
```

**Error rate percentage:**

```promql
100 * sum(rate(n8n_workflow_executions_total{status="error"}[5m])) / sum(rate(n8n_workflow_executions_total[5m]))
```

---

## Maintenance

### Weekly

- Review dashboard for anomalies
- Check alert history
- Verify Prometheus storage usage

### Monthly

- Analyze trends (booking patterns, peak hours)
- Optimize slow workflows
- Review and update alert thresholds

---

## Troubleshooting

**Metrics not appearing:**

1. Verify `N8N_METRICS=true` in environment
2. Check n8n logs: `docker logs n8n`
3. Test endpoint: `curl http://localhost:5678/metrics`

**Prometheus not scraping:**

1. Check targets: `http://localhost:9090/targets`
2. Verify network connectivity
3. Check `prometheus.yml` syntax

**Grafana dashboard empty:**

1. Verify Prometheus data source connection
2. Check time range selector
3. Test queries in Prometheus UI first
