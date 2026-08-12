# Database Backup & Restore

Automated backup and restore scripts for Neuravault PostgreSQL database.

## Quick Start

### Backup

```bash
# Manual backup
docker-compose exec backend /app/scripts/backup_database.sh

# Or from host
./scripts/backup_database.sh
```

### Restore

```bash
# Restore from backup
./scripts/restore_database.sh /backups/neuravault_backup_20260419_120000.sql.gz
```

## Automated Backups

### Using Cron

Add to crontab for daily backups at 2 AM:

```bash
0 2 * * * cd /path/to/neuravault && ./scripts/backup_database.sh >> /var/log/neuravault-backup.log 2>&1
```

### Using Docker

Add backup service to `docker-compose.yml`:

```yaml
  backup:
    image: postgres:16
    container_name: neuravault-backup
    environment:
      POSTGRES_HOST: postgres
      POSTGRES_DB: ${POSTGRES_DB:-neuravault}
      POSTGRES_USER: ${POSTGRES_USER:-neuravault}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      BACKUP_DIR: /backups
      RETENTION_DAYS: 30
    volumes:
      - ./scripts:/scripts
      - backup_data:/backups
    depends_on:
      - postgres
    command: /bin/bash -c "while true; do /scripts/backup_database.sh; sleep 86400; done"
```

### Using Celery Beat

Add to `backend/app/workers/celery_app.py`:

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    'daily-database-backup': {
        'task': 'app.workers.tasks.backup_database',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
    },
}
```

## Configuration

Environment variables:

```bash
BACKUP_DIR=/backups              # Backup directory
RETENTION_DAYS=30                # Keep backups for 30 days
S3_BUCKET=neuravault-backups     # S3 bucket for remote backups
POSTGRES_HOST=postgres           # Database host
POSTGRES_DB=neuravault           # Database name
POSTGRES_USER=neuravault         # Database user
POSTGRES_PASSWORD=secret         # Database password
```

## Backup Strategy

### Retention Policy

- **Daily backups**: Kept for 30 days
- **Weekly backups**: Kept for 3 months (implement separately)
- **Monthly backups**: Kept for 1 year (implement separately)

### Storage Locations

1. **Local**: `/backups` directory (30-day retention)
2. **S3/MinIO**: Remote storage for disaster recovery
3. **Off-site**: Copy to separate location for true DR

## Restore Procedures

### Full Restore

```bash
# 1. Stop application
docker-compose down

# 2. Start only database
docker-compose up -d postgres

# 3. Restore backup
./scripts/restore_database.sh /backups/neuravault_backup_YYYYMMDD_HHMMSS.sql.gz

# 4. Start application
docker-compose up -d
```

### Point-in-Time Recovery

For point-in-time recovery, enable PostgreSQL WAL archiving:

```sql
-- In postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'cp %p /backups/wal/%f'
```

### Partial Restore (Single Table)

```bash
# Extract specific table from backup
gunzip -c backup.sql.gz | grep -A 10000 "CREATE TABLE users" > users_only.sql

# Restore single table
psql -h postgres -U neuravault -d neuravault -f users_only.sql
```

## Verification

### Test Backup Integrity

```bash
# Verify gzip integrity
gunzip -t /backups/neuravault_backup_*.sql.gz

# Verify SQL syntax
gunzip -c backup.sql.gz | psql -h postgres -U neuravault -d neuravault --dry-run
```

### Test Restore Process

```bash
# Create test database
createdb -h postgres -U neuravault neuravault_test

# Restore to test database
gunzip -c backup.sql.gz | psql -h postgres -U neuravault -d neuravault_test

# Verify data
psql -h postgres -U neuravault -d neuravault_test -c "SELECT COUNT(*) FROM users;"

# Drop test database
dropdb -h postgres -U neuravault neuravault_test
```

## Monitoring

### Check Backup Status

```bash
# List recent backups
ls -lh /backups/neuravault_backup_*.sql.gz | tail -5

# Check latest backup metadata
cat /backups/latest_backup.json
```

### Alerts

Set up monitoring alerts for:
- Backup failures (no backup in 25 hours)
- Backup size anomalies (too small = incomplete)
- Disk space warnings (backups filling disk)
- S3 upload failures

## Troubleshooting

### Backup Fails

```bash
# Check disk space
df -h /backups

# Check PostgreSQL connectivity
pg_isready -h postgres -U neuravault

# Check permissions
ls -la /backups
```

### Restore Fails

```bash
# Check backup integrity
gunzip -t backup.sql.gz

# Check database connections
psql -h postgres -U neuravault -d postgres -c "SELECT * FROM pg_stat_activity WHERE datname = 'neuravault';"

# Terminate connections
psql -h postgres -U neuravault -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'neuravault';"
```

## Security

- Backups contain sensitive data - encrypt at rest
- Restrict access to backup files (chmod 600)
- Use separate credentials for backup operations
- Audit backup access logs
- Test restore procedures regularly

## Best Practices

1. **Test restores monthly** - Backups are useless if they don't restore
2. **Monitor backup size** - Sudden changes indicate issues
3. **Keep multiple copies** - Local + S3 + off-site
4. **Document procedures** - Team should know how to restore
5. **Automate verification** - Don't trust backups blindly
6. **Encrypt backups** - Especially for remote storage
7. **Version control scripts** - Track changes to backup procedures

## Recovery Time Objective (RTO)

- **Target RTO**: 1 hour
- **Backup frequency**: Daily
- **Maximum data loss**: 24 hours

## Disaster Recovery Plan

1. **Identify incident** (database corruption, data loss)
2. **Stop application** to prevent further damage
3. **Assess damage** - what data is affected?
4. **Select backup** - most recent valid backup
5. **Restore database** using restore script
6. **Verify data** - check critical tables
7. **Restart application**
8. **Monitor** for issues
9. **Document incident** for post-mortem

## Future Improvements

- [ ] Implement incremental backups
- [ ] Add backup encryption
- [ ] Set up continuous WAL archiving
- [ ] Create backup dashboard
- [ ] Add Slack/email notifications
- [ ] Implement backup rotation (daily/weekly/monthly)
- [ ] Add backup size trending
- [ ] Create automated restore testing
