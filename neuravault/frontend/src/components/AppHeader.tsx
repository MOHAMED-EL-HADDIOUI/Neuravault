'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAppStore } from '@/lib/store';
import { ThemeToggle } from './ThemeToggle';
import {
  Brain, LogOut, User, Settings, Folder, Search, MessageSquare,
  Network, Bell, ChevronDown, Menu, X, Plus, ChevronLeft
} from 'lucide-react';

interface AppHeaderProps {
  title?: string;
  subtitle?: string;
  showBackButton?: boolean;
  backHref?: string;
  actions?: React.ReactNode;
  breadcrumbs?: { label: string; href?: string }[];
}

export default function AppHeader({
  title,
  subtitle,
  showBackButton = false,
  backHref = '/dashboard',
  actions,
  breadcrumbs,
}: AppHeaderProps) {
  const router = useRouter();
  const pathname = usePathname();
  const currentVault = useAppStore((state) => state.currentVault);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const [user, setUser] = useState<{ name?: string; email: string; avatar_url?: string } | null>(null);

  useEffect(() => {
    const userStr = localStorage.getItem('user');
    if (userStr) {
      setUser(JSON.parse(userStr));
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    router.push('/login');
  };

  const isActive = (path: string) => {
    if (path === '/dashboard' && pathname === '/dashboard') return true;
    if (path.startsWith('/vault') && pathname?.startsWith('/vault')) return true;
    return pathname?.startsWith(path);
  };

  const vaultsHref = '/dashboard#vaults';
  const chatHref = currentVault?.id ? `/vault/${currentVault.id}/chat` : '/dashboard';
  const graphHref = currentVault?.id ? `/vault/${currentVault.id}/graph` : '/dashboard';

  return (
    <>
      {/* Main Navigation Bar */}
      <header className="bg-background border-b border-border sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <div className="flex items-center gap-4">
              <Link href="/dashboard" className="flex items-center gap-2">
                <Brain className="w-8 h-8 text-primary" />
                <span className="font-bold text-xl text-foreground hidden sm:block">Neuravault</span>
              </Link>
            </div>

            {/* Desktop Navigation */}
            <nav className="hidden md:flex items-center gap-1">
              <NavLink href="/dashboard" isActive={isActive('/dashboard')} icon={<Folder className="w-4 h-4" />}>
                Dashboard
              </NavLink>
              <NavLink href={vaultsHref} isActive={isActive('/dashboard')} icon={<Search className="w-4 h-4" />}>
                Vaults
              </NavLink>
              <NavLink href={chatHref} isActive={isActive('/vault')} icon={<MessageSquare className="w-4 h-4" />}>
                Chat
              </NavLink>
              <NavLink href={graphHref} isActive={isActive('/vault')} icon={<Network className="w-4 h-4" />}>
                Graph
              </NavLink>
            </nav>

            {/* Right Actions */}
            <div className="flex items-center gap-2">
              <ThemeToggle />

              <button
                className="p-2.5 text-muted-foreground hover:bg-muted rounded-lg relative focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 transition-colors"
                aria-label="Open notifications"
              >
                <Bell className="w-5 h-5" />
                <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-destructive rounded-full"></span>
              </button>

              {/* User Menu */}
              <div className="relative">
                <button
                  onClick={() => setShowUserMenu(!showUserMenu)}
                  aria-label="Open user menu"
                  className="flex items-center gap-2 p-2 hover:bg-muted rounded-lg focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 transition-colors"
                >
                  <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-medium">
                    {user?.name?.[0] || user?.email?.[0] || 'U'}
                  </div>
                  <ChevronDown className="w-4 h-4 text-muted-foreground hidden sm:block" />
                </button>

                {showUserMenu && (
                  <div className="absolute right-0 mt-2 w-48 bg-card rounded-lg shadow-lg border border-border py-1 z-50">
                    <Link href="/profile" className="flex items-center gap-2 px-4 py-2 text-sm text-foreground hover:bg-muted">
                      <User className="w-4 h-4" />
                      Profile
                    </Link>
                    <Link href="/settings" className="flex items-center gap-2 px-4 py-2 text-sm text-foreground hover:bg-muted">
                      <Settings className="w-4 h-4" />
                      Settings
                    </Link>
                    <div className="border-t border-border my-1"></div>
                    <button onClick={handleLogout} className="flex items-center gap-2 px-4 py-2 text-sm text-destructive hover:bg-destructive/10 w-full text-left">
                      <LogOut className="w-4 h-4" />
                      Logout
                    </button>
                  </div>
                )}
              </div>

              {/* Mobile Menu Button */}
              <button
                onClick={() => setShowMobileMenu(!showMobileMenu)}
                aria-label={showMobileMenu ? 'Close navigation menu' : 'Open navigation menu'}
                className="md:hidden p-2.5 text-muted-foreground hover:bg-muted rounded-lg focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 transition-colors"
              >
                {showMobileMenu ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Menu */}
        {showMobileMenu && (
          <div className="md:hidden border-t border-border bg-background">
            <div className="px-4 py-3 space-y-1">
              <MobileNavLink href="/dashboard" isActive={isActive('/dashboard')} icon={<Folder className="w-5 h-5" />}>
                Dashboard
              </MobileNavLink>
              <MobileNavLink href={vaultsHref} isActive={isActive('/dashboard')} icon={<Search className="w-5 h-5" />}>
                Vaults
              </MobileNavLink>
              <MobileNavLink href={chatHref} isActive={isActive('/vault')} icon={<MessageSquare className="w-5 h-5" />}>
                Chat
              </MobileNavLink>
              <MobileNavLink href={graphHref} isActive={isActive('/vault')} icon={<Network className="w-5 h-5" />}>
                Graph
              </MobileNavLink>
            </div>
          </div>
        )}
      </header>

      {/* Page Title Section */}
      {(title || showBackButton) && (
        <div className="bg-background border-b border-border">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
            <div className="flex items-center justify-between">
              <div>
                {showBackButton && (
                  <button
                    onClick={() => router.push(backHref)}
                    className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-2"
                  >
                    <ChevronLeft className="w-4 h-4" />
                    Back
                  </button>
                )}
                {title && <h1 className="text-2xl font-bold text-foreground">{title}</h1>}
                {subtitle && <p className="text-muted-foreground mt-1">{subtitle}</p>}
              </div>
              {actions && <div className="flex items-center gap-3">{actions}</div>}
            </div>
          </div>
        </div>
      )}

      {/* Breadcrumbs */}
      {breadcrumbs && breadcrumbs.length > 0 && (
        <div className="bg-muted border-b border-border">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3">
            <nav className="flex items-center gap-2 text-sm" aria-label="Breadcrumb">
              <Link href="/dashboard" className="text-muted-foreground hover:text-foreground">
                Home
              </Link>
              {breadcrumbs.map((crumb, index) => (
                <React.Fragment key={index}>
                  <span className="text-muted-foreground">/</span>
                  {crumb.href ? (
                    <Link href={crumb.href} className="text-muted-foreground hover:text-foreground">
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className="text-foreground font-medium">{crumb.label}</span>
                  )}
                </React.Fragment>
              ))}
            </nav>
          </div>
        </div>
      )}
    </>
  );
}

// Navigation Link Component
function NavLink({ href, isActive, icon, children }: { href: string; isActive: boolean; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 ${
        isActive
          ? 'bg-primary/10 text-primary'
          : 'text-muted-foreground hover:bg-muted hover:text-foreground'
      }`}
    >
      {icon}
      <span>{children}</span>
    </Link>
  );
}

// Mobile Navigation Link
function MobileNavLink({ href, isActive, icon, children }: { href: string; isActive: boolean; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
        isActive
          ? 'bg-primary/10 text-primary'
          : 'text-muted-foreground hover:bg-muted hover:text-foreground'
      }`}
    >
      {icon}
      <span>{children}</span>
    </Link>
  );
}
