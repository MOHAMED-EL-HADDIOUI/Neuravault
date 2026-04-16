'use client';

import React from 'react';
import { useTheme } from '@/lib/theme';
import { Sun, Moon, Monitor } from 'lucide-react';

interface ThemeToggleProps {
  variant?: 'icon' | 'button' | 'dropdown';
  className?: string;
}

export function ThemeToggle({ variant = 'icon', className = '' }: ThemeToggleProps) {
  const { theme, resolvedTheme, setTheme, toggleTheme } = useTheme();

  const themeIcons = {
    light: <Sun className="w-5 h-5" />,
    dark: <Moon className="w-5 h-5" />,
    system: <Monitor className="w-5 h-5" />,
  };

  const themeLabels = {
    light: 'Light',
    dark: 'Dark',
    system: 'System',
  };

  if (variant === 'dropdown') {
    return (
      <div className={`relative group ${className}`}>
        <button className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-muted transition-colors text-foreground">
          {themeIcons[theme]}
          <span className="text-sm font-medium">{themeLabels[theme]}</span>
        </button>
        <div className="absolute right-0 top-full mt-2 w-40 bg-card rounded-xl shadow-lg border border-border opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
          {(Object.keys(themeLabels) as Array<keyof typeof themeLabels>).map((t) => (
            <button
              key={t}
              onClick={() => setTheme(t)}
              className={`w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium transition-colors first:rounded-t-xl last:rounded-b-xl ${
                theme === t
                  ? 'bg-primary/10 text-primary'
                  : 'text-foreground hover:bg-muted'
              }`}
            >
              {themeIcons[t]}
              {themeLabels[t]}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (variant === 'button') {
    return (
      <button
        onClick={toggleTheme}
        className={`flex items-center gap-2 px-4 py-2 rounded-lg bg-muted text-foreground hover:bg-muted/80 transition-colors ${className}`}
        aria-label={`Current theme: ${resolvedTheme}. Click to toggle.`}
      >
        {resolvedTheme === 'dark' ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
        <span className="text-sm font-medium capitalize">{resolvedTheme} Mode</span>
      </button>
    );
  }

  // Default: icon only
  return (
    <button
      onClick={toggleTheme}
      className={`p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 ${className}`}
      aria-label={`Current theme: ${resolvedTheme}. Click to toggle.`}
    >
      {resolvedTheme === 'dark' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
    </button>
  );
}

