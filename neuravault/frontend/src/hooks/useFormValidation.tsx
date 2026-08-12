'use client';

import React, { useState, useCallback } from 'react';
import { AlertCircle, CheckCircle2, Eye, EyeOff } from 'lucide-react';

interface ValidationRule {
  validate: (value: string) => boolean;
  message: string;
}

interface UseFormValidationOptions {
  rules?: Record<string, ValidationRule[]>;
  validateOnChange?: boolean;
  validateOnBlur?: boolean;
}

interface FieldState {
  value: string;
  error: string | null;
  touched: boolean;
  validating: boolean;
}

export function useFormValidation(options: UseFormValidationOptions = {}) {
  const { rules = {}, validateOnChange = true, validateOnBlur = true } = options;
  const [fields, setFields] = useState<Record<string, FieldState>>({});

  const validateField = useCallback((name: string, value: string): string | null => {
    const fieldRules = rules[name];
    if (!fieldRules) return null;

    for (const rule of fieldRules) {
      if (!rule.validate(value)) {
        return rule.message;
      }
    }
    return null;
  }, [rules]);

  const handleChange = useCallback((name: string, value: string) => {
    setFields(prev => ({
      ...prev,
      [name]: {
        ...prev[name],
        value,
        error: validateOnChange ? validateField(name, value) : prev[name]?.error || null,
        touched: prev[name]?.touched || false,
        validating: false,
      }
    }));
  }, [validateField, validateOnChange]);

  const handleBlur = useCallback((name: string) => {
    setFields(prev => {
      const field = prev[name];
      if (!field) return prev;

      return {
        ...prev,
        [name]: {
          ...field,
          touched: true,
          error: validateOnBlur ? validateField(name, field.value) : field.error,
        }
      };
    });
  }, [validateField, validateOnBlur]);

  const validateAll = useCallback((): boolean => {
    let isValid = true;
    const newFields = { ...fields };

    Object.keys(rules).forEach(name => {
      const value = fields[name]?.value || '';
      const error = validateField(name, value);

      newFields[name] = {
        value,
        error,
        touched: true,
        validating: false,
      };

      if (error) isValid = false;
    });

    setFields(newFields);
    return isValid;
  }, [fields, rules, validateField]);

  const reset = useCallback(() => {
    setFields({});
  }, []);

  const getFieldProps = useCallback((name: string) => ({
    value: fields[name]?.value || '',
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      handleChange(name, e.target.value),
    onBlur: () => handleBlur(name),
  }), [fields, handleChange, handleBlur]);

  const getFieldState = useCallback((name: string) =>
    fields[name] || { value: '', error: null, touched: false, validating: false }
  , [fields]);

  return {
    fields,
    handleChange,
    handleBlur,
    validateAll,
    reset,
    getFieldProps,
    getFieldState,
  };
}

