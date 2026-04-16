'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Menu,
  X,
  Home,
  Search,
  MessageSquare,
  Network,
  FileText,
  Settings,
  LogOut,
  Users,
  Bell
} from 'lucide-react';

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
}

interface MobileNavProps {
  vaultId?: string;
  userName?: string;
  onLogout?: () => void;
}

export function MobileNav({ vaultId, userName, onLogout }: MobileNavProps) {
  const [isOpen, setIsOpen] = useState(false);
  const pathname = usePathname();

  const navItems: NavItem[] = vaultId ? [
    { href: `/vault/${vaultId}/search`, label: 'Search', icon: <Search className="w-5 h-5" /> },
    { href: `/vault/${vaultId}/chat`, label: 'Chat', icon: <MessageSquare className="w-5 h-5" /> },
    { href: `/vault/${vaultId}/graph`, label: 'Graph', icon: <Network className="w-5 h-5" /> },
    { href: `/vault/${vaultId}/documents`, label: 'Documents', icon: <FileText className="w-5 h-5" /> },
    { href: `/vault/${vaultId}/team`, label: 'Team', icon: <Users className="w-5 h-5" /> },
  ] : [
    { href: '/dashboard', label: 'Home', icon: <Home className="w-5 h-5" /> },
  ];

  const isActive = (href: string) => pathname.startsWith(href);

  return (
    <>
      {/* Mobile Header */}
      <header className="lg:hidden fixed top-0 left-0 right-0 z-50 bg-background border-b border-border">
        <div className="flex items-center justify-between px-4 py-3">
          <Link href="/dashboard" className="flex items-center gap-2">
            <span className="text-xl font-bold text-primary">NV</span>
          </Link>

          <div className="flex items-center gap-2">
            <button className="p-2.5 text-muted-foreground hover:bg-muted rounded-lg focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
              <Bell className="w-5 h-5" />
            </button>
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="p-2.5 text-muted-foreground hover:bg-muted rounded-lg focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
            >
              {isOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </header>

      {/* Mobile Navigation Overlay */}
      {isOpen && (
        <div
          className="lg:hidden fixed inset-0 z-40 bg-black/50"
          onClick={() => setIsOpen(false)}
        />
      )}

      {/* Mobile Navigation Drawer */}
      <nav className={`
        lg:hidden fixed top-0 right-0 z-50 h-full w-72 bg-card shadow-xl transform transition-transform duration-300
        ${isOpen ? 'translate-x-0' : 'translate-x-full'}
      `}>
        <div className="p-6">
          {/* User Info */}
          <div className="flex items-center gap-3 mb-6 pb-4 border-b border-border">
            <div className="w-10 h-10 bg-primary/10 rounded-full flex items-center justify-center">
              <span className="text-primary font-semibold">
                {userName?.charAt(0).toUpperCase() || 'U'}
              </span>
            </div>
            <div className="flex-1">
              <p className="font-medium text-foreground">{userName || 'User'}</p>
              <p className="text-sm text-muted-foreground">Team Member</p>
            </div>
          </div>

          {/* Navigation Items */}
          <div className="space-y-1">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setIsOpen(false)}
                className={`
                  flex items-center gap-3 px-4 py-3 rounded-lg transition-colors
                  ${isActive(item.href)
                    ? 'bg-primary/10 text-primary'
                    : 'text-foreground hover:bg-muted'}
                `}
              >
                {item.icon}
                <span className="font-medium">{item.label}</span>
              </Link>
            ))}
          </div>

          {/* Bottom Actions */}
          <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-border">
            <Link
              href="/settings"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-3 px-4 py-3 text-foreground hover:bg-muted rounded-lg"
            >
              <Settings className="w-5 h-5" />
              <span className="font-medium">Settings</span>
            </Link>
            <button
              onClick={() => {
                setIsOpen(false);
                onLogout?.();
              }}
              className="flex items-center gap-3 px-4 py-3 w-full text-foreground hover:bg-muted rounded-lg"
            >
              <LogOut className="w-5 h-5" />
              <span className="font-medium">Sign out</span>
            </button>
          </div>
        </div>
      </nav>

      {/* Desktop Sidebar (hidden on mobile) */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 bg-card border-r border-border">
        {/* Logo */}
        <div className="p-6 border-b border-border">
          <h1 className="text-2xl font-bold text-primary">Neuravault</h1>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-1">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`
                flex items-center gap-3 px-4 py-3 rounded-lg transition-colors
                ${isActive(item.href)
                  ? 'bg-primary/10 text-primary'
                  : 'text-foreground hover:bg-muted'}
              `}
            >
              {item.icon}
              <span className="font-medium">{item.label}</span>
            </Link>
          ))}
        </nav>

        {/* User Section */}
        <div className="p-4 border-t border-border">
          <div className="flex items-center gap-3 px-4 py-3">
            <div className="w-10 h-10 bg-primary/10 rounded-full flex items-center justify-center">
              <span className="text-primary font-semibold">
                {userName?.charAt(0).toUpperCase() || 'U'}
              </span>
            </div>
            <div className="flex-1">
              <p className="font-medium text-foreground">{userName || 'User'}</p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

// Responsive utility hooks
export function useIsMobile(): boolean {
  const [isMobile, setIsMobile] = React.useState(false);

  React.useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 1024);
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  return isMobile;
}

// Responsive container
export function ResponsiveContainer({ children }: { children: React.ReactNode }) {
  return (
    <div className="lg:pl-64 pt-14 lg:pt-0 min-h-screen bg-background">
      {children}
    </div>
  );
}
