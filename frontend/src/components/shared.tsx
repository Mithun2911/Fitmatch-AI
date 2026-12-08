import type { VariantProps } from "class-variance-authority";
import { ArrowRight, Info, Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Button, buttonVariants } from "@/components/ui/button";
import { Badge, Progress } from "@/components/ui/feedback";
import { cn } from "@/lib/utils";

export function ButtonLink({
  to,
  children,
  className,
  variant,
  size,
  onClick,
}: {
  to: string;
  children: ReactNode;
  className?: string;
  onClick?: () => void;
} & VariantProps<typeof buttonVariants>) {
  return (
    <Link to={to} onClick={onClick} className={cn(buttonVariants({ variant, size }), className)}>
      {children}
    </Link>
  );
}

export function Logo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <svg viewBox="0 0 32 32" aria-hidden className="h-8 w-8 shrink-0">
        <rect width="32" height="32" rx="9" className="fill-foreground" />
        <path
          d="M11 8.5 14.5 7c1 .9 2 1.3 3 1.3S19.5 7.9 20.5 7L24 8.5l2.6 4.8-3 1.7-1-1.4V25H9.4V13.6l-1 1.4-3-1.7L8 8.5Z"
          fill="none"
          stroke="white"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
      </svg>
      {!compact && (
        <span className="text-[15px] font-semibold tracking-tight">
          FitMatch<span className="ml-1 text-[11px] font-medium uppercase tracking-[0.16em] text-muted-foreground">AI</span>
        </span>
      )}
    </span>
  );
}

export function PageHeader({
  title,
  description,
  actions,
  eyebrow,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  eyebrow?: string;
}) {
  return (
    <div className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div className="space-y-1.5">
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">{title}</h1>
        {description && (
          <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground">{description}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function StatCard({
  label,
  value,
  hint,
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  icon?: ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-border bg-card p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-[12px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
          {label}
        </p>
        {icon && <span className="text-muted-foreground">{icon}</span>}
      </div>
      <p className="mt-3 text-2xl font-semibold tracking-tight tabular-nums">{value}</p>
      {hint && <p className="mt-1 text-[12px] text-muted-foreground">{hint}</p>}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  actionTo,
  actionOnClick,
  icon,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
  actionOnClick?: () => void;
  icon?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-border bg-muted/25 px-6 py-12 text-center">
      {icon && (
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-background text-muted-foreground">
          {icon}
        </div>
      )}
      <div className="space-y-1">
        <p className="text-sm font-semibold">{title}</p>
        <p className="mx-auto max-w-sm text-[13px] leading-relaxed text-muted-foreground">
          {description}
        </p>
      </div>
      {actionLabel && actionTo && (
        <ButtonLink to={actionTo} size="sm" className="mt-1">
          {actionLabel}
          <ArrowRight className="h-3.5 w-3.5" />
        </ButtonLink>
      )}
      {actionLabel && actionOnClick && (
        <Button size="sm" className="mt-1" onClick={actionOnClick}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function LoadingBlock({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 rounded-2xl border border-border bg-card py-14 text-sm text-muted-foreground">
      <Loader2 aria-hidden className="h-4 w-4 animate-spin" />
      {label}…
    </div>
  );
}

export function DataQualityBadge({ quality }: { quality?: string | null }) {
  if (quality === "verified") {
    return <Badge variant="success">Verified source</Badge>;
  }
  if (quality === "unavailable") {
    return <Badge variant="danger">Data unavailable</Badge>;
  }
  if (quality === "mixed") {
    return <Badge variant="warning">Mixed data</Badge>;
  }
  return <Badge variant="warning">Sample data</Badge>;
}

export function ConfidenceMeter({
  value,
  label,
  size = "md",
}: {
  value: number;
  label?: string;
  size?: "sm" | "md";
}) {
  const dimension = size === "sm" ? 56 : 76;
  const stroke = size === "sm" ? 5 : 6;
  const radius = (dimension - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.max(0, Math.min(100, value)) / 100) * circumference;

  return (
    <div className="flex items-center gap-3">
      <div className="relative" style={{ width: dimension, height: dimension }}>
        <svg width={dimension} height={dimension} className="-rotate-90">
          <circle
            cx={dimension / 2}
            cy={dimension / 2}
            r={radius}
            fill="none"
            strokeWidth={stroke}
            className="stroke-muted"
          />
          <circle
            cx={dimension / 2}
            cy={dimension / 2}
            r={radius}
            fill="none"
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="stroke-foreground transition-[stroke-dashoffset] duration-700 ease-out"
          />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center text-[13px] font-semibold tabular-nums">
          {Math.round(value)}%
        </span>
      </div>
      {label && <span className="text-[12px] leading-tight text-muted-foreground">{label}</span>}
    </div>
  );
}

export function DataNote({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 rounded-xl bg-muted/60 px-3.5 py-3 text-[12px] leading-relaxed text-muted-foreground">
      <Info aria-hidden className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <div>{children}</div>
    </div>
  );
}

export function CompletionBar({ percent }: { percent: number }) {
  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between">
        <span className="text-[12px] font-medium text-muted-foreground">Profile completion</span>
        <span className="text-[13px] font-semibold tabular-nums">{percent}%</span>
      </div>
      <Progress value={percent} label="Profile completion" />
    </div>
  );
}

export function FitScoreBar({ score }: { score: number }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
      <div
        className="h-full rounded-full bg-foreground transition-[width] duration-500"
        style={{ width: `${Math.round(score * 100)}%` }}
      />
    </div>
  );
}
