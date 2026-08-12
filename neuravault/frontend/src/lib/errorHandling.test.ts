import { describe, it, expect, vi } from 'vitest';
import { parseApiError, retryWithBackoff, withTimeout } from './errorHandling';

describe('errorHandling', () => {
  describe('parseApiError', () => {
    it('handles network errors', () => {
      const error = new TypeError('Failed to fetch');
      const result = parseApiError(error);

      expect(result.code).toBe('NETWORK_ERROR');
      expect(result.retryable).toBe(true);
      expect(result.message).toContain('connect');
    });

    it('handles timeout errors', () => {
      const error = new Error('Request timeout');
      const result = parseApiError(error);

      expect(result.code).toBe('TIMEOUT');
      expect(result.retryable).toBe(true);
    });

    it('handles 400 Bad Request', () => {
      const error = {
        response: {
          status: 400,
          data: { detail: 'Invalid input' },
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('BAD_REQUEST');
      expect(result.retryable).toBe(false);
      expect(result.message).toBe('Invalid input');
    });

    it('handles 401 Unauthorized', () => {
      const error = {
        response: {
          status: 401,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('UNAUTHORIZED');
      expect(result.retryable).toBe(false);
      expect(result.message).toContain('session');
    });

    it('handles 403 Forbidden', () => {
      const error = {
        response: {
          status: 403,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('FORBIDDEN');
      expect(result.retryable).toBe(false);
    });

    it('handles 404 Not Found', () => {
      const error = {
        response: {
          status: 404,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('NOT_FOUND');
      expect(result.retryable).toBe(false);
    });

    it('handles 413 File Too Large', () => {
      const error = {
        response: {
          status: 413,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('FILE_TOO_LARGE');
      expect(result.retryable).toBe(false);
      expect(result.userAction).toContain('50MB');
    });

    it('handles 429 Rate Limited', () => {
      const error = {
        response: {
          status: 429,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('RATE_LIMITED');
      expect(result.retryable).toBe(true);
    });

    it('handles 500 Server Error', () => {
      const error = {
        response: {
          status: 500,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('SERVER_ERROR');
      expect(result.retryable).toBe(true);
    });

    it('handles 502 Bad Gateway', () => {
      const error = {
        response: {
          status: 502,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('SERVER_ERROR');
      expect(result.retryable).toBe(true);
    });

    it('handles 503 Service Unavailable', () => {
      const error = {
        response: {
          status: 503,
          data: {},
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('SERVER_ERROR');
      expect(result.retryable).toBe(true);
    });

    it('handles unknown HTTP errors', () => {
      const error = {
        response: {
          status: 418,
          data: { detail: "I'm a teapot" },
        },
      };
      const result = parseApiError(error);

      expect(result.code).toBe('UNKNOWN_ERROR');
      expect(result.retryable).toBe(true);
    });

    it('handles generic errors', () => {
      const error = new Error('Something went wrong');
      const result = parseApiError(error);

      expect(result.code).toBe('UNKNOWN_ERROR');
      expect(result.message).toBe('Something went wrong');
    });
  });

  describe('retryWithBackoff', () => {
    it('succeeds on first try', async () => {
      const fn = vi.fn().mockResolvedValue('success');
      const result = await retryWithBackoff(fn, 3, 100);

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('retries on retryable errors', async () => {
      const fn = vi
        .fn()
        .mockRejectedValueOnce({ response: { status: 500 } })
        .mockRejectedValueOnce({ response: { status: 500 } })
        .mockResolvedValue('success');

      const result = await retryWithBackoff(fn, 3, 10);

      expect(result).toBe('success');
      expect(fn).toHaveBeenCalledTimes(3);
    });

    it('does not retry on non-retryable errors', async () => {
      const fn = vi.fn().mockRejectedValue({ response: { status: 400 } });

      await expect(retryWithBackoff(fn, 3, 10)).rejects.toEqual({
        response: { status: 400 },
      });

      expect(fn).toHaveBeenCalledTimes(1);
    });

    it('throws after max retries', async () => {
      const fn = vi.fn().mockRejectedValue({ response: { status: 500 } });

      await expect(retryWithBackoff(fn, 3, 10)).rejects.toEqual({
        response: { status: 500 },
      });

      expect(fn).toHaveBeenCalledTimes(3);
    });
  });

  describe('withTimeout', () => {
    it('resolves if promise completes in time', async () => {
      const promise = Promise.resolve('success');
      const result = await withTimeout(promise, 1000);

      expect(result).toBe('success');
    });

    it('rejects if promise times out', async () => {
      const promise = new Promise(resolve => setTimeout(resolve, 2000));

      await expect(withTimeout(promise, 100)).rejects.toThrow('timeout');
    });

    it('uses default timeout', async () => {
      const promise = new Promise(resolve => setTimeout(resolve, 31000));

      await expect(withTimeout(promise, 100)).rejects.toThrow('timeout');
    }, 10000);
  });
});
