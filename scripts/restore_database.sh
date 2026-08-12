#!/bin/bash
#
# PostgreSQL Restore Script for Neuravault
#
# This script restores a PostgreSQL database from a backup file.
#
# Usage:
#   ./restore_database.sh <backup_file>
#   ./restore_database.sh latest  # Restores from latest backup
#
# Environment variables required:
#   DATABASE_URL - PostgreSQL connection string
#   BACKUP_DIR - Directory where backups are stored (default: /var/backups/neuravault)
#

set -euo pipefail

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/var/backups/neuravault}"
LOG_FILE="${BACKUP_DIR}/restore.log"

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

# Check arguments
if [ $# -eq 0 ]; then
    error "Usage: $0 <backup_file|latest>"
    error "Example: $0 neuravault_backup_20260418_120000.sql.gz"
    error "Example: $0 latest"
    exit 1
fi

# Check if DATABASE_URL is set
if [ -z "${DATABASE_URL:-}" ]; then
    error "DATABASE_URL environment variable is not set"
    exit 1
fi

# Determine backup file
if [ "$1" = "latest" ]; then
    BACKUP_FILE="${BACKUP_DIR}/latest.sql.gz"
    if [ ! -f "$BACKUP_FILE" ]; then
        error "Latest backup not found at $BACKUP_FILE"
        exit 1
    fi
else
    if [ -f "$1" ]; then
        BACKUP_FILE="$1"
    elif [ -f "${BACKUP_DIR}/$1" ]; then
        BACKUP_FILE="${BACKUP_DIR}/$1"
    else
        error "Backup file not found: $1"
        exit 1
    fi
fi

# Parse DATABASE_URL
DB_USER=$(echo "$DATABASE_URL" | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')
DB_PASS=$(echo "$DATABASE_URL" | sed -n 's/.*:\/\/[^:]*:\([^@]*\)@.*/\1/p')
DB_HOST=$(echo "$DATABASE_URL" | sed -n 's/.*@\([^:]*\):.*/\1/p')
DB_PORT=$(echo "$DATABASE_URL" | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
DB_NAME=$(echo "$DATABASE_URL" | sed -n 's/.*\/\([^?]*\).*/\1/p')

log "Starting database restore..."
log "Database: $DB_NAME"
log "Host: $DB_HOST:$DB_PORT"
log "Backup file: $BACKUP_FILE"

# Verify backup integrity
log "Verifying backup integrity..."
if ! gzip -t "$BACKUP_FILE" 2>> "$LOG_FILE"; then
    error "Backup file is corrupted"
    exit 1
fi
success "Backup integrity verified"

# Confirmation prompt
warning "⚠️  WARNING: This will DROP and recreate the database '$DB_NAME'"
warning "⚠️  All existing data will be LOST"
echo -n "Are you sure you want to continue? (yes/no): "
read -r CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    log "Restore cancelled by user"
    exit 0
fi

# Set PostgreSQL password
export PGPASSWORD="$DB_PASS"

# Drop existing connections
log "Terminating existing connections..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d postgres -c \
    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$DB_NAME' AND pid <> pg_backend_pid();" \
    2>> "$LOG_FILE" || warning "Could not terminate all connections"

# Drop and recreate database
log "Dropping database..."
dropdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" --if-exists "$DB_NAME" 2>> "$LOG_FILE"

log "Creating database..."
createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" "$DB_NAME" 2>> "$LOG_FILE"

# Enable pgvector extension
log "Enabling pgvector extension..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>> "$LOG_FILE"

# Restore backup
log "Restoring backup..."
if gunzip -c "$BACKUP_FILE" | psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" \
    --quiet \
    2>> "$LOG_FILE"; then
    success "Database restored successfully"
else
    error "Restore failed"
    exit 1
fi

# Unset password
unset PGPASSWORD

# Verify restore
log "Verifying restore..."
export PGPASSWORD="$DB_PASS"
TABLE_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c \
    "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" 2>> "$LOG_FILE" | xargs)
unset PGPASSWORD

log "Restored table count: $TABLE_COUNT"

if [ "$TABLE_COUNT" -gt 0 ]; then
    success "Restore verification passed"
else
    warning "No tables found after restore - this may indicate an issue"
fi

success "Restore process completed successfully"

# Optional: Send notification
# curl -X POST "https://your-notification-service.com/webhook" \
#     -H "Content-Type: application/json" \
#     -d "{\"message\": \"Database restored from: ${BACKUP_FILE}\", \"status\": \"success\"}"

exit 0
