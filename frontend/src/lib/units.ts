export const CM_PER_INCH = 2.54;

export type Unit = "in" | "cm";

export function toUnit(valueCm: number | null | undefined, unit: Unit): number | null {
  if (valueCm === null || valueCm === undefined) return null;
  return unit === "cm" ? valueCm : valueCm / CM_PER_INCH;
}

export function fromUnit(value: number | null | undefined, unit: Unit): number | null {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  return unit === "cm" ? value : value * CM_PER_INCH;
}

export function formatMeasurement(
  valueCm: number | null | undefined,
  unit: Unit,
  digits = 1,
): string {
  const converted = toUnit(valueCm, unit);
  if (converted === null) return "—";
  return `${Number(converted.toFixed(digits))} ${unit === "cm" ? "cm" : "in"}`;
}

export function formatValue(
  value: number | null | undefined,
  unit: Unit,
  digits = 1,
): string {
  if (value === null || value === undefined) return "—";
  return `${Number(value.toFixed(digits))} ${unit === "cm" ? "cm" : "in"}`;
}

export function formatDelta(
  deltaCm: number | null | undefined,
  unit: Unit,
  digits = 1,
): string {
  if (deltaCm === null || deltaCm === undefined) return "—";
  const converted = toUnit(deltaCm, unit) ?? 0;
  const sign = converted > 0 ? "+" : "";
  return `${sign}${Number(converted.toFixed(digits))} ${unit === "cm" ? "cm" : "in"}`;
}

export const MEASUREMENT_FIELDS = [
  {
    key: "chest",
    label: "Chest",
    required: true,
    hint: "Around the fullest part of your chest, tape level and snug but not tight.",
  },
  {
    key: "shoulder",
    label: "Shoulder width",
    required: true,
    hint: "Straight across your back, from the tip of one shoulder bone to the other.",
  },
  {
    key: "waist",
    label: "Waist",
    required: true,
    hint: "Around your natural waist, roughly at the navel, without pulling in.",
  },
  {
    key: "height",
    label: "Height",
    required: true,
    hint: "Standing straight against a wall, without shoes.",
  },
  {
    key: "hip",
    label: "Hip",
    required: false,
    hint: "Around the fullest part of your seat, feet together.",
  },
  {
    key: "neck",
    label: "Neck",
    required: false,
    hint: "Around the base of your neck where a collar sits.",
  },
  {
    key: "sleeve",
    label: "Sleeve length",
    required: false,
    hint: "From the shoulder seam to the wrist bone, arm slightly bent.",
  },
] as const;

export type MeasurementKey = (typeof MEASUREMENT_FIELDS)[number]["key"];
