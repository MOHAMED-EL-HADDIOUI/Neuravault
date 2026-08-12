import http from 'k6/http';
import { check, sleep } from 'k6';

/**
 * K6 Stress Testing Script
 *
 * Tests system limits by gradually increasing load until failure.
 *
 * Usage:
 *   k6 run stress-test.js
 */

export const options = {
  stages: [
    { duration: '2m', target: 50 },    // Ramp up to 50 users
    { duration: '5m', target: 50 },    // Stay at 50
    { duration: '2m', target: 100 },   // Ramp up to 100
    { duration: '5m', target: 100 },   // Stay at 100
    { duration: '2m', target: 200 },   // Ramp up to 200
    { duration: '5m', target: 200 },   // Stay at 200
    { duration: '2m', target: 0 },     // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(99)<2000'], // 99% under 2s
    http_req_failed: ['rate<0.1'],     // Less than 10% errors
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:5000';

export default function () {
  const res = http.get(`${BASE_URL}/health`);
  check(res, {
    'status 200': (r) => r.status === 200,
  });

  sleep(1);
}
