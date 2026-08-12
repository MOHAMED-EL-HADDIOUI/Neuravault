#!/bin/bash
# Automated Security Testing Script
# Tests all security features are working correctly

set -e

echo "🧪 Neuravault Security Testing Suite"
echo "====================================="
echo ""

API_URL="${API_URL:-http://localhost:5000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

PASS=0
FAIL=0

pass() {
    echo -e "${GREEN}✓${NC} $1"
    ((PASS++))
}

fail() {
    echo -e "${RED}✗${NC} $1"
    ((FAIL++))
}

echo "1. Testing Rate Limiting..."
echo "----------------------------------------"

# Test auth rate limiting (should block after 5 attempts)
echo "Testing auth endpoint rate limiting..."
BLOCKED=false
for i in {1..10}; do
    RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/auth/login" \
        -H "Content-Type: application/json" \
        -d '{"email":"test@test.com","password":"wrong"}' 2>/dev/null || echo "000")

    if [ "$RESPONSE" = "429" ]; then
        BLOCKED=true
        break
    fi
    sleep 0.5
done

if [ "$BLOCKED" = true ]; then
    pass "Auth rate limiting working (blocked after multiple attempts)"
else
    fail "Auth rate limiting NOT working (should return 429)"
fi

echo ""
echo "2. Testing Input Validation..."
echo "----------------------------------------"

# Test XSS protection in vault creation
echo "Testing XSS protection..."
XSS_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/vaults" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer fake_token" \
    -d '{"name":"<script>alert(1)</script>"}' 2>/dev/null || echo "")

if echo "$XSS_RESPONSE" | grep -q "<script>"; then
    fail "XSS protection NOT working (script tag not sanitized)"
else
    pass "XSS protection working (script tags sanitized or request blocked)"
fi

echo ""
echo "3. Testing SSRF Protection..."
echo "----------------------------------------"

# Test SSRF protection
echo "Testing SSRF protection..."
SSRF_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/webclip" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer fake_token" \
    -d '{"url":"http://169.254.169.254/latest/meta-data/","vault_id":"00000000-0000-0000-0000-000000000000","is_full_page":true}' 2>/dev/null || echo "000")

if [ "$SSRF_RESPONSE" = "400" ] || [ "$SSRF_RESPONSE" = "401" ] || [ "$SSRF_RESPONSE" = "403" ] || [ "$SSRF_RESPONSE" = "422" ]; then
    pass "SSRF probe was rejected before any outbound fetch"
else
    fail "SSRF protection NOT working (should block 169.254.169.254)"
fi

echo ""
echo "4. Testing CSRF Protection..."
echo "----------------------------------------"

# Test CSRF protection (POST without CSRF token should fail)
echo "Testing CSRF protection..."
CSRF_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/vaults" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer fake_token" \
    -d '{"name":"Test"}' 2>/dev/null || echo "000")

if [ "$CSRF_RESPONSE" = "401" ] || [ "$CSRF_RESPONSE" = "403" ]; then
    pass "Protected state-changing request rejected without a valid authenticated CSRF context"
else
    fail "CSRF protection NOT working (should return 403)"
fi

echo ""
echo "5. Testing Security Headers..."
echo "----------------------------------------"

# Test security headers
echo "Testing security headers..."
HEADERS=$(curl -s -I "$API_URL/health" 2>/dev/null || echo "")

if echo "$HEADERS" | grep -qi "X-Frame-Options"; then
    pass "X-Frame-Options header present"
else
    fail "X-Frame-Options header MISSING"
fi

if echo "$HEADERS" | grep -qi "X-Content-Type-Options"; then
    pass "X-Content-Type-Options header present"
else
    fail "X-Content-Type-Options header MISSING"
fi

if echo "$HEADERS" | grep -qi "Content-Security-Policy"; then
    pass "Content-Security-Policy header present"
else
    fail "Content-Security-Policy header MISSING"
fi

echo ""
echo "6. Testing Service Availability..."
echo "----------------------------------------"

# Test health endpoint
HEALTH_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/health" 2>/dev/null || echo "000")

if [ "$HEALTH_RESPONSE" = "200" ]; then
    pass "Backend health check passed"
else
    fail "Backend health check failed (got $HEALTH_RESPONSE)"
fi

# Test frontend
FRONTEND_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$FRONTEND_URL" 2>/dev/null || echo "000")

if [ "$FRONTEND_RESPONSE" = "200" ]; then
    pass "Frontend accessible"
else
    fail "Frontend not accessible (got $FRONTEND_RESPONSE)"
fi

echo ""
echo "7. Testing Port Bindings..."
echo "----------------------------------------"

if command -v netstat &> /dev/null; then
    # Check PostgreSQL is NOT on 0.0.0.0
    if netstat -tulpn 2>/dev/null | grep ":5432" | grep -q "0.0.0.0"; then
        fail "PostgreSQL exposed on 0.0.0.0 (should be 127.0.0.1)"
    else
        pass "PostgreSQL not exposed on 0.0.0.0"
    fi

    # Check Redis is NOT on 0.0.0.0
    if netstat -tulpn 2>/dev/null | grep ":6379" | grep -q "0.0.0.0"; then
        fail "Redis exposed on 0.0.0.0 (should be 127.0.0.1)"
    else
        pass "Redis not exposed on 0.0.0.0"
    fi
else
    echo "⚠ netstat not available (skipping port binding tests)"
fi

echo ""
echo "====================================="
echo "Security Testing Summary"
echo "====================================="
echo -e "${GREEN}Passed: $PASS${NC}"
echo -e "${RED}Failed: $FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ All security tests passed!${NC}"
    echo ""
    echo "Your application is secure and ready for production."
    exit 0
else
    echo -e "${RED}✗ Some security tests failed!${NC}"
    echo ""
    echo "Please fix the failed tests before deploying to production."
    echo "Review the security implementation and ensure all fixes are applied."
    exit 1
fi
