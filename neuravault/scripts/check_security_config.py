#!/usr/bin/env python3
"""
Security configuration checker for Neuravault.

Validates environment variables, configuration files, and security settings.
"""

import os
import sys
import re
from pathlib import Path
from typing import List, Tuple


class SecurityConfigChecker:
    """Check security configuration."""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.project_root = Path(__file__).parent.parent

    def pass_check(self, message: str):
        """Mark check as passed."""
        print(f"✓ PASS: {message}")
        self.passed += 1

    def fail_check(self, message: str):
        """Mark check as failed."""
        print(f"✗ FAIL: {message}")
        self.failed += 1

    def warn_check(self, message: str):
        """Mark check as warning."""
        print(f"⚠ WARN: {message}")
        self.warnings += 1

    def check_env_file(self):
        """Check .env file for security issues."""
        print("\n=== Checking Environment Configuration ===")

        env_file = self.project_root / "neuravault" / "backend" / ".env"
        if not env_file.exists():
            self.warn_check(".env file not found (using .env.example?)")
            return

        with open(env_file) as f:
            env_content = f.read()

        # Check for required security variables
        required_vars = [
            "JWT_SECRET",
            "DATABASE_URL",
            "GOOGLE_API_KEY",
        ]

        for var in required_vars:
            if var in env_content:
                self.pass_check(f"{var} is set")
            else:
                self.fail_check(f"{var} is missing")

        # Check JWT_SECRET strength
        jwt_match = re.search(r'JWT_SECRET=([^\n]+)', env_content)
        if jwt_match:
            jwt_secret = jwt_match.group(1).strip('"\'')
            if len(jwt_secret) < 32:
                self.fail_check("JWT_SECRET is too short (minimum 32 characters)")
            elif jwt_secret in ["your-secret-key-here", "changeme", "secret"]:
                self.fail_check("JWT_SECRET is using default/weak value")
            else:
                self.pass_check("JWT_SECRET appears strong")

        # Check for SMTP configuration
        smtp_vars = ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASS"]
        smtp_configured = all(var in env_content for var in smtp_vars)
        if smtp_configured:
            self.pass_check("SMTP configuration present")
        else:
            self.warn_check("SMTP not configured (password reset/email verification won't work)")

        # Check for dangerous settings
        if "DEBUG=true" in env_content.lower():
            self.warn_check("DEBUG mode is enabled (should be false in production)")

        if "ENVIRONMENT=production" in env_content:
            self.pass_check("Environment set to production")
        else:
            self.warn_check("Environment not set to production")

    def check_security_headers(self):
        """Check security headers configuration."""
        print("\n=== Checking Security Headers ===")

        security_headers_file = self.project_root / "neuravault" / "backend" / "app" / "core" / "security_headers.py"

        if not security_headers_file.exists():
            self.fail_check("security_headers.py not found")
            return

        with open(security_headers_file) as f:
            content = f.read()

        required_headers = [
            "X-Frame-Options",
            "X-Content-Type-Options",
            "Content-Security-Policy",
            "Referrer-Policy",
            "Permissions-Policy",
        ]

        for header in required_headers:
            if header in content:
                self.pass_check(f"{header} configured")
            else:
                self.fail_check(f"{header} not configured")

        # Check for HSTS in production
        if "Strict-Transport-Security" in content:
            self.pass_check("HSTS configured")
        else:
            self.warn_check("HSTS not found (should be enabled in production)")

    def check_cors_config(self):
        """Check CORS configuration."""
        print("\n=== Checking CORS Configuration ===")

        main_file = self.project_root / "neuravault" / "backend" / "app" / "main.py"

        if not main_file.exists():
            self.fail_check("main.py not found")
            return

        with open(main_file) as f:
            content = f.read()

        if "CORSMiddleware" in content:
            self.pass_check("CORS middleware configured")
        else:
            self.fail_check("CORS middleware not found")

        # Check for wildcard origins
        if 'allow_origins=["*"]' in content:
            self.fail_check("CORS allows all origins (security risk)")
        else:
            self.pass_check("CORS origins restricted")

        if "allow_credentials=True" in content:
            self.pass_check("CORS credentials enabled")
        else:
            self.warn_check("CORS credentials not enabled")

    def check_rate_limiting(self):
        """Check rate limiting configuration."""
        print("\n=== Checking Rate Limiting ===")

        rate_limit_file = self.project_root / "neuravault" / "backend" / "app" / "core" / "rate_limit.py"

        if not rate_limit_file.exists():
            self.fail_check("rate_limit.py not found")
            return

        with open(rate_limit_file) as f:
            content = f.read()

        if "RateLimitMiddleware" in content:
            self.pass_check("Rate limiting middleware exists")
        else:
            self.fail_check("Rate limiting middleware not found")

        # Check for rate limit configuration
        if "max_requests" in content or "window" in content:
            self.pass_check("Rate limit configuration found")
        else:
            self.warn_check("Rate limit configuration may be missing")

    def check_input_validation(self):
        """Check input validation."""
        print("\n=== Checking Input Validation ===")

        security_file = self.project_root / "neuravault" / "backend" / "app" / "core" / "security.py"

        if not security_file.exists():
            self.fail_check("security.py not found")
            return

        with open(security_file) as f:
            content = f.read()

        validation_functions = [
            "validate_url",
            "sanitize_user_input",
            "validate_file_extension",
        ]

        for func in validation_functions:
            if func in content:
                self.pass_check(f"{func} function exists")
            else:
                self.fail_check(f"{func} function not found")

        # Check for SSRF protection
        if "private" in content.lower() and "ip" in content.lower():
            self.pass_check("SSRF protection appears implemented")
        else:
            self.warn_check("SSRF protection may be missing")

    def check_authentication(self):
        """Check authentication configuration."""
        print("\n=== Checking Authentication ===")

        auth_file = self.project_root / "neuravault" / "backend" / "app" / "services" / "auth.py"

        if not auth_file.exists():
            self.fail_check("auth.py not found")
            return

        with open(auth_file) as f:
            content = f.read()

        # Check for password hashing
        if "bcrypt" in content.lower() or "hash" in content.lower():
            self.pass_check("Password hashing implemented")
        else:
            self.fail_check("Password hashing not found")

        # Check for JWT
        if "jwt" in content.lower():
            self.pass_check("JWT authentication implemented")
        else:
            self.fail_check("JWT authentication not found")

        # Check for 2FA
        tfa_file = self.project_root / "neuravault" / "backend" / "app" / "services" / "two_factor.py"
        if tfa_file.exists():
            self.pass_check("2FA service exists")
        else:
            self.warn_check("2FA service not found")

    def check_password_reset(self):
        """Check password reset security."""
        print("\n=== Checking Password Reset ===")

        password_reset_file = self.project_root / "neuravault" / "backend" / "app" / "services" / "password_reset.py"

        if not password_reset_file.exists():
            self.warn_check("password_reset.py not found")
            return

        with open(password_reset_file) as f:
            content = f.read()

        # Check for token hashing
        if "hashlib" in content or "sha256" in content:
            self.pass_check("Password reset tokens are hashed")
        else:
            self.fail_check("Password reset tokens may not be hashed")

        # Check for token expiry
        if "expires" in content.lower():
            self.pass_check("Password reset token expiry implemented")
        else:
            self.fail_check("Password reset token expiry not found")

        # Check for email enumeration prevention
        if "enumeration" in content.lower() or "always return success" in content.lower():
            self.pass_check("Email enumeration prevention implemented")
        else:
            self.warn_check("Email enumeration prevention may be missing")

    def check_security_txt(self):
        """Check security.txt file."""
        print("\n=== Checking security.txt ===")

        security_txt = self.project_root / "neuravault" / "frontend" / "public" / ".well-known" / "security.txt"

        if not security_txt.exists():
            self.fail_check("security.txt not found")
            return

        with open(security_txt) as f:
            content = f.read()

        required_fields = ["Contact:", "Expires:", "Preferred-Languages:"]

        for field in required_fields:
            if field in content:
                self.pass_check(f"security.txt has {field}")
            else:
                self.warn_check(f"security.txt missing {field}")

    def check_dependencies(self):
        """Check for known vulnerable dependencies."""
        print("\n=== Checking Dependencies ===")

        requirements_file = self.project_root / "neuravault" / "backend" / "requirements.txt"

        if not requirements_file.exists():
            self.warn_check("requirements.txt not found")
            return

        with open(requirements_file) as f:
            content = f.read()

        # Check for security-related packages
        security_packages = [
            "python-magic",
            "bcrypt",
            "pyjwt",
            "pyotp",
        ]

        for package in security_packages:
            if package in content.lower():
                self.pass_check(f"{package} dependency present")
            else:
                self.warn_check(f"{package} dependency not found")

        self.warn_check("Run 'pip-audit' or 'safety check' to scan for vulnerable dependencies")

    def run_all_checks(self):
        """Run all security checks."""
        print("=" * 50)
        print("Neuravault Security Configuration Checker")
        print("=" * 50)

        self.check_env_file()
        self.check_security_headers()
        self.check_cors_config()
        self.check_rate_limiting()
        self.check_input_validation()
        self.check_authentication()
        self.check_password_reset()
        self.check_security_txt()
        self.check_dependencies()

        # Summary
        print("\n" + "=" * 50)
        print("Security Configuration Summary")
        print("=" * 50)
        print(f"✓ Passed: {self.passed}")
        print(f"✗ Failed: {self.failed}")
        print(f"⚠ Warnings: {self.warnings}")
        print()

        if self.failed > 0:
            print("❌ Security configuration has FAILURES. Please review above.")
            return 1
        elif self.warnings > 0:
            print("⚠️  Security configuration passed with warnings.")
            return 0
        else:
            print("✅ All security configuration checks passed!")
            return 0


if __name__ == "__main__":
    checker = SecurityConfigChecker()
    sys.exit(checker.run_all_checks())
