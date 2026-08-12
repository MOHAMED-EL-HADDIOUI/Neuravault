# Centralized Logging with Loki

Complete log aggregation setup for Neuravault using Grafana Loki and Promtail.

## Overview

```
┌─────────────┐
│   Grafana   │ ← View & Search Logs
│  :3001      │
└──────┬──────┘
       │
┌──────▼──────┐
│    Loki     │ ← Log Storage & Indexing
│  :3100      │
└──────┬──────┘
       │
┌──────▼──────┐
│  Promtail   │ ← Log Collection
└──────┬──────┘
       │
       ├─────────────────┬─────────────────┬─────────────────┐
       │                 │                 │                 │
┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
│   Backend   │  │   Celery    │  │  Postgres   │  │    Redis    │
│    Logs     │  │    Logs     │  │    Logs     │  │    Logs     │
└─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
```

## Quick Start

Start the logging stack with monitoring:

```bash
docker-compose --profile monitoring up -d
```

Access logs in Grafana:
1. Open http://localhost:3001
2. Go to Explore
3. Select "Loki" datasource
4. Query logs with LogQL

## Features

- **Centralized Storage**: All logs in one place
- **Fast Search**: Query logs across all services
- **Log Correlation**: Link logs with metrics
- **Retention**: 31-day retention policy
- **Real-time**: Live log streaming
- **Filtering**: Filter by service, level, time

## Log Sources

### Backend API
- Application logs (INFO, ERROR, DEBUG)
- Request/response logs
- Error traces with stack traces
- Correlation IDs for request tracing

### Celery Workers
- Task execution logs
- Task success/failure
- Worker health status
- Queue depth changes

### PostgreSQL
- Query logs (slow queries)
- Connection logs
- Error logs
- Replication logs

### Redis
- Command logs
- Memory warnings
- Eviction events
- Connection logs

## LogQL Query Examples

### Basic Queries

```logql
# All logs from backend
{service="neuravault-backend"}

# Error logs only
{service="neuravault-backend"} |= "ERROR"

# Logs from last 5 minutes
{service="neuravault-backend"} [5m]

# Multiple services
{service=~"neuravault-backend|neuravault-celery"}
```

### Advanced Queries

```logql
# Errors with stack traces
{service="neuravault-backend"} |= "ERROR" |= "Traceback"

# Slow API requests (>1s)
{service="neuravault-backend"} 
  | json 
  | duration > 1s

# Failed Celery tasks
{service="neuravault-celery"} |= "FAILURE"

# Database connection errors
{service="neuravault-postgres"} |= "connection" |= "error"

# Rate of errors per minute
rate({service="neuravault-backend"} |= "ERROR" [1m])

# Top 10 error messages
topk(10, 
  sum by (error_message) (
    rate({service="neuravault-backend"} |= "ERROR" [5m])
  )
)
```

### Correlation with Metrics

```logql
# Find logs for specific request ID
{service="neuravault-backend"} 
  | json 
  | correlation_id="abc-123-def"

# Logs during high latency period
{service="neuravault-backend"} 
  | json 
  | duration > 2s
```

## Configuration

### Loki Configuration

Located at `monitoring/loki-config.yml`:

```yaml
# Key settings
retention_period: 744h  # 31 days
ingestion_rate_mb: 10   # Max 10MB/s per tenant
ingestion_burst_size_mb: 20  # Burst up to 20MB
```

### Promtail Configuration

Located at `monitoring/promtail-config.yml`:

```yaml
# Scrapes logs from:
- Docker containers (all services)
- Log files in /var/log
- Adds labels: service, job, container
```

### Grafana Integration

Loki datasource auto-configured in Grafana:
- URL: http://loki:3100
- Max lines: 1000
- Access: Proxy mode

## Common Use Cases

### 1. Debug Production Issue

```logql
# Find all errors in last hour
{service="neuravault-backend"} 
  |= "ERROR" 
  [1h]

# Get full context (10 lines before/after)
{service="neuravault-backend"} 
  |= "ERROR" 
  | line_format "{{.timestamp}} {{.level}} {{.message}}"
```

### 2. Track User Request

```logql
# Follow request through all services
{correlation_id="abc-123"} 
  | json
  | line_format "{{.service}} {{.message}}"
```

### 3. Monitor Celery Tasks

```logql
# Failed tasks in last 24h
{service="neuravault-celery"} 
  |= "FAILURE" 
  [24h]

# Task duration distribution
quantile_over_time(0.95, 
  {service="neuravault-celery"} 
    | json 
    | unwrap duration [5m]
)
```

### 4. Database Performance

```logql
# Slow queries (>1s)
{service="neuravault-postgres"} 
  |= "duration" 
  | json 
  | duration > 1000

# Connection pool exhaustion
{service="neuravault-backend"} 
  |= "connection pool" 
  |= "exhausted"
```

