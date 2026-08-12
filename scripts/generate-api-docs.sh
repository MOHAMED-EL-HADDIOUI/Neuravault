#!/bin/bash

# API Documentation Generator
# Generates static API documentation from OpenAPI spec

set -e

echo "Generating API documentation..."

# Start backend to generate OpenAPI spec
cd neuravault/backend

# Export OpenAPI spec
echo "Exporting OpenAPI specification..."
python -c "
from app.main import app
import json

openapi_schema = app.openapi()
with open('openapi.json', 'w') as f:
    json.dump(openapi_schema, f, indent=2)

print('OpenAPI spec exported to openapi.json')
"

# Generate HTML documentation with Redoc
echo "Generating HTML documentation..."
npx @redocly/cli build-docs openapi.json \
  --output=../../docs/api/index.html \
  --title="Neuravault API Documentation" \
  --theme.colors.primary.main="#6366f1"

# Generate Markdown documentation
echo "Generating Markdown documentation..."
npx widdershins openapi.json \
  --language_tabs 'python:Python' 'javascript:JavaScript' 'shell:cURL' \
  --summary \
  --outfile=../../docs/api/API.md

echo "API documentation generated successfully!"
echo "HTML: docs/api/index.html"
echo "Markdown: docs/api/API.md"
