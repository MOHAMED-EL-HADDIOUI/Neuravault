'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAppStore } from '@/lib/store';
import { ThemeToggle } from './ThemeToggle';
import {
  Brain, LogOut, User, Settings, Folder, Search, MessageSquare,
  Network, Bell, ChevronDown, Menu, X, Plus, ArrowLeft
} from 'lucide-react';

interface PageWrapperProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  showBackButton?: boolean;
  backHref?: string;
  showSidebar?: boolean;
  sidebarContent?: React.ReactNode;
  fullWidth?: boolean;
  breadcrumbs?: { label: string; href?: string; icon?: React.ReactNode }[];
  vaultId?: string;
  vaultName?: string;
  showHeader?: boolean;
}

export default function PageWrapper({
  children,
  title,
  subtitle,
  actions,
  showBackButton = false,
  backHref = '/dashboard',
  showSidebar = false,
  sidebarContent,
  fullWidth = false,
  breadcrumbs,
  vaultId,
  vaultName,
  showHeader = true,
}: PageWrapperProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const [user, setUser] = useState<{ name?: string; email: string; avatar_url?: string } | null>(null);

  const currentVault = useAppStore((state) => state.currentVault);
  const setCurrentVault = useAppStore((state) => state.setCurrentVault);

  useEffect(() => {
    const userStr = localStorage.getItem('user');
    if (userStr) {
      setUser(JSON.parse(userStr));
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setCurrentVault(null);
    router.push('/login');
  };

  const isActive = (path: string) => {
    if (path === '/dashboard' && pathname === '/dashboard') return true;
    if (path.startsWith('/vault') && pathname?.startsWith('/vault')) return true;
    return pathname?.startsWith(path);
  };

  const effectiveVaultName = vaultName || currentVault?.name;
  const effectiveVaultId = vaultId || currentVault?.id;
  const vaultsHref = '/dashboard#vaults';
  const chatHref = effectiveVaultId ? `/vault/${effectiveVaultId}/chat` : '/dashboard';
  const graphHref = effectiveVaultId ? `/vault/${effectiveVaultId}/graph` : '/dashboard';

  // Build breadcrumbs if not provided but vault info is available
  const effectiveBreadcrumbs = breadcrumbs || (effectiveVaultId && effectiveVaultName ? [
    { label: effectiveVaultName, href: `/vault/${effectiveVaultId}` },
    { label: title || 'Page' },
  ] : undefined);

  return (
    <div className="min-h-screen bg-background">
      {showHeader && (
        <>
          {/* Main Navigation Bar */}
          <header className="bg-card border-b border-border sticky top-0 z-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex items-center justify-between h-16">
                {/* Logo */}
                <div className="flex items-center gap-4">
                  <Link href="/dashboard" className="flex items-center gap-2 group">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center shadow-sm group-hover:shadow-md transition-[background-color,border-color,box-shadow,transform,opacity,color]">
                      <Brain className="w-6 h-6 text-white" />
                    </div>
                    <span className="font-bold text-xl text-foreground hidden sm:block">Neuravault</span>
                  </Link>

                  {/* Breadcrumb separator and vault name */}
                  {effectiveVaultName && (
                    <>
                      <span className="text-border">/</span>
                      <Link href={effectiveVaultId ? `/vault/${effectiveVaultId}` : '#'} className="text-muted-foreground hover:text-foreground transition-colors">
                        {effectiveVaultName}
                      </Link>
                    </>
                  )}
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
                  <ThemeToggle variant="icon" />

                  <button
                    className="p-2.5 text-muted-foreground hover:bg-muted rounded-xl relative focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 transition-colors"
                    aria-label="Open notifications"
                  >
                    <Bell className="w-5 h-5" />
                    <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 bg-destructive rounded-full ring-2 ring-card"></span>
                  </button>

                  {/* User Menu */}
                  <div className="relative">
                    <button
                      onClick={() => setShowUserMenu(!showUserMenu)}
                      aria-label="Open user menu"
                      className="flex items-center gap-2 p-2.5 text-muted-foreground hover:bg-muted rounded-xl transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                    >
                      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary-400 to-purple-500 flex items-center justify-center text-white text-sm font-medium">
                        {user?.name?.[0] || user?.email?.[0] || 'U'}
                      </div>
                      <ChevronDown className="w-4 h-4 hidden sm:block" />
                    </button>

                    {showUserMenu && (
                      <div className="absolute right-0 mt-2 w-56 bg-card rounded-xl border border-border shadow-lg py-2 animate-fade-in z-50">
                        <div className="px-4 py-2 border-b border-border">
                          <p className="font-medium text-foreground text-sm">{user?.name || 'User'}</p>
                          <p className="text-xs text-muted-foreground truncate">{user?.email || ''}</p>
                        </div>
                        <Link href="/profile" onClick={() => setShowUserMenu(false)} className="flex items-center gap-3 px-4 py-2.5 text-foreground hover:bg-muted transition-colors text-sm">
                          <User className="w-4 h-4" />
                          Profile
                        </Link>
                        <Link href="/settings" onClick={() => setShowUserMenu(false)} className="flex items-center gap-3 px-4 py-2.5 text-foreground hover:bg-muted transition-colors text-sm">
                          <Settings className="w-4 h-4" />
                          Settings
                        </Link>
                        <div className="border-t border-border my-2" />
                        <button onClick={handleLogout} className="w-full flex items-center gap-3 px-4 py-2.5 text-destructive hover:bg-destructive/10 transition-colors text-sm text-left">
                          <LogOut className="w-4 h-4" />
                          Sign Out
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Mobile Menu Button */}
                  <button
                    onClick={() => setShowMobileMenu(!showMobileMenu)}
                    aria-label={showMobileMenu ? 'Close navigation menu' : 'Open navigation menu'}
                    className="md:hidden p-2.5 text-muted-foreground hover:bg-muted rounded-xl transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
                  >
                    {showMobileMenu ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
                  </button>
                </div>
              </div>
            </div>

            {/* Mobile Menu */}
            {showMobileMenu && (
              <div className="md:hidden border-t border-border bg-card">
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

          {/* Page Header with Breadcrumbs */}
          {(title || effectiveBreadcrumbs || showBackButton) && (
            <div className="bg-card border-b border-border">
              <div className={`${fullWidth ? 'w-full' : 'max-w-7xl mx-auto'} px-4 sm:px-6 lg:px-8 py-6`}>
                {/* Breadcrumbs */}
                {effectiveBreadcrumbs && effectiveBreadcrumbs.length > 0 && (
                  <nav className="flex items-center gap-2 text-sm text-muted-foreground mb-3">
                    <Link href="/dashboard" className="hover:text-foreground transition-colors">
                      Home
                    </Link>
                    {effectiveBreadcrumbs.map((crumb, index) => (
                      <React.Fragment key={index}>
                        <span className="text-border">/</span>
                        {crumb.href ? (
                          <Link href={crumb.href} className="hover:text-foreground transition-colors">
                            {crumb.label}
                          </Link>
                        ) : (
                          <span className="text-foreground font-medium">{crumb.label}</span>
                        )}
                      </React.Fragment>
                    ))}
                  </nav>
                )}

                <div className="flex items-center justify-between">
                  <div>
                    {showBackButton && (
                      <button
                        onClick={() => router.push(backHref)}
                        className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-2 transition-colors"
                      >
                        <ArrowLeft className="w-4 h-4" />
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
        </>
      )}

      {/* Main Content */}
      <main className={`${fullWidth ? 'w-full' : 'max-w-7xl mx-auto'} px-4 sm:px-6 lg:px-8 py-8 flex-1`}>
        {showSidebar ? (
          <div className="flex gap-8">
            <div className="flex-1 min-w-0">{children}</div>
            <aside className="w-80 hidden lg:block">{sidebarContent}</aside>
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

// Mobile Navigation Link
function MobileNavLink({ href, isActive, icon, children }: { href: string; isActive: boolean; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 ${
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

