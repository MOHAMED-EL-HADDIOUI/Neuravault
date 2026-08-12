# Database Backup & Restore Guide

## Overview

Neuravault uses automated PostgreSQL backups with point-in-time recovery capability. This guide covers backup configuration, restoration procedures, and disaster recovery.

## Backup Strategy

### Automated Daily Backups

- **Frequency**: Daily at 2:00 AM UTC
- **Retention**: 30 days
- **Format**: Compressed SQL dumps (`.sql.gz`)
- **Location**: `/var/backups/neuravault/`
- **Compression**: gzip (typically 10:1 ratio)

### Backup Contents

- All database tables and data
- pgvector extension configuration
- Indexes (including HNSW vector indexes)
- Sequences and constraints
- **Excludes**: Database roles and permissions (use `--no-owner --no-acl`)

## Setup Instructions

### 1. Install Required Tools

```bash
# Ubuntu/Debian
sudo apt-get install postgresql-client-16 gzip

# macOS
brew install postgresql@16
```

### 2. Configure Environment Variables

Create `/etc/neuravault/backup.env`:

```bash
DATABASE_URL=postgresql://user:password@localhost:5432/neuravault
BACKUP_DIR=/var/backups/neuravault
BACKUP_RETENTION_DAYS=30
```

### 3. Set Up Cron Job

```bash
# Edit crontab
sudo crontab -e

# Add daily backup at 2:00 AM UTC
0 2 * * * /opt/neuravault/scripts/backup_database.sh >> /var/log/neuravault/backup.log 2>&1
```

### 4. Create Backup Directory

```bash
sudo mkdir -p /var/backups/neuravault
sudo chown neuravault:neuravault /var/backups/neuravault
sudo chmod 700 /var/backups/neuravault
```

### 5. Test Backup

```bash
cd /opt/neuravault/scripts
source /etc/neuravault/backup.env
./backup_database.sh
```

## Backup Script Usage

### Manual Backup

```bash
# Run backup manually
./scripts/backup_database.sh

# Output:
# [2026-04-18 14:30:00] Starting database backup...
# [2026-04-18 14:30:05] Backup completed successfully
# [2026-04-18 14:30:05] Backup size: 2.3G
```

### Verify Backup

```bash
# Check backup integrity
gzip -t /var/backups/neuravault/latest.sql.gz

# List all backups
ls -lh /var/backups/neuravault/neuravault_backup_*.sql.gz
```

### Monitor Backup Logs

```bash
# View backup log
tail -f /var/backups/neuravault/backup.log

# Check for errors
grep ERROR /var/backups/neuravault/backup.log
```

## Restore Procedures

### ⚠️ WARNING

**Restoring a backup will DELETE all current data in the database.**

Always:
1. Create a backup of the current state before restoring
2. Verify the backup file integrity
3. Test restore in a staging environment first
4. Notify all users before production restore

### Restore from Latest Backup

```bash
# Restore from the most recent backup
./scripts/restore_database.sh latest
```

### Restore from Specific Backup

```bash
# List available backups
ls /var/backups/neuravault/neuravault_backup_*.sql.gz

# Restore specific backup
./scripts/restore_database.sh neuravault_backup_20260418_020000.sql.gz
```

### Restore Process

1. **Verification**: Script verifies backup file integrity
2. **Confirmation**: Prompts for confirmation (type `yes`)
3. **Termination**: Closes all active database connections
4. **Drop**: Drops the existing database
5. **Create**: Creates a fresh database
6. **Extensions**: Enables pgvector extension
7. **Restore**: Imports data from backup
8. **Verify**: Checks table count

### Example Restore Session

```bash
$ ./scripts/restore_database.sh latest

[2026-04-18 15:00:00] Starting database restore...
[2026-04-18 15:00:00] Database: neuravault
[2026-04-18 15:00:00] Backup file: /var/backups/neuravault/latest.sql.gz
[2026-04-18 15:00:01] Backup integrity verified
⚠️  WARNING: This will DROP and recreate the database 'neuravault'
⚠️  All existing data will be LOST
Are you sure you want to continue? (yes/no): yes
[2026-04-18 15:00:05] Terminating existing connections...
[2026-04-18 15:00:06] Dropping database...
[2026-04-18 15:00:07] Creating database...
[2026-04-18 15:00:08] Enabling pgvector extension...
[2026-04-18 15:00:09] Restoring backup...
[2026-04-18 15:02:34] Database restored successfully
[2026-04-18 15:02:35] Restored table count: 15
[SUCCESS] Restore process completed successfully
```

## Point-in-Time Recovery (PITR)

For production environments, consider enabling PostgreSQL's Write-Ahead Logging (WAL) archiving for point-in-time recovery.

### Enable WAL Archiving

Edit `postgresql.conf`:

```conf
wal_level = replica
archive_mode = on
archive_command = 'test ! -f /var/lib/postgresql/wal_archive/%f && cp %p /var/lib/postgresql/wal_archive/%f'
archive_timeout = 300  # Archive every 5 minutes
```

### Create Base Backup

```bash
pg_basebackup -h localhost -U postgres -D /var/backups/neuravault/base -Ft -z -P
```

### Restore to Specific Point in Time

