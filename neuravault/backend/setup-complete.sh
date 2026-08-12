#!/bin/bash
# Complete Setup and Deployment Script for Neuravault
# Run this script to set up everything from scratch

set -e

echo "🚀 Neuravault Complete Setup Script"
echo "===================================="
echo ""

# Check if running from project root
if [ ! -d "neuravault" ]; then
    echo "❌ Error: Must run from project root directory"
    exit 1
fi

echo "📦 Step 1: Installing Backend Dependencies..."
cd neuravault/backend
pip install -r requirements.txt
echo "✅ Backend dependencies installed"
echo ""

echo "🗄️  Step 2: Running Database Migrations..."
if [ -z "$DATABASE_URL" ]; then
    echo "⚠️  Warning: DATABASE_URL not set. Using default..."
    export DATABASE_URL="postgresql://neuravault:neuravault@localhost:5432/neuravault"
fi

alembic upgrade head
echo "✅ Database migrations applied"
echo ""

echo "📦 Step 3: Installing Frontend Dependencies..."
cd ../frontend
npm ci --legacy-peer-deps
echo "✅ Frontend dependencies installed"
echo ""

echo "🧪 Step 4: Installing E2E Test Dependencies..."
cd e2e
npm install
npx playwright install chromium
echo "✅ E2E test dependencies installed"
echo ""

echo "♿ Step 5: Installing Accessibility Test Dependencies..."
cd ../accessibility
npm install
echo "✅ Accessibility test dependencies installed"
echo ""

echo "🏗️  Step 6: Building Frontend..."
cd ..
npm run build
echo "✅ Frontend built"
echo ""

echo "🧪 Step 7: Running Tests..."
echo ""

echo "  📝 Backend Tests..."
cd ../backend
pytest tests/ -v --tb=short
echo "  ✅ Backend tests passed"
echo ""

echo "  📝 Frontend Tests..."
cd ../frontend
npm run test -- --run
echo "  ✅ Frontend tests passed"
echo ""

echo "===================================="
echo "✅ Setup Complete!"
echo "===================================="
echo ""
echo "📋 Next Steps:"
echo ""
echo "1. Configure environment variables in neuravault/backend/.env:"
echo "   - SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM"
echo "   - GOOGLE_API_KEY"
echo "   - JWT_SECRET (min 32 chars)"
echo "   - PERSPECTIVE_API_KEY (optional, for content moderation)"
echo ""
echo "2. Start the application:"
echo "   docker-compose up -d"
echo ""
echo "3. Access the application:"
echo "   - Frontend: http://localhost:3000"
echo "   - API: http://localhost:5000"
echo "   - API Docs: http://localhost:5000/docs"
echo ""
echo "4. Run E2E tests:"
echo "   cd neuravault/frontend/e2e && npm test"
echo ""
echo "5. Run accessibility tests:"
echo "   cd neuravault/frontend/accessibility && npm run test:a11y"
echo ""
echo "🎉 Neuravault is ready for production!"
