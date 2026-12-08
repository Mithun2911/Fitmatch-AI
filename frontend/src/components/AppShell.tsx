import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BookOpen,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  Ruler,
  ShieldCheck,
  Shirt,
  UserRound,
  X,
} from "lucide-react";

import { Logo } from "@/components/shared";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { cn, initials } from "@/lib/utils";

const NAV = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/find-my-size", label: "Find my size", icon: Shirt },
  { to: "/app/compare", label: "Compare brands", icon: GitCompare },
  { to: "/app/measurements", label: "My measurements", icon: Ruler },
  { to: "/app/fit-guide", label: "Fit guide", icon: BookOpen },
  { to: "/app/profile", label: "Profile", icon: UserRound },
];

export function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const navItems = user?.is_admin
    ? [...NAV, { to: "/app/admin", label: "Admin", icon: ShieldCheck }]
    : NAV;

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  const sidebar = (
    <div className="flex h-full flex-col gap-6 p-4">
      <NavLink to="/" className="px-2 pt-1" onClick={() => setOpen(false)}>
        <Logo />
      </NavLink>

      <nav className="flex-1 space-y-1" aria-label="Workspace">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-[13px] font-medium transition-colors",
                isActive
                  ? "bg-foreground text-background"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground",
              )
            }
          >
            <item.icon className="h-4 w-4" aria-hidden />
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="space-y-3 border-t border-border pt-4">
        <div className="flex items-center gap-2.5 px-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-muted text-[12px] font-semibold">
            {user ? initials(user.name) : "?"}
          </span>
          <div className="min-w-0">
            <p className="truncate text-[13px] font-medium">{user?.name}</p>
            <p className="truncate text-[11px] text-muted-foreground">{user?.email}</p>
          </div>
        </div>
        <Button variant="ghost" size="sm" className="w-full justify-start gap-2" onClick={handleLogout}>
          <LogOut className="h-4 w-4" aria-hidden />
          Sign out
        </Button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-muted/25">
      <div className="mx-auto flex w-full max-w-[1400px]">
        <aside className="sticky top-0 hidden h-screen w-[248px] shrink-0 border-r border-border bg-background lg:block">
          {sidebar}
        </aside>

        <div className="min-w-0 flex-1 bg-background">
          <div className="flex h-14 items-center justify-between border-b border-border px-4 lg:hidden">
            <button
              type="button"
              aria-label="Open navigation"
              onClick={() => setOpen(true)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-border"
            >
              <Menu className="h-4 w-4" />
            </button>
            <Logo compact />
            <span className="w-10" aria-hidden />
          </div>

          <main className="mx-auto w-full max-w-5xl px-4 py-7 sm:px-6 lg:px-10 lg:py-10">
            <Outlet />
          </main>
        </div>
      </div>

      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-foreground/30 backdrop-blur-sm"
            onClick={() => setOpen(false)}
          />
          <div className="absolute inset-y-0 left-0 w-[272px] animate-slide-up bg-background shadow-2xl">
            <button
              type="button"
              aria-label="Close navigation"
              onClick={() => setOpen(false)}
              className="absolute right-3 top-3 inline-flex h-8 w-8 items-center justify-center rounded-full hover:bg-accent"
            >
              <X className="h-4 w-4" />
            </button>
            {sidebar}
          </div>
        </div>
      )}
    </div>
  );
}