## Retention & Storage

### Retention Policy

- **Default**: 31 days (744 hours)
- **Compaction**: Every 10 minutes
- **Deletion delay**: 2 hours after retention

### Storage Management

```bash
# Check Loki storage size
docker exec neuravault-loki du -sh /loki

# View retention settings
docker exec neuravault-loki cat /etc/loki/local-config.yaml | grep retention

# Manually trigger compaction (if needed)
curl -X POST http://localhost:3100/loki/api/v1/delete
```

### Adjusting Retention

Edit `monitoring/loki-config.yml`:

```yaml
limits_config:
  retention_period: 1440h  # 60 days
```

Then restart:
```bash
docker-compose --profile monitoring restart loki
```

## Alerting on Logs

Create alerts based on log patterns in Prometheus:

```yaml
# In prometheus/alerts/neuravault.yml
- alert: HighErrorRate
  expr: |
    sum(rate({service="neuravault-backend"} |= "ERROR" [5m])) > 10
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High error rate in backend logs"
```

## Performance Tuning

### Ingestion Rate

If you see "ingestion rate limit" errors:

```yaml
# In loki-config.yml
limits_config:
  ingestion_rate_mb: 20  # Increase from 10
  ingestion_burst_size_mb: 40  # Increase from 20
```

### Query Performance

```yaml
# Limit query range
max_query_length: 721h  # 30 days max

# Limit concurrent queries
max_concurrent_tail_requests: 10
```

### Storage Optimization

```yaml
# Compress chunks
chunk_encoding: snappy

# Adjust chunk size
chunk_target_size: 1572864  # 1.5MB
```

## Troubleshooting

### Logs Not Appearing

```bash
# Check Promtail is running
docker-compose ps promtail

# Check Promtail logs
docker-compose logs promtail

# Verify Promtail can reach Loki
docker exec neuravault-promtail wget -O- http://loki:3100/ready

# Check Loki ingestion
curl http://localhost:3100/metrics | grep loki_ingester_streams_created_total
```

### High Memory Usage

```bash
# Check Loki memory
docker stats neuravault-loki

# Reduce retention
# Edit loki-config.yml: retention_period: 168h  # 7 days

# Restart Loki
docker-compose --profile monitoring restart loki
```

### Slow Queries

```bash
# Check query stats
curl http://localhost:3100/metrics | grep loki_query

# Use smaller time ranges
# Use more specific label filters
# Avoid regex when possible
```

## Best Practices

1. **Use Labels Wisely**
   - Keep cardinality low (< 100 unique values)
   - Use for filtering, not for high-cardinality data
   - Good: service, environment, level
   - Bad: user_id, request_id, timestamp

2. **Structure Logs**
   - Use JSON format for structured logs
   - Include correlation IDs
   - Add context (user, action, resource)

3. **Query Efficiently**
   - Start with label filters: `{service="backend"}`
   - Then add text filters: `|= "ERROR"`
   - Use smaller time ranges
   - Limit results with `| limit 100`

4. **Monitor Loki Itself**
   - Watch ingestion rate
   - Monitor storage growth
   - Check query performance
   - Set up alerts for Loki health

## Integration with Existing Tools

### Correlation with Prometheus

Link logs and metrics in Grafana dashboards:

```json
{
  "datasource": "Prometheus",
  "targets": [{
    "expr": "rate(http_requests_total[5m])"
  }],
  "links": [{
    "title": "View Logs",
    "url": "/explore?datasource=Loki&queries=[{\"expr\":\"{service=\\\"backend\\\"}\"}]"
  }]
}
```

### Structured Logging in Backend

Update backend to output JSON logs:

```python
# In backend/app/core/logging.py
import structlog

logger = structlog.get_logger()
logger.info("request_completed", 
    method="GET",
    path="/api/search",
    duration=0.123,
    status=200,
    correlation_id="abc-123"
)
```

## Security

- Loki bound to localhost only (127.0.0.1:3100)
- No authentication by default (add if exposing externally)
- Logs may contain sensitive data - restrict access
- Consider log redaction for PII

## Next Steps

1. **Create Dashboards**: Build Grafana dashboards for common queries
2. **Set Up Alerts**: Alert on error rate spikes
3. **Add Tracing**: Integrate with Jaeger/Tempo for distributed tracing
4. **Log Sampling**: Sample high-volume logs to reduce costs
5. **Long-term Storage**: Archive old logs to S3

## Resources

- [Loki Documentation](https://grafana.com/docs/loki/latest/)
- [LogQL Query Language](https://grafana.com/docs/loki/latest/logql/)
- [Promtail Configuration](https://grafana.com/docs/loki/latest/clients/promtail/)
