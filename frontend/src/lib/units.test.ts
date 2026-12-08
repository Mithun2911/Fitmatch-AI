import { describe, expect, it } from "vitest";

import {
  CM_PER_INCH,
  formatDelta,
  formatMeasurement,
  formatValue,
  fromUnit,
  toUnit,
} from "./units";

describe("unit conversion", () => {
  it("converts centimetres to inches using 2.54", () => {
    expect(CM_PER_INCH).toBe(2.54);
    expect(toUnit(96.52, "in")).toBeCloseTo(38, 2);
    expect(toUnit(96.52, "cm")).toBe(96.52);
  });

  it("converts inches back to centimetres", () => {
    expect(fromUnit(38, "in")).toBeCloseTo(96.52, 2);
    expect(fromUnit(96.52, "cm")).toBe(96.52);
  });

  it("passes through null and undefined", () => {
    expect(toUnit(null, "in")).toBeNull();
    expect(toUnit(undefined, "cm")).toBeNull();
    expect(fromUnit(null, "in")).toBeNull();
  });

  it("round-trips without drift beyond display precision", () => {
    for (const value of [40, 43.2, 61, 96.52, 112.5]) {
      expect(toUnit(fromUnit(value, "in"), "in")).toBeCloseTo(value, 6);
    }
  });
});

describe("formatting", () => {
  it("formats a stored centimetre value in the chosen unit", () => {
    expect(formatMeasurement(96.52, "in")).toBe("38 in");
    expect(formatMeasurement(96.52, "cm")).toBe("96.5 cm");
    expect(formatMeasurement(null, "in")).toBe("—");
  });

  it("formats differences with an explicit sign", () => {
    expect(formatDelta(7.62, "in")).toBe("+3 in");
    expect(formatDelta(-2.54, "cm")).toBe("-2.5 cm");
    expect(formatDelta(0, "cm")).toBe("0 cm");
  });

  it("formats an already-converted value without converting twice", () => {
    expect(formatValue(38, "in")).toBe("38 in");
    expect(formatValue(96.5, "cm")).toBe("96.5 cm");
    expect(formatValue(null, "cm")).toBe("—");
  });
});
