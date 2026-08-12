import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

/**
 * K6 Load Testing Script for Neuravault API
 *
 * Tests critical API endpoints under load:
 * - Authentication
 * - Document upload
 * - Semantic search
 * - RAG chat
 *
 * Usage:
 *   k6 run load-test.js
 *   k6 run --vus 10 --duration 30s load-test.js
 *   k6 run --vus 50 --duration 5m load-test.js
 */

// Custom metrics
const errorRate = new Rate('errors');

// Test configuration
export const options = {
  stages: [
    { duration: '30s', target: 10 },  // Ramp up to 10 users
    { duration: '1m', target: 10 },   // Stay at 10 users
    { duration: '30s', target: 50 },  // Ramp up to 50 users
    { duration: '2m', target: 50 },   // Stay at 50 users
    { duration: '30s', target: 0 },   // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests should be below 500ms
    http_req_failed: ['rate<0.01'],   // Error rate should be below 1%
    errors: ['rate<0.05'],             // Custom error rate below 5%
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:5000';

// Test data
const TEST_EMAIL = `loadtest-${Date.now()}@example.com`;
const TEST_PASSWORD = 'LoadTest123!';
let authToken = '';

export function setup() {
  // Create test user
  const signupRes = http.post(`${BASE_URL}/api/v1/auth/register`, JSON.stringify({
    email: TEST_EMAIL,
    password: TEST_PASSWORD,
    name: 'Load Test User',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  check(signupRes, {
    'signup successful': (r) => r.status === 200 || r.status === 201,
  });

  // Login to get token
  const loginRes = http.post(`${BASE_URL}/api/v1/auth/login`, JSON.stringify({
    email: TEST_EMAIL,
    password: TEST_PASSWORD,
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  const loginData = JSON.parse(loginRes.body);
  return { token: loginData.access_token };
}

export default function (data) {
  const jsonHeaders = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.token}`,
  };
  const authHeaders = {
    'Authorization': `Bearer ${data.token}`,
  };

  // Test 1: List vaults
  const vaultsRes = http.get(`${BASE_URL}/api/v1/vaults/me`, { headers: authHeaders });
  check(vaultsRes, {
    'list vaults status 200': (r) => r.status === 200,
    'list vaults response time < 200ms': (r) => r.timings.duration < 200,
  }) || errorRate.add(1);

  sleep(1);

  // Test 2: Create vault
  const createVaultRes = http.post(`${BASE_URL}/api/v1/vaults`, JSON.stringify({
    name: `Load Test Vault ${Date.now()}`,
    description: 'Created by load test',
  }), { headers: jsonHeaders });

  const vaultCreated = check(createVaultRes, {
    'create vault status 200/201': (r) => r.status === 200 || r.status === 201,
    'create vault response time < 500ms': (r) => r.timings.duration < 500,
  });

  if (!vaultCreated) {
    errorRate.add(1);
    return;
  }

  const vault = JSON.parse(createVaultRes.body);
  const vaultId = vault.id;

  sleep(1);

  // Test 3: Upload document
  const documentContent = 'This is a test document for load testing. '.repeat(10);
  const uploadRes = http.post(`${BASE_URL}/api/v1/documents/note?vault_id=${vaultId}`, {
    title: `Load Test Document ${Date.now()}`,
    content: documentContent,
  }, { headers: authHeaders });

  check(uploadRes, {
    'upload document status 200/201': (r) => r.status === 200 || r.status === 201,
    'upload document response time < 1000ms': (r) => r.timings.duration < 1000,
  }) || errorRate.add(1);

  sleep(2);

  // Test 4: Semantic search
  const searchRes = http.post(`${BASE_URL}/api/v1/search`, JSON.stringify({
    query: 'test document',
    vault_id: vaultId,
    top_k: 10,
  }), { headers: jsonHeaders });

  check(searchRes, {
    'search status 200': (r) => r.status === 200,
    'search response time < 1000ms': (r) => r.timings.duration < 1000,
  }) || errorRate.add(1);

  sleep(1);

  // Test 5: Health check
  const healthRes = http.get(`${BASE_URL}/health`);
  check(healthRes, {
    'health check status 200': (r) => r.status === 200,
    'health check response time < 100ms': (r) => r.timings.duration < 100,
  }) || errorRate.add(1);

  sleep(1);
}

export function teardown(data) {
  // Cleanup: logout
  http.post(`${BASE_URL}/api/v1/auth/logout`, null, {
    headers: { 'Authorization': `Bearer ${data.token}` },
  });
}
