#!/bin/bash
# Comprehensive security audit script
# Runs all security checks before deployment

set -e

echo "🔒 =================================="
echo "🔒 NEURAVAULT SECURITY AUDIT"
echo "🔒 =================================="
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ERRORS=0
WARNINGS=0

# Color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to run a check
run_check() {
    local check_name=$1
    local check_script=$2

    echo ""
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}Running: $check_name${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if bash "$check_script"; then
        echo -e "${GREEN}✅ $check_name PASSED${NC}"
        return 0
    else
        echo -e "${RED}❌ $check_name FAILED${NC}"
        ERRORS=$((ERRORS + 1))
        return 1
    fi
}

# 1. Environment validation
run_check "Environment Validation" "$SCRIPT_DIR/validate-environment.sh" || true

# 2. Flower security check
run_check "Flower Security Check" "$SCRIPT_DIR/validate-flower-security.sh" || true

# 3. Check for exposed secrets in code
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Checking for exposed secrets in code${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Check if .env is committed
if git ls-files --error-unmatch .env 2>/dev/null; then
    echo -e "${RED}❌ ERROR: .env file is committed to git${NC}"
    echo "Remove it with: git rm --cached .env"
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✅ .env file is not committed${NC}"
fi

# Check for hardcoded secrets
echo "Scanning for hardcoded secrets..."
SECRET_PATTERNS=(
    "password\s*=\s*['\"][^'\"]{8,}"
    "api[_-]?key\s*=\s*['\"][^'\"]{20,}"
    "secret\s*=\s*['\"][^'\"]{20,}"
    "token\s*=\s*['\"][^'\"]{20,}"
)

for pattern in "${SECRET_PATTERNS[@]}"; do
    if grep -r -E -i "$pattern" neuravault/backend/app/ --exclude-dir=__pycache__ 2>/dev/null | grep -v ".pyc" | grep -v "example"; then
        echo -e "${YELLOW}⚠️  WARNING: Potential hardcoded secret found${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
done

echo -e "${GREEN}✅ Secret scanning complete${NC}"

# 4. Check Docker security
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Checking Docker configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Check if running as root in containers
if grep -q "USER root" neuravault/backend/Dockerfile 2>/dev/null; then
    echo -e "${YELLOW}⚠️  WARNING: Container may be running as root${NC}"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "${GREEN}✅ Container user configuration OK${NC}"
fi

# 5. Check Python dependencies for vulnerabilities
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Checking Python dependencies${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

if command -v pip-audit &> /dev/null; then
    echo "Running pip-audit..."
    if pip-audit -r neuravault/backend/requirements.txt 2>/dev/null; then
        echo -e "${GREEN}✅ No known vulnerabilities found${NC}"
    else
        echo -e "${YELLOW}⚠️  WARNING: Vulnerabilities found in dependencies${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
else
    echo -e "${YELLOW}⚠️  pip-audit not installed, skipping dependency check${NC}"
    echo "Install with: pip install pip-audit"
    WARNINGS=$((WARNINGS + 1))
fi

# 6. Check for debug mode
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Checking debug configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

if [ "$DEBUG" = "true" ] && [ "$ENVIRONMENT" = "production" ]; then
    echo -e "${RED}❌ ERROR: DEBUG=true in production${NC}"
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✅ Debug configuration OK${NC}"
fi

# 7. Check HTTPS enforcement
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Checking HTTPS configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

if [ "$ENVIRONMENT" = "production" ]; then
    if [[ "$ALLOWED_ORIGINS" =~ http:// ]] && [[ ! "$ALLOWED_ORIGINS" =~ localhost ]]; then
        echo -e "${RED}❌ ERROR: HTTP origins in production CORS${NC}"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "${GREEN}✅ HTTPS enforcement OK${NC}"
    fi
else
    echo -e "${GREEN}✅ Non-production environment${NC}"
fi

# Final summary
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}SECURITY AUDIT SUMMARY${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "Errors:   ${RED}$ERRORS${NC}"
echo -e "Warnings: ${YELLOW}$WARNINGS${NC}"
echo ""

if [ $ERRORS -gt 0 ]; then
    echo -e "${RED}❌ SECURITY AUDIT FAILED${NC}"
    echo ""
    echo "Critical security issues found. Fix all errors before deployment."
    exit 1
fi

if [ $WARNINGS -gt 0 ]; then
    echo -e "${YELLOW}⚠️  SECURITY AUDIT PASSED WITH WARNINGS${NC}"
    echo ""
    echo "Review warnings above. Consider fixing before production deployment."
    exit 0
fi

echo -e "${GREEN}✅ SECURITY AUDIT PASSED${NC}"
echo ""
echo "All security checks passed. System is ready for deployment."
