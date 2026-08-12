#!/bin/bash
# 🧹 Git History Cleanup Script
# Removes all .env files from git history to eliminate exposed secrets

set -e

echo "🧹 Git History Cleanup - Remove Exposed Secrets"
echo "================================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${RED}⚠️  WARNING: This script will rewrite git history!${NC}"
echo ""
echo "This will:"
echo "  1. Remove all .env files from git history"
echo "  2. Rewrite all commits"
echo "  3. Require force push to remote"
echo ""
echo -e "${YELLOW}Before proceeding:${NC}"
echo "  - Ensure all team members have committed their work"
echo "  - Notify team that history will be rewritten"
echo "  - Have everyone re-clone after force push"
echo ""

read -p "Do you want to continue? (yes/no): " -r
echo
if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    echo "Aborted."
    exit 1
fi

echo ""
echo "📋 Step 1: Creating Backup"
echo "=========================="

# Create backup branch
BACKUP_BRANCH="backup-before-cleanup-$(date +%Y%m%d_%H%M%S)"
git branch "$BACKUP_BRANCH"
echo -e "${GREEN}✅ Created backup branch: $BACKUP_BRANCH${NC}"

echo ""
echo "📋 Step 2: Removing .env Files from History"
echo "============================================"

# Remove .env files from all commits
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch \
    .env \
    neuravault/backend/.env \
    neuravault/frontend/.env \
    **/.env' \
  --prune-empty --tag-name-filter cat -- --all

echo -e "${GREEN}✅ Removed .env files from git history${NC}"

echo ""
echo "📋 Step 3: Cleaning Up"
echo "======================"

# Remove backup refs
rm -rf .git/refs/original/
git reflog expire --expire=now --all
git gc --prune=now --aggressive

echo -e "${GREEN}✅ Cleaned up git repository${NC}"

echo ""
echo "📋 Step 4: Verifying Cleanup"
echo "============================="

# Check if .env files still exist in history
if git log --all --full-history --source --name-only -- '*.env' | grep -q '.env'; then
    echo -e "${RED}❌ Warning: Some .env files may still exist in history${NC}"
else
    echo -e "${GREEN}✅ No .env files found in git history${NC}"
fi

echo ""
echo "🎉 Git History Cleanup Complete!"
echo "================================="
echo ""
echo -e "${YELLOW}⚠️  CRITICAL NEXT STEPS:${NC}"
echo ""
echo "1. Force push to remote (THIS WILL REWRITE REMOTE HISTORY):"
echo "   git push origin --force --all"
echo "   git push origin --force --tags"
echo ""
echo "2. Notify all team members to:"
echo "   - Commit and push any pending work BEFORE you force push"
echo "   - Delete their local repository after you force push"
echo "   - Re-clone the repository"
echo "   - Run: ./setup-security.sh to generate new .env files"
echo ""
echo "3. Rotate ALL exposed secrets:"
echo "   - Google API keys"
echo "   - Database passwords"
echo "   - JWT secrets"
echo "   - All other API keys"
echo ""
echo -e "${GREEN}✅ Backup branch created: $BACKUP_BRANCH${NC}"
echo "   (You can restore from this if needed)"
echo ""
