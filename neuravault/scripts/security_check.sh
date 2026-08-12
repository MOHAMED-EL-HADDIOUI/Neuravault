#!/bin/bash
# Security validation script for Neuravault
# Tests security features against a running instance

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
API_URL="${API_URL:-http://localhost:5000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"

echo "=========================================="
echo "Neuravault Security Validation"
echo "=========================================="
echo "API URL: $API_URL"
echo "Frontend URL: $FRONTEND_URL"
echo ""

# Test counter
PASSED=0
FAILED=0
WARNINGS=0

# Helper functions
pass() {
    echo -e "${GREEN}✓ PASS${NC}: $1"
    ((PASSED++))
}

fail() {
    echo -e "${RED}✗ FAIL${NC}: $1"
    ((FAILED++))
}

warn() {
    echo -e "${YELLOW}⚠ WARN${NC}: $1"
    ((WARNINGS++))
}

# Test 1: Security Headers
echo "Testing Security Headers..."
HEADERS=$(curl -s -I "$API_URL/health")

if echo "$HEADERS" | grep -q "X-Frame-Options: DENY"; then
    pass "X-Frame-Options header present"
else
    fail "X-Frame-Options header missing"
fi

if echo "$HEADERS" | grep -q "X-Content-Type-Options: nosniff"; then
    pass "X-Content-Type-Options header present"
else
    fail "X-Content-Type-Options header missing"
fi

if echo "$HEADERS" | grep -q "Content-Security-Policy"; then
    pass "Content-Security-Policy header present"
else
    fail "Content-Security-Policy header missing"
fi

if echo "$HEADERS" | grep -q "Referrer-Policy"; then
    pass "Referrer-Policy header present"
else
    fail "Referrer-Policy header missing"
fi

if echo "$HEADERS" | grep -q "Permissions-Policy"; then
    pass "Permissions-Policy header present"
else
    fail "Permissions-Policy header missing"
fi

# Test 2: HTTPS Redirect (if in production)
echo ""
echo "Testing HTTPS Configuration..."
if echo "$API_URL" | grep -q "https://"; then
    if echo "$HEADERS" | grep -q "Strict-Transport-Security"; then
        pass "HSTS header present (production)"
    else
        warn "HSTS header missing (should be present in production)"
    fi
else
    warn "Not testing HSTS (not using HTTPS)"
fi

# Test 3: Authentication
echo ""
echo "Testing Authentication..."
AUTH_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/api/v1/vaults/me")
if [ "$AUTH_RESPONSE" = "401" ]; then
    pass "Protected endpoints require authentication"
else
    fail "Protected endpoints accessible without authentication (got $AUTH_RESPONSE)"
fi

# Test 4: Rate Limiting
echo ""
echo "Testing Rate Limiting..."
echo "Making 20 rapid requests to login endpoint..."
RATE_LIMITED=false
for i in {1..20}; do
    RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/auth/login" \
        -H "Content-Type: application/json" \
        -d '{"email":"test@example.com","password":"wrong"}')
    if [ "$RESPONSE" = "429" ]; then
        RATE_LIMITED=true
        break
    fi
done

if [ "$RATE_LIMITED" = true ]; then
    pass "Rate limiting is active"
else
    warn "Rate limiting not triggered (may need more requests or different endpoint)"
fi

# Test 5: CORS
echo ""
echo "Testing CORS Configuration..."
CORS_RESPONSE=$(curl -s -I -X OPTIONS "$API_URL/api/v1/vaults/me" \
    -H "Origin: http://localhost:3000" \
    -H "Access-Control-Request-Method: GET")

if echo "$CORS_RESPONSE" | grep -q "Access-Control-Allow-Origin"; then
    pass "CORS headers present"
else
    fail "CORS headers missing"
fi

# Test 6: SQL Injection Protection
echo ""
echo "Testing SQL Injection Protection..."
SQL_INJECTION_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"admin'\'' OR '\''1'\''='\''1","password":"anything"}')

if [ "$SQL_INJECTION_RESPONSE" != "500" ]; then
    pass "SQL injection attempt handled gracefully (no server error)"
else
    fail "SQL injection caused server error"
fi

# Test 7: XSS Protection
echo ""
echo "Testing XSS Protection..."
# This is a basic test - real XSS testing requires browser automation
XSS_EMAIL="xss-$RANDOM@example.com"
XSS_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"email\":\"$XSS_EMAIL\",\"password\":\"Test123!A\",\"name\":\"<script>alert(1)</script>\"}")

