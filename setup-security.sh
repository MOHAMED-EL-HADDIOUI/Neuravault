#!/bin/bash
# 🔒 Neuravault Security Setup Script
# This script completes all remaining security configuration tasks

set -e  # Exit on error

echo "🔒 Neuravault Security Setup"
echo "=============================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running from correct directory
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}❌ Error: Please run this script from the project root directory${NC}"
    exit 1
fi

echo "📋 Step 1: Generating New Secrets"
echo "=================================="

# Generate new JWT secret
JWT_SECRET=$(openssl rand -base64 64 | tr -d '\n')
echo -e "${GREEN}✅ Generated new JWT_SECRET${NC}"

# Generate new Flower password
FLOWER_PASSWORD=$(openssl rand -base64 32 | tr -d '\n')
echo -e "${GREEN}✅ Generated new FLOWER_PASSWORD${NC}"

# Generate new database password
DB_PASSWORD=$(openssl rand -base64 32 | tr -d '\n' | tr '+/' '-_')
echo -e "${GREEN}✅ Generated new database password${NC}"

echo ""
echo "📋 Step 2: Creating Secure .env File"
echo "====================================="

# Backup existing .env if it exists
if [ -f "neuravault/backend/.env" ]; then
    cp neuravault/backend/.env neuravault/backend/.env.backup.$(date +%Y%m%d_%H%M%S)
    echo -e "${YELLOW}⚠️  Backed up existing .env file${NC}"
fi

# Create new secure .env file
cat > neuravault/backend/.env << EOF
# ⚠️ SECURITY: This file is auto-generated with secure random secrets
# ⚠️ Generated on: $(date)
# ⚠️ NEVER commit this file to version control

# API Keys - REPLACE WITH YOUR ACTUAL KEYS
GOOGLE_API_KEY=REPLACE_WITH_YOUR_GOOGLE_API_KEY

# Database
DATABASE_URL=postgresql://neuravault:${DB_PASSWORD}@localhost:5432/neuravault

# Redis
REDIS_URL=redis://localhost:6379/0

# Auth (Auto-generated secure secret)
JWT_SECRET=${JWT_SECRET}
JWT_EXPIRY_HOURS=24

# Optional - OpenAI for Whisper transcription
OPENAI_API_KEY=

# Optional - Stripe for subscriptions
STRIPE_SECRET_KEY=

# Optional - Gmail integration
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:5000/api/v1/gmail/callback

# Optional - Email digests
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASS=
SMTP_FROM=noreply@neuravault.app

# Celery Flower Monitoring (Auto-generated secure password)
FLOWER_USER=admin
FLOWER_PASSWORD=${FLOWER_PASSWORD}

# App
DEBUG=false
ENVIRONMENT=development
EOF

echo -e "${GREEN}✅ Created secure .env file with auto-generated secrets${NC}"

# Create frontend .env
cat > neuravault/frontend/.env << EOF
# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:5000
NEXT_PUBLIC_APP_URL=http://localhost:3000
EOF

echo -e "${GREEN}✅ Created frontend .env file${NC}"

echo ""
echo "📋 Step 3: Updating .gitignore"
echo "==============================="

# Ensure .env files are in .gitignore
if ! grep -q "^\.env$" .gitignore 2>/dev/null; then
    cat >> .gitignore << EOF

# Environment variables (NEVER commit these)
.env
.env.local
.env.*.local
**/.env
**/.env.local
!.env.example
!**/.env.example
EOF
    echo -e "${GREEN}✅ Updated .gitignore to prevent future secret leaks${NC}"
else
    echo -e "${GREEN}✅ .gitignore already configured${NC}"
fi

echo ""
echo "📋 Step 4: Displaying Generated Credentials"
echo "============================================"

echo ""
echo -e "${YELLOW}🔑 IMPORTANT: Save these credentials securely!${NC}"
echo ""
echo "Flower UI Credentials:"
echo "  Username: admin"
echo "  Password: ${FLOWER_PASSWORD}"
echo ""
echo "Database Password: ${DB_PASSWORD}"
echo ""
echo -e "${RED}⚠️  ACTION REQUIRED:${NC}"
echo "1. Update GOOGLE_API_KEY in neuravault/backend/.env with your actual key"
echo "2. Update docker-compose.yml POSTGRES_PASSWORD to: ${DB_PASSWORD}"
echo ""

# Create credentials file
cat > .credentials.txt << EOF
Neuravault Security Credentials
Generated: $(date)

Flower UI:
  URL: http://localhost:5555
  Username: admin
  Password: ${FLOWER_PASSWORD}

Database:
  Password: ${DB_PASSWORD}

JWT Secret: ${JWT_SECRET}

⚠️  KEEP THIS FILE SECURE - DELETE AFTER SAVING TO PASSWORD MANAGER
EOF

echo -e "${GREEN}✅ Credentials saved to .credentials.txt${NC}"
echo -e "${YELLOW}⚠️  Remember to delete .credentials.txt after saving to your password manager!${NC}"

echo ""
echo "📋 Step 5: Updating Docker Compose"
echo "==================================="

# Update docker-compose.yml with new password
if [ -f "docker-compose.yml" ]; then
    # Create backup
    cp docker-compose.yml docker-compose.yml.backup.$(date +%Y%m%d_%H%M%S)

    # Update POSTGRES_PASSWORD
    sed -i.bak "s/POSTGRES_PASSWORD:.*$/POSTGRES_PASSWORD: ${DB_PASSWORD}/" docker-compose.yml
    rm docker-compose.yml.bak 2>/dev/null || true

    echo -e "${GREEN}✅ Updated docker-compose.yml with new database password${NC}"
fi

echo ""
echo "📋 Step 6: Testing Configuration"
echo "================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker is running${NC}"

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ docker-compose not found. Please install docker-compose.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ docker-compose is available${NC}"

echo ""
echo "🎉 Security Setup Complete!"
echo "==========================="
echo ""
echo "Next steps:"
echo "1. Update GOOGLE_API_KEY in neuravault/backend/.env"
echo "2. Run: docker-compose down"
echo "3. Run: docker-compose up -d"
echo "4. Run: ./verify-security.sh to test all fixes"
echo ""
echo -e "${YELLOW}⚠️  CRITICAL: Remove secrets from git history:${NC}"
echo "   git filter-branch --force --index-filter \\"
echo "     'git rm --cached --ignore-unmatch neuravault/backend/.env neuravault/frontend/.env .env' \\"
echo "     --prune-empty --tag-name-filter cat -- --all"
echo ""
echo -e "${GREEN}✅ All security fixes are now configured!${NC}"
