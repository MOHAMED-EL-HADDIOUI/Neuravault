#!/bin/bash
#
# PostgreSQL Backup Script for Neuravault
#
# This script creates compressed backups of the PostgreSQL database
# with automatic rotation and retention management.
#
# Usage:
#   ./backup_database.sh
#
# Environment variables required:
#   DATABASE_URL - PostgreSQL connection string
#   BACKUP_DIR - Directory to store backups (default: /var/backups/neuravault)
#   BACKUP_RETENTION_DAYS - Number of days to keep backups (default: 30)
#

set -euo pipefail

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/var/backups/neuravault}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="neuravault_backup_${TIMESTAMP}.sql.gz"
LOG_FILE="${BACKUP_DIR}/backup.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

# Check if DATABASE_URL is set
if [ -z "${DATABASE_URL:-}" ]; then
    error "DATABASE_URL environment variable is not set"
    exit 1
fi

# Parse DATABASE_URL
# Format: postgresql://user:password@host:port/database
DB_USER=$(echo "$DATABASE_URL" | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')
DB_PASS=$(echo "$DATABASE_URL" | sed -n 's/.*:\/\/[^:]*:\([^@]*\)@.*/\1/p')
DB_HOST=$(echo "$DATABASE_URL" | sed -n 's/.*@\([^:]*\):.*/\1/p')
DB_PORT=$(echo "$DATABASE_URL" | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
DB_NAME=$(echo "$DATABASE_URL" | sed -n 's/.*\/\([^?]*\).*/\1/p')

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

log "Starting database backup..."
log "Database: $DB_NAME"
log "Host: $DB_HOST:$DB_PORT"
log "Backup file: $BACKUP_FILE"

# Set PostgreSQL password
export PGPASSWORD="$DB_PASS"

# Create backup
if pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
    --format=plain \
    --no-owner \
    --no-acl \
    --verbose \
    2>> "$LOG_FILE" | gzip > "${BACKUP_DIR}/${BACKUP_FILE}"; then

    BACKUP_SIZE=$(du -h "${BACKUP_DIR}/${BACKUP_FILE}" | cut -f1)
    success "Backup completed successfully"
    log "Backup size: $BACKUP_SIZE"
    log "Backup location: ${BACKUP_DIR}/${BACKUP_FILE}"
else
    error "Backup failed"
    exit 1
fi

# Unset password
unset PGPASSWORD

# Create a "latest" symlink
ln -sf "$BACKUP_FILE" "${BACKUP_DIR}/latest.sql.gz"
log "Updated 'latest' symlink"

# Clean up old backups
log "Cleaning up backups older than ${BACKUP_RETENTION_DAYS} days..."
DELETED_COUNT=$(find "$BACKUP_DIR" -name "neuravault_backup_*.sql.gz" -type f -mtime +${BACKUP_RETENTION_DAYS} -delete -print | wc -l)

if [ "$DELETED_COUNT" -gt 0 ]; then
    log "Deleted $DELETED_COUNT old backup(s)"
else
    log "No old backups to delete"
fi

# List current backups
BACKUP_COUNT=$(find "$BACKUP_DIR" -name "neuravault_backup_*.sql.gz" -type f | wc -l)
TOTAL_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)
log "Current backup count: $BACKUP_COUNT"
log "Total backup size: $TOTAL_SIZE"

# Verify backup integrity
log "Verifying backup integrity..."
if gzip -t "${BACKUP_DIR}/${BACKUP_FILE}" 2>> "$LOG_FILE"; then
    success "Backup integrity verified"
else
    error "Backup integrity check failed"
    exit 1
fi

success "Backup process completed successfully"

# Optional: Send notification (uncomment if using a notification service)
# curl -X POST "https://your-notification-service.com/webhook" \
#     -H "Content-Type: application/json" \
#     -d "{\"message\": \"Database backup completed: ${BACKUP_FILE}\", \"status\": \"success\"}"

exit 0
