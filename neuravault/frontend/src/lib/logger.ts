/**
 * Frontend Logger Utility
 *
 * Environment-aware logging that:
 * - Logs to console in development
 * - Silent in production (or sends to monitoring service)
 * - Provides structured logging with context
 */

type LogLevel = 'debug' | 'info' | 'warn' | 'error';

interface LogContext {
  [key: string]: any;
}

class Logger {
  private isDevelopment: boolean;
  private isTest: boolean;

  constructor() {
    this.isDevelopment = process.env.NODE_ENV === 'development';
    this.isTest = process.env.NODE_ENV === 'test';
  }

  private shouldLog(level: LogLevel): boolean {
    // Never log in test environment
    if (this.isTest) return false;

    // In production, only log errors
    if (!this.isDevelopment && level !== 'error') return false;

    return true;
  }

  private formatMessage(level: LogLevel, message: string, context?: LogContext): string {
    const timestamp = new Date().toISOString();
    const contextStr = context ? ` ${JSON.stringify(context)}` : '';
    return `[${timestamp}] [${level.toUpperCase()}] ${message}${contextStr}`;
  }

  private sendToMonitoring(level: LogLevel, message: string, context?: LogContext): void {
    // In production, send errors to monitoring service (Sentry, etc.)
    if (!this.isDevelopment && level === 'error') {
      // TODO: Integrate with Sentry or similar
      // For now, we'll use console.error as fallback
      console.error(this.formatMessage(level, message, context));
    }
  }

  debug(message: string, context?: LogContext): void {
    if (this.shouldLog('debug')) {
      console.debug(this.formatMessage('debug', message, context));
    }
  }

  info(message: string, context?: LogContext): void {
    if (this.shouldLog('info')) {
      console.info(this.formatMessage('info', message, context));
    }
  }

  warn(message: string, context?: LogContext): void {
    if (this.shouldLog('warn')) {
      console.warn(this.formatMessage('warn', message, context));
    }
  }

  error(message: string, error?: Error | unknown, context?: LogContext): void {
    const errorContext = {
      ...context,
      error: error instanceof Error ? {
        message: error.message,
        stack: error.stack,
        name: error.name,
      } : error,
    };

    if (this.shouldLog('error')) {
      console.error(this.formatMessage('error', message, errorContext));
    }

    this.sendToMonitoring('error', message, errorContext);
  }

  // Convenience method for API errors
  apiError(endpoint: string, error: unknown, context?: LogContext): void {
    this.error(`API Error: ${endpoint}`, error, {
      ...context,
      endpoint,
      timestamp: Date.now(),
    });
  }
}

// Export singleton instance
export const logger = new Logger();

// Export for testing
export { Logger };
