# Security Validation Scripts

This directory contains automated security validation tools for Neuravault.

## Available Scripts

### 1. `test_security_validation.py`
**Location**: `neuravault/backend/tests/test_security_validation.py`

Comprehensive pytest test suite covering:
- Security headers (X-Frame-Options, CSP, HSTS, etc.)
- Authentication and authorization (JWT, CSRF)
- Input validation (SQL injection, XSS, SSRF)
- Rate limiting
- CORS configuration
- File upload validation
- Two-factor authentication (2FA)
- Email verification
- Password policies
- Error handling
- Request validation

**Usage**:
```bash
cd neuravault/backend
pytest tests/test_security_validation.py -v
```

**Run specific test classes**:
```bash
pytest tests/test_security_validation.py::TestSecurityHeaders -v
pytest tests/test_security_validation.py::TestAuthentication -v
pytest tests/test_security_validation.py::TestInputValidation -v
```

### 2. `security_check.sh`
**Location**: `neuravault/scripts/security_check.sh`

Shell script for manual security testing against a running instance.

**Tests**:
- Security headers presence
- HTTPS/HSTS configuration
- Authentication requirements
- Rate limiting
- CORS configuration
- SQL injection protection
- XSS protection
- File upload limits
- API documentation exposure
- security.txt file
- Password policies
- Error information disclosure
- 2FA endpoints
- Email verification

**Usage**:
```bash
# Test local development instance
./neuravault/scripts/security_check.sh

# Test custom URLs
API_URL=https://api.example.com FRONTEND_URL=https://example.com ./neuravault/scripts/security_check.sh
```

**Exit codes**:
- `0`: All checks passed (or passed with warnings)
- `1`: One or more checks failed

### 3. `check_security_config.py`
**Location**: `neuravault/scripts/check_security_config.py`

Python script to validate security configuration files and environment variables.

**Checks**:
- Environment variables (.env file)
- JWT secret strength
- SMTP configuration
- Security headers configuration
- CORS settings
- Rate limiting setup
- Input validation functions
- Authentication implementation
- Password reset security
- security.txt file
- Dependencies

**Usage**:
```bash
# Run from project root
python neuravault/scripts/check_security_config.py

# Or make it executable and run directly
./neuravault/scripts/check_security_config.py
```

**Exit codes**:
- `0`: All checks passed (or passed with warnings)
- `1`: One or more checks failed

## Integration with CI/CD

### GitHub Actions

Add to `.github/workflows/security.yml`:

```yaml
name: Security Checks

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]
  schedule:
    - cron: '0 0 * * 0'  # Weekly on Sunday

jobs:
  security-tests:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      
      - name: Install dependencies
        run: |
          cd neuravault/backend
          pip install -r requirements.txt
          pip install pytest pytest-cov
      
      - name: Run security validation tests
        run: |
          cd neuravault/backend
          pytest tests/test_security_validation.py -v
      
      - name: Check security configuration
        run: |
          python neuravault/scripts/check_security_config.py
  
  security-scan:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'
      
      - name: Upload Trivy results to GitHub Security
        uses: github/codeql-action/upload-sarif@v2
        with:
          sarif_file: 'trivy-results.sarif'
```

## Pre-commit Hook

Add to `.git/hooks/pre-commit`:

```bash
#!/bin/bash

echo "Running security configuration checks..."
python neuravault/scripts/check_security_config.py

if [ $? -ne 0 ]; then
    echo "Security configuration checks failed. Commit aborted."
    exit 1
fi

echo "Security checks passed."
exit 0
```

Make it executable:
```bash
chmod +x .git/hooks/pre-commit
```

## Manual Security Testing Checklist

Before deploying to production, run all security scripts:

```bash
# 1. Check configuration
python neuravault/scripts/check_security_config.py

# 2. Run automated tests
cd neuravault/backend
pytest tests/test_security_validation.py -v

# 3. Start services
docker-compose up -d

# 4. Run live security checks
./neuravault/scripts/security_check.sh

# 5. Check for vulnerable dependencies
pip-audit
npm audit
```

## Security Testing Best Practices

### 1. Test in Staging First
Always run security tests in a staging environment before production.

### 2. Regular Scans
- Run security tests on every commit (CI/CD)
- Schedule weekly dependency scans
- Perform quarterly penetration testing

### 3. Monitor Results
- Track security test results over time
- Set up alerts for new vulnerabilities
- Review failed checks immediately

### 4. Update Tests
- Add new tests when implementing security features
- Update tests when vulnerabilities are discovered
- Review and update tests quarterly

### 5. Document Exceptions
If a security check fails but is acceptable:
- Document why it's acceptable
- Add a comment in the code
- Consider adding a warning instead of failure

## Common Issues

### "Rate limiting not triggered"
- May need more requests or different endpoint
- Check Redis is running
- Verify rate limit middleware is active

### "SMTP not configured"
- Password reset and email verification won't work
- Add SMTP settings to .env file
- See backend/.env.example for required variables

### "JWT_SECRET too short"
- Generate a strong secret: `openssl rand -base64 32`
- Update .env file
- Restart backend service

### "HSTS header missing"
- Only required in production with HTTPS
- Check ENVIRONMENT=production in .env
- Verify Caddy/nginx is configured for HTTPS

## Additional Security Tools

### Recommended Tools
- **OWASP ZAP**: Web application security scanner
- **Bandit**: Python security linter
- **Safety**: Python dependency vulnerability scanner
- **npm audit**: Node.js dependency scanner
- **Trivy**: Container vulnerability scanner
- **SonarQube**: Code quality and security analysis

### Running Additional Scans

```bash
# Python security linting
bandit -r neuravault/backend/app/

# Python dependency scanning
safety check -r neuravault/backend/requirements.txt

# Node.js dependency scanning
cd neuravault/frontend && npm audit

# Container scanning
trivy image neuravault-backend:latest
```

## Reporting Security Issues

If you discover a security vulnerability:

1. **DO NOT** open a public GitHub issue
2. Review `frontend/public/.well-known/security.txt`
3. Contact the security team via the provided email
4. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if available)

## References

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [CWE Top 25](https://cwe.mitre.org/top25/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [RFC 9116 - security.txt](https://www.rfc-editor.org/rfc/rfc9116.html)

## License

These security scripts are part of the Neuravault project and follow the same license.
