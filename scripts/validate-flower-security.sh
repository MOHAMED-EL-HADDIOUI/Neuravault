#!/bin/bash
# Validate Flower is not exposed in production
# This script ensures Celery Flower monitoring UI is NEVER running in production

set -e

echo "🔒 Validating Flower Security..."

# Check environment
ENVIRONMENT=${ENVIRONMENT:-development}

if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "prod" ] || [ "$ENVIRONMENT" = "live" ]; then
    echo "Environment: $ENVIRONMENT (PRODUCTION)"

    # Check if Flower container is running
    if docker ps --format '{{.Names}}' | grep -q "celery-flower"; then
        echo "❌ CRITICAL SECURITY ERROR: Flower is running in production!"
        echo ""
        echo "Flower exposes sensitive task data including:"
        echo "  - Task arguments (may contain passwords, API keys)"
        echo "  - Task results (may contain PII)"
        echo "  - Worker configuration"
        echo "  - Redis connection details"
        echo ""
        echo "Flower must NEVER run in production environments."
        echo "It should only be used in development with the 'dev' profile."
        echo ""
        echo "To fix: Stop Flower immediately with:"
        echo "  docker stop neuravault-celery-flower"
        echo "  docker rm neuravault-celery-flower"
        exit 1
    fi

    echo "✅ Flower security check passed - not running in production"
else
    echo "Environment: $ENVIRONMENT (NON-PRODUCTION)"
    echo "✅ Flower security check passed - development environment"
fi

echo ""
echo "🔒 Flower security validation complete"
