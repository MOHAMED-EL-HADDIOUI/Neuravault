# Neuravault Monitoring Stack

Production-ready monitoring setup using Prometheus and Grafana.

## Quick Start

Start the monitoring stack alongside the main application:

```bash
docker-compose --profile monitoring up -d
```

Access the monitoring dashboards:
- **Grafana**: http://localhost:3001 (admin/admin or use GRAFANA_PASSWORD from .env)
- **Prometheus**: http://localhost:9090

## Architecture

```
┌─────────────┐
│   Grafana   │ ← Visualization & Dashboards
│  :3001      │
└──────┬──────┘
       │
┌──────▼──────┐
│ Prometheus  │ ← Metrics Collection & Alerting
│  :9090      │
└──────┬──────┘
       │
       ├─────────────────┬─────────────────┬─────────────────┐
       │                 │                 │                 │
┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
│   Backend   │  │  Postgres   │  │    Redis    │  │  Prometheus │
│   :5000     │  │  Exporter   │  │  Exporter   │  │    Self     │
│  /metrics   │  │   :9187     │  │   :9121     │  │             │
└─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
```

## Metrics Collected

### Backend API Metrics
- HTTP request rate, latency (p50, p95, p99), error rate
- AI API costs (Gemini, OpenAI)
- Active connections, request queue depth
- Endpoint-specific metrics

### Database Metrics (PostgreSQL)
- Active connections, connection pool usage
- Query performance, slow queries
- Database size, table sizes
- Cache hit ratio, index usage

### Cache Metrics (Redis)
- Memory usage, eviction rate
- Hit/miss ratio
- Connected clients
- Command statistics

### Celery Metrics
- Active workers, task queue length
- Task success/failure rate
- Task execution time

## Alerts Configured

Critical alerts (immediate action required):
- API Down (1 minute)
- PostgreSQL Down (1 minute)
- Redis Down (1 minute)
- No Active Celery Workers (2 minutes)

Warning alerts (investigate soon):
- High Error Rate (>5% for 5 minutes)
- High API Latency (p95 >2s for 5 minutes)
- High Database Connections (>80 for 5 minutes)
- High Redis Memory (>90% for 5 minutes)
- High AI Costs (>$10/hour for 10 minutes)
- High Task Queue Length (>100 for 10 minutes)

## Grafana Dashboards

Pre-configured dashboards available:
1. **Neuravault Overview** - System health at a glance
2. **API Performance** - Request rates, latency, errors
3. **Database Performance** - PostgreSQL metrics
4. **Cache Performance** - Redis metrics
5. **AI Costs** - Gemini/OpenAI API usage and costs
6. **Celery Workers** - Background task processing

## Configuration Files

- `prometheus.yml` - Prometheus scrape configuration
- `prometheus/alerts/neuravault.yml` - Alert rules
- `grafana/provisioning/datasources/prometheus.yml` - Grafana datasource config

## Adding Custom Metrics

### Backend (Python)

```python
from prometheus_client import Counter, Histogram

# Define metrics
api_requests = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
api_latency = Histogram('api_request_duration_seconds', 'API request latency')

# Use in code
api_requests.labels(method='GET', endpoint='/search', status='200').inc()
with api_latency.time():
    # Your code here
    pass
```

### Exposing Metrics

Metrics are automatically exposed at `/metrics` endpoint by the backend.

## Troubleshooting

### Prometheus not scraping metrics

Check Prometheus targets:
```bash
curl http://localhost:9090/api/v1/targets
```

All targets should show state "UP". If down:
1. Verify service is running: `docker-compose ps`
2. Check network connectivity: `docker-compose exec prometheus ping backend`
3. Verify metrics endpoint: `curl http://localhost:5000/metrics`

### Grafana shows "No data"

1. Check Prometheus datasource: Grafana → Configuration → Data Sources
2. Test connection (should show "Data source is working")
3. Verify Prometheus has data: http://localhost:9090/graph

### High memory usage

Prometheus stores metrics in memory. Adjust retention:

```yaml
# In docker-compose.yml, add to prometheus command:
- '--storage.tsdb.retention.time=15d'  # Default is 15 days
- '--storage.tsdb.retention.size=10GB'  # Limit disk usage
```

## Production Recommendations

1. **Enable authentication**: Set strong GRAFANA_PASSWORD in .env
2. **Configure alerting**: Set up Alertmanager for email/Slack notifications
3. **Backup Grafana**: Regularly backup grafana_data volume
4. **Monitor the monitors**: Set up external uptime monitoring
5. **Tune retention**: Adjust based on disk space and query needs
6. **Use remote storage**: For long-term metrics, use Thanos or Cortex

## Environment Variables

Add to `.env`:

```bash
# Grafana admin password (required for production)
GRAFANA_PASSWORD=your-secure-password-here
```

## Stopping Monitoring

Stop monitoring services only:
```bash
docker-compose --profile monitoring down
```

Stop all services including monitoring:
```bash
docker-compose --profile monitoring down
```

## Next Steps

1. Import pre-built dashboards from Grafana Labs
2. Set up Alertmanager for notifications
3. Configure log aggregation with Loki
4. Add custom business metrics
5. Set up distributed tracing with Jaeger/Tempo
