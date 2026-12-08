import { cva, type VariantProps } from "class-variance-authority";
import { AlertCircle, CheckCircle2, Info, Loader2 } from "lucide-react";
import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide",
  {
    variants: {
      variant: {
        default: "border-transparent bg-primary text-primary-foreground",
        muted: "border-transparent bg-muted text-muted-foreground",
        outline: "border-border text-foreground",
        success: "border-transparent bg-success/10 text-success",
        warning: "border-[hsl(38_92%_45%/0.25)] bg-[hsl(38_92%_50%/0.1)] text-[hsl(32_80%_32%)]",
        danger: "border-transparent bg-destructive/10 text-destructive",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export function Progress({
  value,
  className,
  label,
}: {
  value: number;
  className?: string;
  label?: string;
}) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div
      className={cn("h-1.5 w-full overflow-hidden rounded-full bg-muted", className)}
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(clamped)}
      aria-label={label ?? "Progress"}
    >
      <div
        className="h-full rounded-full bg-primary transition-[width] duration-500 ease-out"
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-lg bg-muted", className)} />;
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 aria-hidden className={cn("h-4 w-4 animate-spin", className)} />;
}

type AlertVariant = "info" | "error" | "success" | "warning";

const alertStyles: Record<AlertVariant, { wrapper: string; icon: ReactNode }> = {
  info: {
    wrapper: "border-border bg-muted/50 text-foreground",
    icon: <Info aria-hidden className="h-4 w-4 shrink-0 text-muted-foreground" />,
  },
  error: {
    wrapper: "border-destructive/25 bg-destructive/5 text-destructive",
    icon: <AlertCircle aria-hidden className="h-4 w-4 shrink-0" />,
  },
  success: {
    wrapper: "border-success/25 bg-success/5 text-[hsl(152_55%_26%)]",
    icon: <CheckCircle2 aria-hidden className="h-4 w-4 shrink-0" />,
  },
  warning: {
    wrapper: "border-[hsl(38_92%_45%/0.3)] bg-[hsl(38_92%_50%/0.08)] text-[hsl(32_80%_30%)]",
    icon: <AlertCircle aria-hidden className="h-4 w-4 shrink-0" />,
  },
};

export function Alert({
  variant = "info",
  children,
  className,
}: {
  variant?: AlertVariant;
  children: ReactNode;
  className?: string;
}) {
  const styles = alertStyles[variant];
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={cn(
        "flex items-start gap-2.5 rounded-xl border px-3.5 py-3 text-[13px] leading-relaxed",
        styles.wrapper,
        className,
      )}
    >
      {styles.icon}
      <div className="space-y-1">{children}</div>
    </div>
  );
}
