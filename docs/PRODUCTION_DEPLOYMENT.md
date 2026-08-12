# Production Deployment Guide

## Prerequisites

- Docker & Docker Compose installed
- Domain name configured
- SSL certificates ready
- PostgreSQL 16 with pgvector
- Redis 7.2+
- Minimum 4GB RAM, 2 CPU cores

---

## 1. Server Setup

### Install Dependencies

```bash
# Ubuntu 22.04 LTS
sudo apt update && sudo apt upgrade -y
sudo apt install -y docker.io docker-compose git nginx certbot python3-certbot-nginx

# Start Docker
sudo systemctl enable docker
sudo systemctl start docker
```

### Clone Repository

```bash
cd /opt
sudo git clone https://github.com/yourusername/neuravault.git
cd neuravault
```

---

## 2. Environment Configuration

### Generate Secrets

```bash
# Generate JWT secret (minimum 32 characters)
openssl rand -base64 64

# Generate database password
openssl rand -base64 32

# Generate CSRF secret
openssl rand -hex 32
```

### Create Production .env

```bash
cd /opt/neuravault
sudo nano .env
```

```env
# CRITICAL: Use strong, unique values for production
ENVIRONMENT=production
DEBUG=false

# Database
DATABASE_URL=postgresql://neuravault:STRONG_PASSWORD_HERE@postgres:5432/neuravault
REDIS_URL=redis://redis:6379/0

# Security
JWT_SECRET=GENERATED_SECRET_FROM_OPENSSL
CSRF_SECRET=GENERATED_CSRF_SECRET

# API Keys
GOOGLE_API_KEY=your_production_gemini_key
OPENAI_API_KEY=your_production_openai_key
STRIPE_SECRET_KEY=your_production_stripe_key

# Sentry (Error Tracking)
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
APP_VERSION=1.0.0

# Email (Digests)
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASS=your_sendgrid_api_key
SMTP_FROM=noreply@neuravault.app

# Storage (S3/MinIO)
S3_ENDPOINT=https://s3.amazonaws.com
S3_ACCESS_KEY=your_s3_access_key
S3_SECRET_KEY=your_s3_secret_key
S3_BUCKET=neuravault-production

# Frontend
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

### Set Permissions

```bash
sudo chmod 600 .env
sudo chown root:root .env
```

---

## 3. Database Setup

### Initialize PostgreSQL

```bash
# Start database
docker-compose up -d postgres

# Wait for database to be ready
sleep 10

# Run migrations
docker-compose exec backend alembic upgrade head

# Verify
docker-compose exec postgres psql -U neuravault -d neuravault -c "\dt"
```

### Configure Backups

```bash
# Create backup directory
sudo mkdir -p /var/backups/neuravault
sudo chown -R 1000:1000 /var/backups/neuravault

# Set up cron job
sudo crontab -e

# Add this line (runs daily at 2 AM)
0 2 * * * /opt/neuravault/scripts/backup_database.sh >> /var/log/neuravault/backup.log 2>&1
```

---

## 4. SSL Configuration

### Option A: Let's Encrypt (Recommended)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Get certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com -d api.yourdomain.com

# Auto-renewal (already configured by certbot)
sudo certbot renew --dry-run
```

### Option B: Custom Certificate

```bash
# Copy certificates
sudo mkdir -p /etc/nginx/ssl
sudo cp your-cert.crt /etc/nginx/ssl/
sudo cp your-key.key /etc/nginx/ssl/
sudo chmod 600 /etc/nginx/ssl/*
```

---

## 5. Nginx Reverse Proxy

### Configure Nginx

```bash
sudo nano /etc/nginx/sites-available/neuravault
```

```nginx
# API Backend
upstream backend {
    server localhost:5000;
}

# Frontend
upstream frontend {
    server localhost:3000;
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com api.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

# Frontend
server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req zone=api_limit burst=20 nodelay;

    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}

# API Backend
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=backend_limit:10m rate=30r/s;
    limit_req zone=backend_limit burst=50 nodelay;

    location / {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Health check endpoint (no rate limit)
    location /health {
        proxy_pass http://backend;
        access_log off;
    }
}
```

### Enable Site

```bash
sudo ln -s /etc/nginx/sites-available/neuravault /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 6. Start Services

### Build and Start

```bash
cd /opt/neuravault

# Build images
docker-compose -f docker-compose.prod.yml build

# Start all services
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

### Verify Services

```bash
# Check health endpoints
curl https://api.yourdomain.com/health
curl https://api.yourdomain.com/readiness

# Check frontend
curl https://yourdomain.com

# Check Celery workers
docker-compose -f docker-compose.prod.yml exec celery-worker celery -A app.workers.celery_app inspect active
```

