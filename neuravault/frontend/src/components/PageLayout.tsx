'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useRouter, usePathname } from 'next/navigation';
import { getCurrentUser, logout, type User as CurrentUser } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import { ThemeToggle } from './ThemeToggle';
import {
  Brain, LogOut, User, Settings, Folder, Search, MessageSquare,
  Network, Bell, ChevronDown, Menu, X, Plus
} from 'lucide-react';

interface PageLayoutProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  showBackButton?: boolean;
  backHref?: string;
  showSidebar?: boolean;
  sidebarContent?: React.ReactNode;
  fullWidth?: boolean;
}

export default function PageLayout({
  children,
  title,
  subtitle,
  actions,
  showBackButton = false,
  backHref = '/dashboard',
  showSidebar = false,
  sidebarContent,
  fullWidth = false,
}: PageLayoutProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const [user, setUser] = useState<CurrentUser | null>(null);

  const currentVault = useAppStore((state) => state.currentVault);

  useEffect(() => {
    setUser(getCurrentUser());
  }, []);

  const handleLogout = async () => {
    await logout();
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
    <div className="min-h-screen bg-background">
      {/* Top Navigation */}
      <header className="bg-background border-b border-border sticky top-0 z-50" role="banner">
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
            <nav className="hidden md:flex items-center gap-1" role="navigation" aria-label="Main navigation">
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
            </div>
          </div>
        </div>
      </header>

      {/* Page Header */}
      {(title || showBackButton) && (
        <div className="bg-background border-b border-border">
          <div className={`${fullWidth ? 'w-full' : 'max-w-7xl mx-auto'} px-4 sm:px-6 lg:px-8 py-6`}>
            <div className="flex items-center justify-between">
              <div>
                {showBackButton && (
                  <Link href={backHref} className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-2">
                    <ChevronDown className="w-4 h-4 rotate-90" />
                    Back
                  </Link>
                )}
                {title && <h1 className="text-2xl font-bold text-foreground">{title}</h1>}
                {subtitle && <p className="text-muted-foreground mt-1">{subtitle}</p>}
              </div>
              {actions && <div className="flex items-center gap-3">{actions}</div>}
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main id="main-content" className={`${fullWidth ? 'w-full' : 'max-w-7xl mx-auto'} px-4 sm:px-6 lg:px-8 py-8 flex-1`} role="main">
        {showSidebar ? (
          <div className="flex gap-8">
            <div className="flex-1 min-w-0">{children}</div>
            <aside className="w-80 hidden lg:block" role="complementary" aria-label="Sidebar">{sidebarContent}</aside>
          </div>
        ) : (
          children
        )}
      </main>
    </div>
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