if echo "$XSS_RESPONSE" | grep -q "<script>"; then
    warn "Potential XSS vulnerability - script tags not sanitized"
else
    pass "XSS protection active (script tags handled)"
fi

# Test 8: File Upload Size Limit
echo ""
echo "Testing File Upload Limits..."
# Create a 1MB test file
dd if=/dev/zero of=/tmp/test_upload.txt bs=1M count=1 2>/dev/null

UPLOAD_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/documents/upload?vault_id=00000000-0000-0000-0000-000000000000" \
    -F "file=@/tmp/test_upload.txt")

if [ "$UPLOAD_RESPONSE" = "401" ]; then
    pass "File upload requires authentication"
else
    warn "File upload endpoint returned $UPLOAD_RESPONSE (expected 401 without auth)"
fi

rm -f /tmp/test_upload.txt

# Test 9: API Documentation in Production
echo ""
echo "Testing API Documentation Exposure..."
DOCS_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/docs")

if echo "$API_URL" | grep -q "localhost"; then
    if [ "$DOCS_RESPONSE" = "200" ]; then
        pass "API docs accessible in development"
    else
        warn "API docs not accessible (expected in development)"
    fi
else
    if [ "$DOCS_RESPONSE" = "404" ] || [ "$DOCS_RESPONSE" = "403" ]; then
        pass "API docs disabled in production"
    else
        fail "API docs accessible in production (should be disabled)"
    fi
fi

# Test 10: Security.txt
echo ""
echo "Testing Security.txt..."
SECURITY_TXT=$(curl -s "$FRONTEND_URL/.well-known/security.txt")

if echo "$SECURITY_TXT" | grep -q "Contact:"; then
    pass "security.txt file present"
else
    warn "security.txt file missing or incomplete"
fi

# Test 11: Password Policy
echo ""
echo "Testing Password Policy..."
WEAK_EMAIL="weak-$RANDOM@example.com"
WEAK_PASSWORD_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"email\":\"$WEAK_EMAIL\",\"password\":\"123456\",\"name\":\"Test\"}")

if echo "$WEAK_PASSWORD_RESPONSE" | grep -qi "password"; then
    pass "Weak passwords rejected"
else
    warn "Weak password policy may not be enforced"
fi

# Test 12: Error Information Disclosure
echo ""
echo "Testing Error Information Disclosure..."
ERROR_RESPONSE=$(curl -s "$API_URL/api/v1/nonexistent/endpoint")

if echo "$ERROR_RESPONSE" | grep -q "Traceback"; then
    fail "Stack traces exposed in error responses"
else
    pass "Stack traces not exposed"
fi

# Test 13: SSRF Protection
echo ""
echo "Testing SSRF Protection..."
# This would require a document upload or URL fetch endpoint
warn "SSRF protection requires manual testing with document upload"

# Test 14: 2FA Endpoints
echo ""
echo "Testing 2FA Endpoints..."
TFA_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/api/v1/2fa/setup")

if [ "$TFA_RESPONSE" = "401" ]; then
    pass "2FA endpoints require authentication"
else
    fail "2FA endpoints accessible without authentication"
fi

# Test 15: Email Verification
echo ""
echo "Testing Email Verification..."
EMAIL_VERIFY_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API_URL/api/v1/email-verification/resend" \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com"}')

if [ "$EMAIL_VERIFY_RESPONSE" = "200" ] || [ "$EMAIL_VERIFY_RESPONSE" = "400" ]; then
    pass "Email verification endpoint accessible"
else
    warn "Email verification endpoint returned unexpected status: $EMAIL_VERIFY_RESPONSE"
fi

# Summary
echo ""
echo "=========================================="
echo "Security Validation Summary"
echo "=========================================="
echo -e "${GREEN}Passed: $PASSED${NC}"
echo -e "${RED}Failed: $FAILED${NC}"
echo -e "${YELLOW}Warnings: $WARNINGS${NC}"
echo ""

if [ $FAILED -gt 0 ]; then
    echo -e "${RED}Security validation FAILED. Please review failures above.${NC}"
    exit 1
elif [ $WARNINGS -gt 0 ]; then
    echo -e "${YELLOW}Security validation passed with warnings.${NC}"
    exit 0
else
    echo -e "${GREEN}All security checks passed!${NC}"
    exit 0
fi