---

## 7. Monitoring Setup

### Prometheus Configuration

```bash
sudo mkdir -p /opt/prometheus
sudo nano /opt/prometheus/prometheus.yml
```

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'neuravault-backend'
    static_configs:
      - targets: ['localhost:5000']
    metrics_path: '/metrics'

  - job_name: 'postgres'
    static_configs:
      - targets: ['localhost:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['localhost:9121']
```

### Grafana Dashboards

```bash
# Access Grafana
http://localhost:3001

# Import dashboards:
# - PostgreSQL: Dashboard ID 9628
# - Redis: Dashboard ID 11835
# - FastAPI: Dashboard ID 14280
```

---

## 8. Security Hardening

### Firewall Configuration

```bash
# Enable UFW
sudo ufw enable

# Allow SSH
sudo ufw allow 22/tcp

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Check status
sudo ufw status
```

### Fail2Ban

```bash
# Install
sudo apt install fail2ban

# Configure
sudo nano /etc/fail2ban/jail.local
```

```ini
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true

[nginx-limit-req]
enabled = true
filter = nginx-limit-req
logpath = /var/log/nginx/error.log
```

```bash
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

---

## 9. Logging

### Centralized Logging

```bash
# Create log directory
sudo mkdir -p /var/log/neuravault
sudo chown -R 1000:1000 /var/log/neuravault

# Configure log rotation
sudo nano /etc/logrotate.d/neuravault
```

```
/var/log/neuravault/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 neuravault neuravault
    sharedscripts
    postrotate
        docker-compose -f /opt/neuravault/docker-compose.prod.yml restart backend
    endscript
}
```

---

## 10. Post-Deployment Verification

### Checklist

```bash
# 1. Health checks
curl https://api.yourdomain.com/health
curl https://api.yourdomain.com/readiness

# 2. Database connectivity
docker-compose exec backend python -c "from app.core.database import engine; engine.connect()"

# 3. Redis connectivity
docker-compose exec backend python -c "import redis; r=redis.from_url('redis://redis:6379/0'); r.ping()"

# 4. Celery workers
docker-compose exec celery-worker celery -A app.workers.celery_app inspect ping

# 5. SSL certificate
openssl s_client -connect yourdomain.com:443 -servername yourdomain.com

# 6. Backup script
sudo /opt/neuravault/scripts/backup_database.sh

# 7. Load test
k6 run tests/load/load-test.js --vus 10 --duration 30s
```

---

## 11. Monitoring & Alerts

### Set Up Alerts

```bash
# Sentry alerts (configured in Sentry dashboard)
# - Error rate > 1%
# - Response time > 2s
# - New error types

# Prometheus alerts
# - Database connections > 80%
# - Redis memory > 90%
# - Disk space < 10%
# - CPU usage > 80%
```

---

## 12. Maintenance

### Daily Tasks
- Check error logs: `docker-compose logs --tail=100 backend`
- Verify backups: `ls -lh /var/backups/neuravault/`
- Monitor disk space: `df -h`

### Weekly Tasks
- Review Sentry errors
- Check Grafana dashboards
- Test backup restore procedure
- Review security logs

### Monthly Tasks
- Update dependencies
- Rotate secrets
- Security audit
- Performance review

---

## Troubleshooting

### Service Won't Start

```bash
# Check logs
docker-compose logs backend

# Check environment
docker-compose exec backend env | grep -E "DATABASE_URL|REDIS_URL"

# Restart services
docker-compose restart
```

### Database Connection Issues

```bash
# Check PostgreSQL
docker-compose exec postgres pg_isready

# Check connections
docker-compose exec postgres psql -U neuravault -c "SELECT count(*) FROM pg_stat_activity;"

# Reset connections
docker-compose restart postgres
```

### High Memory Usage

```bash
# Check container stats
docker stats

# Restart specific service
docker-compose restart backend

# Clear Redis cache
docker-compose exec redis redis-cli FLUSHDB
```

---

## Rollback Procedure

```bash
# 1. Stop services
docker-compose down

# 2. Restore database
sudo /opt/neuravault/scripts/restore_database.sh /var/backups/neuravault/latest.sql.gz

# 3. Checkout previous version
git checkout <previous-tag>

# 4. Rebuild and restart
docker-compose build
docker-compose up -d

# 5. Verify
curl https://api.yourdomain.com/health
```

---

## Support

- Documentation: https://docs.neuravault.app
- Issues: https://github.com/yourusername/neuravault/issues
- Email: support@neuravault.app
