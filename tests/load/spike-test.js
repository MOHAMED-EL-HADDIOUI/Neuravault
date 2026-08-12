import http from 'k6/http';
import { check, sleep } from 'k6';

/**
 * K6 Spike Testing Script
 *
 * Tests system behavior under sudden traffic spikes.
 *
 * Usage:
 *   k6 run spike-test.js
 */

export const options = {
  stages: [
    { duration: '10s', target: 10 },   // Normal load
    { duration: '10s', target: 100 },  // Spike to 100 users
    { duration: '30s', target: 100 },  // Stay at spike
    { duration: '10s', target: 10 },   // Return to normal
    { duration: '10s', target: 0 },    // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<1000'], // 95% under 1s during spike
    http_req_failed: ['rate<0.05'],    // Less than 5% errors
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:5000';

export default function () {
  // Test critical endpoints
  const endpoints = [
    '/health',
    '/readiness',
  ];

  endpoints.forEach((endpoint) => {
    const res = http.get(`${BASE_URL}${endpoint}`);
    check(res, {
      [`${endpoint} status 200`]: (r) => r.status === 200,
    });
  });

  sleep(1);
}
