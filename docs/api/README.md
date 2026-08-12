# Neuravault API Documentation

This directory contains the auto-generated API documentation.

## Files

- `index.html` - Interactive API documentation (Redoc)
- `API.md` - Markdown version of the API documentation

## Viewing Documentation

### Local Development

Open `index.html` in your browser:

```bash
open docs/api/index.html
```

Or serve with a local server:

```bash
cd docs/api
python -m http.server 8080
# Visit http://localhost:8080
```

### Production

The API documentation is hosted at: `https://docs.neuravault.com/api`

## Regenerating Documentation

To regenerate the documentation after API changes:

```bash
./scripts/generate-api-docs.sh
```

This will:
1. Export the OpenAPI specification from the FastAPI app
2. Generate HTML documentation with Redoc
3. Generate Markdown documentation with Widdershins

## API Endpoints

The API is organized into the following sections:

- **Authentication** - User signup, login, 2FA, password reset
- **Vaults** - Create and manage knowledge vaults
- **Documents** - Upload and manage documents
- **Search** - Semantic search across documents
- **Chat** - RAG-powered chat interface
- **Graph** - Knowledge graph visualization
- **Tags** - Auto-tagging and manual tags
- **Collaboration** - Team features and sharing
- **Subscriptions** - Stripe payment integration

## Authentication

All API requests (except auth endpoints) require a JWT token in an HttpOnly cookie.

For API clients, you can also use Bearer token authentication:

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://api.neuravault.com/api/v1/vaults
```

## Rate Limits

Rate limits vary by plan:
- **Free**: 100 requests/minute
- **Pro**: 500 requests/minute
- **Team**: 2000 requests/minute

Rate limit headers are included in responses:
- `X-RateLimit-Limit` - Maximum requests allowed
- `X-RateLimit-Remaining` - Requests remaining
- `X-RateLimit-Reset` - Unix timestamp when limit resets

## Error Codes

All errors include a standardized error code:

```json
{
  "error_code": "ERR_AUTH_1001",
  "message": "Invalid credentials",
  "details": {}
}
```

See the full list of error codes in the API reference.

## Support

For API support, contact: api-support@neuravault.com
