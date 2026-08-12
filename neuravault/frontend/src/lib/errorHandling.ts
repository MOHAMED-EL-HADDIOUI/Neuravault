/**
 * Enhanced error handling utilities for frontend.
 */

export interface ErrorDetails {
  message: string;
  code?: string;
  retryable: boolean;
  userAction?: string;
}

/**
 * Parse API error and provide user-friendly message with guidance.
 */
export function parseApiError(error: any): ErrorDetails {
  // Network errors
  if (error instanceof TypeError && error.message.includes('fetch')) {
    return {
      message: 'Unable to connect to the server',
      code: 'NETWORK_ERROR',
      retryable: true,
      userAction: 'Check your internet connection and try again',
    };
  }

  // Timeout errors
  if (error.name === 'AbortError' || error.message?.includes('timeout')) {
    return {
      message: 'Request timed out',
      code: 'TIMEOUT',
      retryable: true,
      userAction: 'The server is taking too long to respond. Please try again.',
    };
  }

  // Parse HTTP errors
  if (error.response) {
    const status = error.response.status;
    const detail = error.response.data?.detail || error.message;

    switch (status) {
      case 400:
        return {
          message: detail || 'Invalid request',
          code: 'BAD_REQUEST',
          retryable: false,
          userAction: 'Please check your input and try again',
        };

      case 401:
        return {
          message: 'Your session has expired',
          code: 'UNAUTHORIZED',
          retryable: false,
          userAction: 'Please log in again',
        };

      case 403:
        return {
          message: 'You don\'t have permission to do this',
          code: 'FORBIDDEN',
          retryable: false,
          userAction: 'Contact your vault owner for access',
        };

      case 404:
        return {
          message: 'Resource not found',
          code: 'NOT_FOUND',
          retryable: false,
          userAction: 'The item you\'re looking for may have been deleted',
        };

      case 413:
        return {
          message: 'File is too large',
          code: 'FILE_TOO_LARGE',
          retryable: false,
          userAction: 'Please upload a file smaller than 50MB',
        };

      case 429:
        return {
          message: 'Too many requests',
          code: 'RATE_LIMITED',
          retryable: true,
          userAction: 'Please wait a moment and try again',
        };

      case 500:
      case 502:
      case 503:
        return {
          message: 'Server error',
          code: 'SERVER_ERROR',
          retryable: true,
          userAction: 'Our servers are having issues. Please try again in a few minutes.',
        };

      default:
        return {
          message: detail || 'Something went wrong',
          code: 'UNKNOWN_ERROR',
          retryable: true,
          userAction: 'Please try again',
        };
    }
  }

  // Generic error
  return {
    message: error.message || 'An unexpected error occurred',
    code: 'UNKNOWN_ERROR',
    retryable: true,
    userAction: 'Please try again',
  };
}

/**
 * Retry function with exponential backoff.
 */
export async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  maxRetries: number = 3,
  baseDelay: number = 1000
): Promise<T> {
  let lastError: any;

  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await fn();
    } catch (error) {
      lastError = error;
      const errorDetails = parseApiError(error);

      // Don't retry if not retryable
      if (!errorDetails.retryable) {
        throw error;
      }

      // Don't retry on last attempt
      if (attempt === maxRetries - 1) {
        throw error;
      }

      // Exponential backoff
      const delay = baseDelay * Math.pow(2, attempt);
      await new Promise(resolve => setTimeout(resolve, delay));
    }
  }

  throw lastError;
}

/**
 * Create a timeout promise.
 */
export function withTimeout<T>(
  promise: Promise<T>,
  timeoutMs: number = 30000
): Promise<T> {
  return Promise.race([
    promise,
    new Promise<T>((_, reject) =>
      setTimeout(() => reject(new Error('Request timeout')), timeoutMs)
    ),
  ]);
}
