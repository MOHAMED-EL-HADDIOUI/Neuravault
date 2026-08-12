#!/bin/bash
# PostgreSQL Password Validation Script
# This script runs at container startup to enforce strong password requirements

set -e

echo "=== PostgreSQL Password Security Validation ==="

# Check if password is set
if [ -z "$POSTGRES_PASSWORD" ]; then
    echo "❌ ERROR: POSTGRES_PASSWORD is not set"
    exit 1
fi

# Check minimum length (16 characters)
if [ ${#POSTGRES_PASSWORD} -lt 16 ]; then
    echo "❌ ERROR: POSTGRES_PASSWORD must be at least 16 characters long"
    echo "   Current length: ${#POSTGRES_PASSWORD}"
    echo "   Generate a strong password with: openssl rand -base64 24"
    exit 1
fi

# Check for special characters
if [[ ! "$POSTGRES_PASSWORD" =~ [^a-zA-Z0-9] ]]; then
    echo "❌ ERROR: POSTGRES_PASSWORD must contain special characters"
    echo "   Password should include symbols like: !@#$%^&*()_+-="
    exit 1
fi

# Check for numbers
if [[ ! "$POSTGRES_PASSWORD" =~ [0-9] ]]; then
    echo "❌ ERROR: POSTGRES_PASSWORD must contain at least one number"
    exit 1
fi

# Check for uppercase letters
if [[ ! "$POSTGRES_PASSWORD" =~ [A-Z] ]]; then
    echo "❌ ERROR: POSTGRES_PASSWORD must contain at least one uppercase letter"
    exit 1
fi

# Check for lowercase letters
if [[ ! "$POSTGRES_PASSWORD" =~ [a-z] ]]; then
    echo "❌ ERROR: POSTGRES_PASSWORD must contain at least one lowercase letter"
    exit 1
fi

# Check for common weak passwords
WEAK_PASSWORDS=(
    "password"
    "Password123!"
    "Admin123!"
    "postgres"
    "Postgres123!"
    "neuravault"
    "Neuravault123!"
)

for weak_pwd in "${WEAK_PASSWORDS[@]}"; do
    if [ "$POSTGRES_PASSWORD" = "$weak_pwd" ]; then
        echo "❌ ERROR: Password is too common and easily guessable"
        echo "   Generate a strong random password with: openssl rand -base64 24"
        exit 1
    fi
done

echo "✅ Password validation passed"
echo "   Length: ${#POSTGRES_PASSWORD} characters"
echo "   Contains: uppercase, lowercase, numbers, and special characters"
exit 0
