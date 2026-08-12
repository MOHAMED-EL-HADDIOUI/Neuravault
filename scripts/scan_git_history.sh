#!/bin/bash
#
# Git History Secret Scanner
# Scans git history for potentially committed secrets
#

echo "=================================================="
echo "GIT HISTORY SECRET SCANNER"
echo "=================================================="
echo ""
echo "Scanning git history for exposed secrets..."
echo ""

# Colors
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

FOUND_SECRETS=0

# Check for .env files in history
echo "Checking for .env files in git history..."
ENV_IN_HISTORY=$(git log --all --full-history --oneline -- "*.env" "**/.env" | grep -v ".env.example")

if [ -n "$ENV_IN_HISTORY" ]; then
    echo -e "${RED}⚠️  CRITICAL: .env files found in git history!${NC}"
    echo "$ENV_IN_HISTORY"
    echo ""
    FOUND_SECRETS=1
fi

# Check for API keys
echo "Checking for API keys..."
API_KEYS=$(git log --all --full-history -p | grep -E "GOOGLE_API_KEY|OPENAI_API_KEY|STRIPE_SECRET_KEY" | grep -v "your_.*_key" | grep -v "CHANGE_THIS" | head -10)

if [ -n "$API_KEYS" ]; then
    echo -e "${RED}⚠️  WARNING: Potential API keys found in history!${NC}"
    echo "$API_KEYS" | head -5
    echo ""
    FOUND_SECRETS=1
fi

# Check for AWS keys
echo "Checking for AWS keys..."
AWS_KEYS=$(git log --all --full-history -p | grep -E "AKIA[0-9A-Z]{16}")

if [ -n "$AWS_KEYS" ]; then
    echo -e "${RED}⚠️  CRITICAL: AWS Access Keys found in history!${NC}"
    echo "$AWS_KEYS"
    echo ""
    FOUND_SECRETS=1
fi

# Check for private keys
echo "Checking for private keys..."
PRIVATE_KEYS=$(git log --all --full-history -p | grep -E "BEGIN.*PRIVATE[[:space:]]KEY")

if [ -n "$PRIVATE_KEYS" ]; then
    echo -e "${RED}⚠️  CRITICAL: Private keys found in history!${NC}"
    echo "$PRIVATE_KEYS"
    echo ""
    FOUND_SECRETS=1
fi

# Check for JWT secrets
echo "Checking for JWT secrets..."
JWT_SECRETS=$(git log --all --full-history -p | grep "JWT_SECRET" | grep -v "your_super_secret" | grep -v "GENERATE" | grep -v "CHANGE_THIS" | head -10)

if [ -n "$JWT_SECRETS" ]; then
    echo -e "${YELLOW}⚠️  WARNING: JWT secrets found in history!${NC}"
    echo "$JWT_SECRETS" | head -5
    echo ""
    FOUND_SECRETS=1
fi

echo "=================================================="
echo ""

if [ $FOUND_SECRETS -eq 1 ]; then
    echo -e "${RED}❌ SECRETS FOUND IN GIT HISTORY!${NC}"
    echo ""
    echo "IMMEDIATE ACTIONS REQUIRED:"
    echo "1. Rotate ALL exposed secrets immediately"
    echo "2. Clean git history using BFG Repo-Cleaner or git filter-repo"
    echo "3. Force push to remote (coordinate with team first)"
    echo ""
    echo "To clean git history:"
    echo "  # Install BFG Repo-Cleaner"
    echo "  # https://rtyley.github.io/bfg-repo-cleaner/"
    echo ""
    echo "  # Remove .env files from history"
    echo "  bfg --delete-files .env"
    echo ""
    echo "  # Clean up"
    echo "  git reflog expire --expire=now --all"
    echo "  git gc --prune=now --aggressive"
    echo ""
    echo "  # Force push (DANGEROUS - coordinate with team)"
    echo "  git push origin --force --all"
    echo ""
    exit 1
else
    echo -e "${GREEN}✅ No obvious secrets found in git history${NC}"
    echo ""
    echo "Note: This is a basic scan. For comprehensive scanning, use:"
    echo "  - TruffleHog: https://github.com/trufflesecurity/trufflehog"
    echo "  - GitLeaks: https://github.com/gitleaks/gitleaks"
    echo ""
    exit 0
fi
