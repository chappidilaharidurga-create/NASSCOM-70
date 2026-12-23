import React, { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  BarChart3,
  FileText,
  History,
  Image,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Shield,
  ShieldCheck,
  UserCircle2,
  Video,
  X,
} from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analyze/text', label: 'Text Analysis', icon: FileText },
  { to: '/analyze/image', label: 'Image Analysis', icon: Image },
  { to: '/analyze/video', label: 'Video Analysis', icon: Video },
  { to: '/analyze/audio', label: 'Audio Analysis', icon: Mic },
  { to: '/history', label: 'History', icon: History },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/profile', label: 'Profile', icon: UserCircle2 },
];

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);

  const items = user?.role === 'admin'
    ? [...NAV_ITEMS, { to: '/admin', label: 'Admin', icon: Shield }]
    : NAV_ITEMS;

  const currentTitle =
    items.find((i) => location.pathname.startsWith(i.to))?.label ||
    (location.pathname.startsWith('/results/') ? 'Analysis Report' : 'TRUTHGUARD AI');

  const handleLogout = async () => {
    await logout();
    showToast('Signed out successfully.', 'info');
    navigate('/login');
  };

  const renderSidebarLinks = (onNavigate?: () => void) => (
    <nav className="flex flex-1 flex-col gap-1 px-3 py-4" aria-label="Primary navigation">
      {items.map((item) => {
        const Icon = item.icon;
        const active = location.pathname === item.to || location.pathname.startsWith(`${item.to}/`);
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            className={`relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
              active ? 'text-neon' : 'text-muted hover:bg-elevated hover:text-ink'
            }`}
          >
            {active && (
              <motion.span
                layoutId="sidebar-active-indicator"
                className="absolute inset-0 rounded-xl border border-neon/25 bg-neon/10"
                transition={{ type: 'spring', stiffness: 420, damping: 32 }}
              />
            )}
            <Icon className="relative z-10 h-4 w-4 shrink-0" />
            <span className="relative z-10">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-void text-ink">
      {/* Desktop Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-charcoal bg-surface lg:flex">
        <div className="flex h-16 items-center gap-2.5 border-b border-charcoal px-5">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-neon/40 bg-neon/10 text-neon">
              <ShieldCheck className="h-5 w-5" />
            </span>
            <div className="leading-tight">
              <div className="text-sm font-bold tracking-wide text-ink">TRUTHGUARD AI</div>
              <div className="font-mono text-[10px] text-muted">VERIFY · AUDIT · REPORT</div>
            </div>
          </Link>
        </div>
        {renderSidebarLinks()}
        <div className="border-t border-charcoal p-3">
          <div className="mb-2 rounded-xl border border-charcoal bg-elevated px-3 py-2">
            <div className="truncate text-xs font-medium text-ink">{user?.full_name}</div>
            <div className="truncate font-mono text-[10px] text-muted">{user?.role.toUpperCase()}</div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-muted transition hover:bg-elevated hover:text-[#FF5D6C]"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{ type: 'tween', duration: 0.22 }}
              className="fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-charcoal bg-surface lg:hidden"
            >
              <div className="flex h-16 items-center justify-between border-b border-charcoal px-4">
                <span className="text-sm font-bold tracking-wide text-neon">TRUTHGUARD AI</span>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="text-muted hover:text-ink"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              {renderSidebarLinks(() => setMobileOpen(false))}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-charcoal bg-void/85 px-4 backdrop-blur-md lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg border border-charcoal bg-surface p-2 text-muted hover:text-ink lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <p className="font-mono text-[10px] uppercase tracking-widest text-muted">
                Workspace / {currentTitle}
              </p>
              <h1 className="text-base font-semibold text-ink">{currentTitle}</h1>
            </div>
          </div>
          <Link
            to="/profile"
            className="flex items-center gap-2 rounded-full border border-charcoal bg-surface px-3 py-1.5 text-xs text-muted transition hover:border-neon/40 hover:text-ink"
          >
            <span className="h-2 w-2 rounded-full bg-neon" />
            <span className="hidden sm:inline">{user?.email}</span>
          </Link>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
};
