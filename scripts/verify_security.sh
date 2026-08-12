#!/bin/bash
# Security Verification Script
# Verifies all security fixes are properly implemented

set -e

echo "🔒 Neuravault Security Verification Script"
echo "=========================================="
echo ""

PASS=0
FAIL=0
WARN=0

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

pass() {
    echo -e "${GREEN}✓${NC} $1"
    ((PASS++))
}

fail() {
    echo -e "${RED}✗${NC} $1"
    ((FAIL++))
}

warn() {
    echo -e "${YELLOW}⚠${NC} $1"
    ((WARN++))
}

echo "1. Checking Environment Configuration..."
echo "----------------------------------------"

# Check .env file
if [ -f ".env" ]; then
    # Detect any Google API key by format (the previously exposed key value is
    # intentionally not embedded here to avoid re-committing the secret)
    if grep -qE "^GOOGLE_API_KEY=AIza[0-9A-Za-z_-]+" .env 2>/dev/null; then
        fail ".env contains a Google API key - confirm it is the newly rotated key"
    else
        pass ".env does not contain exposed credentials"
    fi

    if grep -q "JWT_SECRET=.*32" .env 2>/dev/null || [ $(grep "JWT_SECRET=" .env | cut -d'=' -f2 | wc -c) -gt 32 ]; then
        pass "JWT_SECRET appears to be sufficiently long"
    else
        fail "JWT_SECRET is too short (must be 32+ characters)"
    fi
else
    fail ".env file not found"
fi

# Check .env is in .gitignore
if grep -q "^\.env$" .gitignore 2>/dev/null; then
    pass ".env is in .gitignore"
else
    fail ".env is NOT in .gitignore - security risk!"
fi

echo ""
echo "2. Checking Docker Configuration..."
echo "----------------------------------------"

# Check docker-compose.yml for localhost bindings
if [ -f "docker-compose.yml" ]; then
    if grep -q "127.0.0.1:5432:5432" docker-compose.yml; then
        pass "PostgreSQL bound to localhost"
    else
        fail "PostgreSQL NOT bound to localhost"
    fi

    if grep -q "127.0.0.1:6379:6379" docker-compose.yml; then
        pass "Redis bound to localhost"
    else
        fail "Redis NOT bound to localhost"
    fi

    if grep -q "127.0.0.1:9000:9000" docker-compose.yml; then
        pass "MinIO bound to localhost"
    else
        fail "MinIO NOT bound to localhost"
    fi
else
    fail "docker-compose.yml not found"
fi

echo ""
echo "3. Checking Security Code Implementation..."
echo "----------------------------------------"

# Check webhook rate limiting
if [ -f "neuravault/backend/app/api/v1/subscriptions.py" ]; then
    if grep -q "webhook_rate_limit" neuravault/backend/app/api/v1/subscriptions.py; then
        pass "Webhook rate limiting implemented"
    else
        fail "Webhook rate limiting NOT implemented"
    fi
else
    warn "subscriptions.py not found"
fi

# Check input validation
if [ -f "neuravault/backend/app/api/v1/vaults.py" ]; then
    if grep -q "VaultCreate" neuravault/backend/app/api/v1/vaults.py; then
        pass "Input validation (Pydantic) implemented"
    else
        fail "Input validation NOT implemented"
    fi
else
    warn "vaults.py not found"
fi

# Check security monitoring
if [ -f "neuravault/backend/app/core/security_monitoring.py" ]; then
    pass "Security monitoring module exists"
else
    fail "Security monitoring module NOT found"
fi

# Check CORS validation
if [ -f "neuravault/backend/app/core/config.py" ]; then
    if grep -q "validate_cors_origins" neuravault/backend/app/core/config.py; then
        pass "CORS validation implemented"
    else
        fail "CORS validation NOT implemented"
    fi
else
    warn "config.py not found"
fi

echo ""
echo "4. Checking Production Configuration Files..."
echo "----------------------------------------"

if [ -f "nginx.conf" ]; then
    pass "nginx.conf exists"
else
    warn "nginx.conf not found (needed for production)"
fi

if [ -f "postgresql.conf" ]; then
    pass "postgresql.conf exists"
else
    warn "postgresql.conf not found (needed for production)"
fi

if [ -f "neuravault/frontend/public/.well-known/security.txt" ]; then
    pass "security.txt exists"
else
    warn "security.txt not found"
fi

echo ""
echo "5. Checking Documentation..."
echo "----------------------------------------"

if [ -f "SECURITY_FIXES_SUMMARY.md" ]; then
    pass "SECURITY_FIXES_SUMMARY.md exists"
else
    warn "SECURITY_FIXES_SUMMARY.md not found"
fi

if [ -f "SECURITY_DEPLOYMENT_CHECKLIST.md" ]; then
    pass "SECURITY_DEPLOYMENT_CHECKLIST.md exists"
else
    warn "SECURITY_DEPLOYMENT_CHECKLIST.md not found"
fi

if [ -f "scripts/rotate_secrets.sh" ]; then
    pass "scripts/rotate_secrets.sh exists"
else
    fail "Secret rotation script NOT found"
fi

echo ""
echo "6. Checking Running Services (if Docker is running)..."
echo "----------------------------------------"

if command -v docker-compose &> /dev/null; then
    if docker-compose ps &> /dev/null; then
        # Check if services are running
        if docker-compose ps | grep -q "neuravault-postgres.*Up"; then
            pass "PostgreSQL service is running"
        else
            warn "PostgreSQL service not running"
        fi

        if docker-compose ps | grep -q "neuravault-redis.*Up"; then
            pass "Redis service is running"
        else
            warn "Redis service not running"
        fi

        if docker-compose ps | grep -q "neuravault-backend.*Up"; then
            pass "Backend service is running"
        else
            warn "Backend service not running"
        fi
    else
        warn "Docker Compose services not running (run 'docker-compose up -d')"
    fi
else
    warn "docker-compose not found (skipping service checks)"
fi

echo ""
echo "7. Checking Network Security (if services running)..."
echo "----------------------------------------"

if command -v netstat &> /dev/null; then
    # Check PostgreSQL
    if netstat -tulpn 2>/dev/null | grep ":5432" | grep -q "127.0.0.1"; then
        pass "PostgreSQL listening on localhost only"
    elif netstat -tulpn 2>/dev/null | grep -q ":5432"; then
        fail "PostgreSQL listening on non-localhost interface!"
    else
        warn "PostgreSQL port not detected (service may not be running)"
    fi

    # Check Redis
    if netstat -tulpn 2>/dev/null | grep ":6379" | grep -q "127.0.0.1"; then
        pass "Redis listening on localhost only"
    elif netstat -tulpn 2>/dev/null | grep -q ":6379"; then
        fail "Redis listening on non-localhost interface!"
    else
        warn "Redis port not detected (service may not be running)"
    fi
else
    warn "netstat not available (skipping network checks)"
fi

echo ""
echo "========================================"
echo "Security Verification Summary"
echo "========================================"
echo -e "${GREEN}Passed: $PASS${NC}"
echo -e "${YELLOW}Warnings: $WARN${NC}"
echo -e "${RED}Failed: $FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ All critical security checks passed!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. If you haven't already, run: bash scripts/rotate_secrets.sh"
    echo "2. Revoke the old Google API key"
    echo "3. Complete the deployment checklist"
    exit 0
else
    echo -e "${RED}✗ Some security checks failed!${NC}"
    echo ""
    echo "Please fix the failed checks before deploying to production."
    exit 1
fi
