import { cn } from "@/lib/utils";

/**
 * Abstract torso silhouette. Widths and length change per fit so the
 * difference between a slim and an oversized cut is visible at a glance.
 */
const SHAPES: Record<
  string,
  { shoulder: number; chest: number; waist: number; hem: number; length: number }
> = {
  skinny: { shoulder: 34, chest: 31, waist: 27, hem: 26, length: 92 },
  slim: { shoulder: 38, chest: 36, waist: 32, hem: 31, length: 96 },
  athletic: { shoulder: 47, chest: 45, waist: 31, hem: 33, length: 97 },
  regular: { shoulder: 42, chest: 40, waist: 37, hem: 38, length: 100 },
  straight: { shoulder: 43, chest: 41, waist: 40, hem: 41, length: 100 },
  relaxed: { shoulder: 48, chest: 47, waist: 45, hem: 46, length: 103 },
  boxy: { shoulder: 53, chest: 53, waist: 53, hem: 53, length: 84 },
  oversized: { shoulder: 57, chest: 56, waist: 54, hem: 55, length: 112 },
};

export function FitSilhouette({
  fit,
  className,
  muted = false,
}: {
  fit: string;
  className?: string;
  muted?: boolean;
}) {
  const shape = SHAPES[fit] ?? SHAPES.regular;
  const cx = 70;
  const top = 40;
  const waistY = top + shape.length * 0.48;
  const hemY = top + shape.length * 0.92;

  const s = shape.shoulder;
  const c = shape.chest;
  const w = shape.waist;
  const h = shape.hem;

  const path = [
    `M ${cx - s / 2} ${top + 4}`,
    `C ${cx - s / 2 - 2} ${top + 16}, ${cx - c / 2} ${waistY - 12}, ${cx - w / 2} ${waistY}`,
    `L ${cx - h / 2} ${hemY}`,
    `Q ${cx} ${hemY + 4} ${cx + h / 2} ${hemY}`,
    `L ${cx + w / 2} ${waistY}`,
    `C ${cx + c / 2} ${waistY - 12}, ${cx + s / 2 + 2} ${top + 16}, ${cx + s / 2} ${top + 4}`,
    `Q ${cx + s / 2 - 5} ${top - 2} ${cx + 9} ${top - 4}`,
    `Q ${cx} ${top + 3} ${cx - 9} ${top - 4}`,
    `Q ${cx - s / 2 + 5} ${top - 2} ${cx - s / 2} ${top + 4}`,
    "Z",
  ].join(" ");

  return (
    <svg
      viewBox="0 0 140 160"
      role="img"
      aria-label={`${fit} silhouette`}
      className={cn("h-full w-full", className)}
    >
      <path
        d={path}
        className={cn(
          "transition-colors",
          muted ? "fill-muted stroke-border" : "fill-foreground/[0.07] stroke-foreground/35",
        )}
        strokeWidth={1.4}
        strokeLinejoin="round"
      />
    </svg>
  );
}