```bash
# Stop PostgreSQL
sudo systemctl stop postgresql

# Restore base backup
tar -xzf /var/backups/neuravault/base/base.tar.gz -C /var/lib/postgresql/16/main

# Create recovery.conf
cat > /var/lib/postgresql/16/main/recovery.conf <<EOF
restore_command = 'cp /var/lib/postgresql/wal_archive/%f %p'
recovery_target_time = '2026-04-18 14:30:00'
EOF

# Start PostgreSQL (will enter recovery mode)
sudo systemctl start postgresql
```

## Disaster Recovery

### Scenario 1: Accidental Data Deletion

1. **Immediate Action**: Stop all write operations
2. **Assess**: Determine what was deleted and when
3. **Restore**: Use backup from before deletion
4. **Verify**: Check data integrity
5. **Resume**: Allow write operations

### Scenario 2: Database Corruption

1. **Immediate Action**: Take database offline
2. **Diagnose**: Check PostgreSQL logs
3. **Backup**: Create backup of corrupted state (for forensics)
4. **Restore**: Restore from latest healthy backup
5. **Verify**: Run integrity checks
6. **Monitor**: Watch for recurring issues

### Scenario 3: Complete Server Failure

1. **Provision**: Set up new server
2. **Install**: Install PostgreSQL 16 + pgvector
3. **Transfer**: Copy backup files to new server
4. **Restore**: Run restore script
5. **Configure**: Update application DATABASE_URL
6. **Test**: Verify application connectivity
7. **Cutover**: Update DNS/load balancer

## Backup Monitoring

### Set Up Alerts

Monitor backup success/failure with your monitoring system:

```bash
# Check if backup ran today
LATEST_BACKUP=$(ls -t /var/backups/neuravault/neuravault_backup_*.sql.gz | head -1)
BACKUP_AGE=$(( ($(date +%s) - $(stat -c %Y "$LATEST_BACKUP")) / 3600 ))

if [ $BACKUP_AGE -gt 26 ]; then
    echo "ALERT: No backup in last 26 hours"
    # Send alert
fi
```

### Backup Health Checks

```bash
# Verify backup exists
test -f /var/backups/neuravault/latest.sql.gz || echo "ERROR: No latest backup"

# Verify backup is not empty
SIZE=$(stat -c%s /var/backups/neuravault/latest.sql.gz)
if [ $SIZE -lt 1000000 ]; then
    echo "ERROR: Backup file too small ($SIZE bytes)"
fi

# Verify backup is not corrupted
gzip -t /var/backups/neuravault/latest.sql.gz || echo "ERROR: Backup corrupted"
```

## Testing Restore Procedure

**Test restores monthly** to ensure backups are valid:

1. Provision a test database server
2. Restore latest backup
3. Run application test suite
4. Verify data integrity
5. Document any issues
6. Update procedures if needed

### Test Restore Checklist

- [ ] Backup file integrity verified
- [ ] Database restored successfully
- [ ] All tables present
- [ ] pgvector extension enabled
- [ ] Sample queries return expected results
- [ ] Application can connect
- [ ] No errors in PostgreSQL logs

## Backup Storage

### Local Storage

- **Pros**: Fast, simple, no external dependencies
- **Cons**: Lost if server fails
- **Use for**: Development, staging

### Remote Storage (Recommended for Production)

```bash
# Sync to S3 after backup
aws s3 sync /var/backups/neuravault/ s3://neuravault-backups/ \
    --exclude "*" \
    --include "neuravault_backup_*.sql.gz"

# Or use rsync to remote server
rsync -avz /var/backups/neuravault/ backup-server:/backups/neuravault/
```

### Backup Encryption

For sensitive data, encrypt backups:

```bash
# Encrypt backup
gpg --symmetric --cipher-algo AES256 neuravault_backup_20260418_020000.sql.gz

# Decrypt for restore
gpg --decrypt neuravault_backup_20260418_020000.sql.gz.gpg | gunzip | psql ...
```

## Troubleshooting

### Backup Fails with "Permission Denied"

```bash
# Fix permissions
sudo chown -R neuravault:neuravault /var/backups/neuravault
sudo chmod 700 /var/backups/neuravault
```

### Restore Fails with "Extension vector does not exist"

```bash
# Install pgvector extension
sudo apt-get install postgresql-16-pgvector

# Enable in database
psql -d neuravault -c "CREATE EXTENSION vector;"
```

### Backup File Corrupted

```bash
# Check disk space
df -h /var/backups

# Check for I/O errors
dmesg | grep -i error

# Verify PostgreSQL is healthy
pg_isready -h localhost
```

## Security Considerations

1. **Encrypt backups** containing sensitive data
2. **Restrict access** to backup directory (chmod 700)
3. **Use strong passwords** for database users
4. **Rotate credentials** regularly
5. **Audit backup access** logs
6. **Test restore** in isolated environment

## Compliance

### GDPR

- Backups contain personal data
- Must be encrypted at rest
- Must be deleted after retention period
- Must be included in data export requests

### Data Retention

- Production: 30 days
- Staging: 7 days
- Development: 3 days

## Support

For backup/restore issues:
- Check logs: `/var/backups/neuravault/backup.log`
- PostgreSQL logs: `/var/log/postgresql/postgresql-16-main.log`
- Contact: ops@neuravault.app
