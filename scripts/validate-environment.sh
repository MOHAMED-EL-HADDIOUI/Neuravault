#!/bin/bash
# Validate environment variables for security
# Ensures all required secrets are set and meet security requirements

set -e

echo "🔒 Validating Environment Security..."

ERRORS=0
WARNINGS=0

# Color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ ERROR: .env file not found${NC}"
    echo "Copy .env.example to .env and configure it"
    exit 1
fi

# Load .env file
export $(grep -v '^#' .env | xargs)

echo ""
echo "Checking required environment variables..."

# Function to check if variable is set and not a placeholder
check_required() {
    local var_name=$1
    local var_value="${!var_name}"
    local min_length=${2:-1}

    if [ -z "$var_value" ]; then
        echo -e "${RED}❌ ERROR: $var_name is not set${NC}"
        ERRORS=$((ERRORS + 1))
        return 1
    fi

    # Check for placeholder values
    if [[ "$var_value" =~ ^(CHANGE_ME|your_|example|test|password|secret|admin).*$ ]]; then
        echo -e "${RED}❌ ERROR: $var_name contains placeholder value: $var_value${NC}"
        ERRORS=$((ERRORS + 1))
        return 1
    fi

    # Check minimum length
    if [ ${#var_value} -lt $min_length ]; then
        echo -e "${RED}❌ ERROR: $var_name is too short (${#var_value} chars, minimum $min_length)${NC}"
        ERRORS=$((ERRORS + 1))
        return 1
    fi

    echo -e "${GREEN}✅ $var_name is set (${#var_value} characters)${NC}"
    return 0
}

# Function to check password strength
check_password_strength() {
    local var_name=$1
    local var_value="${!var_name}"

    if [ -z "$var_value" ]; then
        return 1
    fi

    # Check for common weak passwords
    local weak_passwords=("password" "password123" "admin" "admin123" "12345678" "qwerty")
    for weak in "${weak_passwords[@]}"; do
        if [ "$var_value" = "$weak" ]; then
            echo -e "${RED}❌ ERROR: $var_name is a common weak password${NC}"
            ERRORS=$((ERRORS + 1))
            return 1
        fi
    done

    return 0
}

echo ""
echo "=== Critical Security Variables ==="

# Check JWT_SECRET
check_required "JWT_SECRET" 32
check_password_strength "JWT_SECRET"

# Check database password
check_required "POSTGRES_PASSWORD" 16
check_password_strength "POSTGRES_PASSWORD"

# Check Redis password
check_required "REDIS_PASSWORD" 16
check_password_strength "REDIS_PASSWORD"

# Check MinIO credentials
check_required "MINIO_ROOT_USER" 8
check_required "MINIO_ROOT_PASSWORD" 16
check_password_strength "MINIO_ROOT_PASSWORD"

# Check Flower password
check_required "FLOWER_PASSWORD" 16
check_password_strength "FLOWER_PASSWORD"

# Check API keys
check_required "GOOGLE_API_KEY" 20

echo ""
echo "=== Environment Configuration ==="

# Check ENVIRONMENT setting
if [ -z "$ENVIRONMENT" ]; then
    echo -e "${YELLOW}⚠️  WARNING: ENVIRONMENT not set, defaulting to 'development'${NC}"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "${GREEN}✅ ENVIRONMENT: $ENVIRONMENT${NC}"
fi

# Check DEBUG setting in production
if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "prod" ]; then
    if [ "$DEBUG" = "true" ] || [ "$DEBUG" = "True" ]; then
        echo -e "${RED}❌ ERROR: DEBUG=true in production environment${NC}"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "${GREEN}✅ DEBUG is disabled in production${NC}"
    fi
fi

# Check CORS origins in production
if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "prod" ]; then
    if [[ "$ALLOWED_ORIGINS" =~ localhost ]]; then
        echo -e "${YELLOW}⚠️  WARNING: ALLOWED_ORIGINS contains 'localhost' in production${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

echo ""
echo "=== Summary ==="
echo -e "Errors: ${RED}$ERRORS${NC}"
echo -e "Warnings: ${YELLOW}$WARNINGS${NC}"

if [ $ERRORS -gt 0 ]; then
    echo ""
    echo -e "${RED}❌ Environment validation FAILED${NC}"
    echo "Fix the errors above before deploying"
    exit 1
fi

if [ $WARNINGS -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}⚠️  Environment validation passed with warnings${NC}"
    echo "Review the warnings above"
fi

echo ""
echo -e "${GREEN}✅ Environment validation PASSED${NC}"
