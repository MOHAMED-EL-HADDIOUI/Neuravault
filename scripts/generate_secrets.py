#!/usr/bin/env python3
"""
Generate secure secrets for Neuravault configuration.

This script generates cryptographically secure random strings
for use in environment variables.

Usage:
    python generate_secrets.py
"""

import secrets
import string
import sys


def generate_jwt_secret(length: int = 64) -> str:
    """Generate a secure JWT secret using URL-safe base64 encoding."""
    return secrets.token_urlsafe(length)


def generate_password(length: int = 32, special_chars: bool = False) -> str:
    """
    Generate a secure password.

    Args:
        length: Length of the password
        special_chars: Include special characters (may need URL encoding)
    """
    if special_chars:
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    else:
        # No special chars to avoid URL encoding issues
        alphabet = string.ascii_letters + string.digits

    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_csrf_token() -> str:
    """Generate a CSRF token."""
    return secrets.token_urlsafe(32)


def main():
    print("=" * 70)
    print("NEURAVAULT SECURE SECRET GENERATOR")
    print("=" * 70)
    print()
    print("⚠️  IMPORTANT: Keep these secrets secure!")
    print("   - Never commit them to version control")
    print("   - Store them in .env file (gitignored)")
    print("   - Rotate them every 90 days in production")
    print()
    print("=" * 70)
    print()

    # Generate JWT secret
    jwt_secret = generate_jwt_secret(64)
    print("🔐 JWT_SECRET (copy this to your .env file):")
    print(f"   {jwt_secret}")
    print()

    # Generate database password
    db_password = generate_password(32, special_chars=False)
    print("🔐 Database Password (no special chars for easy URL encoding):")
    print(f"   {db_password}")
    print()
    print(f"   DATABASE_URL=postgresql://neuravault:{db_password}@localhost:5432/neuravault")
    print()

    # Generate CSRF token (example)
    csrf_token = generate_csrf_token()
    print("🔐 Example CSRF Token (generated automatically by the app):")
    print(f"   {csrf_token}")
    print()

    print("=" * 70)
    print()
    print("✅ Secrets generated successfully!")
    print()
    print("Next steps:")
    print("1. Copy the JWT_SECRET to your .env file")
    print("2. Copy the DATABASE_URL to your .env file")
    print("3. Update your database with the new password")
    print("4. Restart your application")
    print()
    print("For production deployment:")
    print("- Set ENVIRONMENT=production")
    print("- Set DEBUG=false")
    print("- Generate new secrets (don't reuse development secrets)")
    print("- Use a secrets manager (AWS Secrets Manager, Azure Key Vault, etc.)")
    print()


if __name__ == "__main__":
    main()
