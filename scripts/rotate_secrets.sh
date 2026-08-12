#!/bin/bash
# rotate_secrets.sh - Automated secret rotation script
# Run this script to generate new secure credentials

set -e

echo "🔐 Neuravault Security Hardening Script"
echo "========================================"
echo ""

# Check if openssl is available
if ! command -v openssl &> /dev/null; then
    echo "❌ Error: openssl is required but not installed"
    exit 1
fi

# 1. Generate new JWT secret
echo "Generating new JWT secret..."
NEW_JWT_SECRET=$(openssl rand -base64 64 | tr -d '\n')
echo "✅ JWT secret generated (64 bytes)"

# 2. Generate new database password
echo "Generating new database password..."
NEW_DB_PASSWORD=$(openssl rand -base64 32 | tr -d '\n' | tr -d '=+/')
echo "✅ Database password generated"

# 3. Generate new MinIO password
echo "Generating new MinIO password..."
NEW_MINIO_PASSWORD=$(openssl rand -base64 32 | tr -d '\n' | tr -d '=+/')
echo "✅ MinIO password generated"

# 4. Create secure .env file
cat > .env.secure << EOF
# Generated: $(date -u +"%Y-%m-%d %H:%M:%S UTC")
# SECURITY: This file contains production secrets. Never commit to git.

# =============================================================================
# CRITICAL: REPLACE GOOGLE_API_KEY WITH YOUR NEW KEY
# =============================================================================
# 1. Go to: https://console.cloud.google.com/apis/credentials
# 2. Delete the old (compromised) key in Google Cloud Console
# 3. Create new key with IP restrictions
# 4. Replace the value below
GOOGLE_API_KEY=REPLACE_WITH_NEW_KEY_FROM_CONSOLE

# JWT Secret (Auto-generated - SECURE)
JWT_SECRET=${NEW_JWT_SECRET}

# Database (Auto-generated passwords)
POSTGRES_USER=neuravault
POSTGRES_PASSWORD=${NEW_DB_PASSWORD}
POSTGRES_DB=neuravault
DATABASE_URL=postgresql://neuravault:${NEW_DB_PASSWORD}@localhost:5432/neuravault

# Redis
REDIS_URL=redis://localhost:6379/0

# MinIO (Auto-generated password)
MINIO_ROOT_USER=admin
MINIO_ROOT_PASSWORD=${NEW_MINIO_PASSWORD}
S3_BUCKET=neuravault
S3_ENDPOINT=http://localhost:9000

# Environment
ENVIRONMENT=production
DEBUG=false
JWT_EXPIRY_HOURS=24

# CORS (Update with your production domain)
ALLOWED_ORIGINS=http://localhost:3000,https://yourdomain.com

# Optional: OpenAI (for Whisper)
OPENAI_API_KEY=

# Optional: Stripe
STRIPE_SECRET_KEY=
STRIPE_PRO_PRICE_ID=
STRIPE_TEAM_PRICE_ID=
STRIPE_WEBHOOK_SECRET=

# Optional: SMTP (for password reset)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASS=
SMTP_FROM=noreply@neuravault.app

# Optional: Google OAuth
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:5000/api/v1/gmail/callback
EOF

echo ""
echo "✅ Secure .env file created: .env.secure"
echo ""
echo "📋 NEXT STEPS (CRITICAL - DO THIS NOW):"
echo "========================================"
echo ""
echo "1. REVOKE OLD GOOGLE API KEY:"
echo "   → Go to: https://console.cloud.google.com/apis/credentials"
echo "   → Find the old (compromised) key in the credentials list"
echo "   → Click DELETE"
echo ""
echo "2. CREATE NEW GOOGLE API KEY:"
echo "   → Click 'Create Credentials' → 'API Key'"
echo "   → Click 'Restrict Key'"
echo "   → Add IP restrictions (your server IPs)"
echo "   → Copy the new key"
echo ""
echo "3. UPDATE .env.secure FILE:"
echo "   → Open .env.secure in a text editor"
echo "   → Replace GOOGLE_API_KEY with your new key"
echo "   → Update ALLOWED_ORIGINS with your production domain"
echo ""
echo "4. ACTIVATE NEW CONFIGURATION:"
echo "   → Run: mv .env .env.old.backup"
echo "   → Run: mv .env.secure .env"
echo "   → Run: chmod 600 .env"
echo ""
echo "5. UPDATE DATABASE PASSWORD:"
echo "   → Run: docker-compose up -d postgres"
echo "   → Run: docker-compose exec postgres psql -U postgres -d neuravault"
echo "   → Execute: ALTER USER neuravault WITH PASSWORD '${NEW_DB_PASSWORD}';"
echo "   → Type: \\q (to exit)"
echo ""
echo "6. RESTART ALL SERVICES:"
echo "   → Run: docker-compose down"
echo "   → Run: docker-compose up -d"
echo ""
echo "7. VERIFY EVERYTHING WORKS:"
echo "   → Check: http://localhost:3000"
echo "   → Check: http://localhost:5000/health"
echo ""
echo "⚠️  IMPORTANT: Keep .env.old.backup in a secure location temporarily"
echo "    in case you need to reference the old credentials during migration."
echo "    DELETE it after confirming everything works."
echo ""
echo "🔒 Database password: ${NEW_DB_PASSWORD}"
echo "    (Save this securely - you'll need it for step 5)"
echo ""