// Common validation rules
export const ValidationRules = {
  required: (message = 'This field is required'): ValidationRule => ({
    validate: (value) => value.trim().length > 0,
    message,
  }),

  email: (message = 'Please enter a valid email address'): ValidationRule => ({
    validate: (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value),
    message,
  }),

  minLength: (min: number, message?: string): ValidationRule => ({
    validate: (value) => value.length >= min,
    message: message || `Must be at least ${min} characters`,
  }),

  maxLength: (max: number, message?: string): ValidationRule => ({
    validate: (value) => value.length <= max,
    message: message || `Must be no more than ${max} characters`,
  }),

  password: (message = 'Password must be at least 8 characters with uppercase, lowercase, number, and special character'): ValidationRule => ({
    validate: (value) => {
      const hasUpperCase = /[A-Z]/.test(value);
      const hasLowerCase = /[a-z]/.test(value);
      const hasNumber = /[0-9]/.test(value);
      const hasSpecial = /[!@#$%^&*(),.?":{}|<>]/.test(value);
      const isLongEnough = value.length >= 8;
      return hasUpperCase && hasLowerCase && hasNumber && hasSpecial && isLongEnough;
    },
    message,
  }),

  match: (otherField: string, otherFieldLabel: string): ValidationRule => ({
    validate: (value) => true, // Needs access to other field value
    message: `Must match ${otherFieldLabel}`,
  }),

  url: (message = 'Please enter a valid URL'): ValidationRule => ({
    validate: (value) => {
      try {
        new URL(value);
        return true;
      } catch {
        return false;
      }
    },
    message,
  }),

  pattern: (regex: RegExp, message: string): ValidationRule => ({
    validate: (value) => regex.test(value),
    message,
  }),
};

// Form field component with validation
interface FormFieldProps {
  label: string;
  name: string;
  type?: 'text' | 'email' | 'password' | 'textarea';
  placeholder?: string;
  required?: boolean;
  error?: string | null;
  touched?: boolean;
  showPasswordToggle?: boolean;
  helpText?: string;
  className?: string;
  [key: string]: any;
}

export function FormField({
  label,
  name,
  type = 'text',
  placeholder,
  required,
  error,
  touched,
  showPasswordToggle,
  helpText,
  className = '',
  ...props
}: FormFieldProps) {
  const [showPassword, setShowPassword] = useState(false);
  const hasError = touched && error;
  const isValid = touched && !error && props.value;

  const inputType = type === 'password' && showPassword ? 'text' : type;

  const InputComponent = type === 'textarea' ? 'textarea' : 'input';

  return (
    <div className={`space-y-1 ${className}`}>
      <label htmlFor={name} className="block text-sm font-medium text-gray-700 dark:text-gray-300">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>

      <div className="relative">
        <InputComponent
          id={name}
          name={name}
          type={inputType}
          placeholder={placeholder}
          required={required}
          className={`
            w-full px-3 py-2 border rounded-lg
            focus:outline-none focus:ring-2 focus:ring-offset-0
            disabled:opacity-50 disabled:cursor-not-allowed
            ${hasError
              ? 'border-red-500 focus:ring-red-500 focus:border-red-500'
              : isValid
              ? 'border-green-500 focus:ring-green-500 focus:border-green-500'
              : 'border-gray-300 dark:border-gray-600 focus:ring-blue-500 focus:border-blue-500'
            }
            ${type === 'password' && showPasswordToggle ? 'pr-10' : ''}
            dark:bg-gray-800 dark:text-gray-100
          `}
          aria-invalid={hasError ? 'true' : 'false'}
          aria-describedby={hasError ? `${name}-error` : helpText ? `${name}-help` : undefined}
          {...props}
        />

        {/* Password toggle */}
        {type === 'password' && showPasswordToggle && (
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
          >
            {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
          </button>
        )}

        {/* Validation icon */}
        {touched && (
          <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">
            {hasError ? (
              <AlertCircle className="w-5 h-5 text-red-500" />
            ) : isValid ? (
              <CheckCircle2 className="w-5 h-5 text-green-500" />
            ) : null}
          </div>
        )}
      </div>

      {/* Error message */}
      {hasError && (
        <p id={`${name}-error`} className="text-sm text-red-600 dark:text-red-400 flex items-center gap-1">
          <AlertCircle className="w-4 h-4" />
          {error}
        </p>
      )}

      {/* Help text */}
      {helpText && !hasError && (
        <p id={`${name}-help`} className="text-sm text-gray-500 dark:text-gray-400">
          {helpText}
        </p>
      )}
    </div>
  );
}

// Password strength indicator
export function PasswordStrengthIndicator({ password }: { password: string }) {
  const getStrength = () => {
    let strength = 0;
    if (password.length >= 8) strength++;
    if (password.length >= 12) strength++;
    if (/[a-z]/.test(password)) strength++;
    if (/[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) strength++;
    return strength;
  };

  const strength = getStrength();
  const percentage = (strength / 6) * 100;

  const getColor = () => {
    if (strength <= 2) return 'bg-red-500';
    if (strength <= 4) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  const getLabel = () => {
    if (strength <= 2) return 'Weak';
    if (strength <= 4) return 'Medium';
    return 'Strong';
  };

  if (!password) return null;

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="text-gray-600 dark:text-gray-400">Password strength:</span>
        <span className={`font-medium ${
          strength <= 2 ? 'text-red-600' : strength <= 4 ? 'text-yellow-600' : 'text-green-600'
        }`}>
          {getLabel()}
        </span>
      </div>
      <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
        <div
          className={`h-full ${getColor()} rounded-full transition-all duration-300`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}
