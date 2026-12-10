import { useEffect, useState } from "react";
import { ArrowRight, Lock, Ruler } from "lucide-react";

import { DataNote, DataQualityBadge } from "@/components/shared";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { api, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Brand, Category, QuickFitResponse } from "@/types";

type Unit = "in" | "cm";

const LIMITS: Record<Unit, { min: number; max: number; step: number; example: string }> = {
  in: { min: 20, max: 80, step: 0.5, example: "40" },
  cm: { min: 50, max: 200, step: 0.5, example: "101.5" },
};

function convert(value: string, from: Unit, to: Unit): string {
  const number = Number(value);
  if (!value.trim() || Number.isNaN(number)) return value;
  if (from === to) return value;
  const converted = to === "cm" ? number * 2.54 : number / 2.54;
  return String(Number(converted.toFixed(1)));
}

export function QuickFitCheck({ compact = false }: { compact?: boolean }) {
  const [brands, setBrands] = useState<Brand[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [unit, setUnit] = useState<Unit>("in");
  const [chest, setChest] = useState("");
  const [waist, setWaist] = useState("");
  const [brandSlug, setBrandSlug] = useState("");
  const [categorySlug, setCategorySlug] = useState("t-shirts");
  const [result, setResult] = useState<QuickFitResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.get<Brand[]>("/brands"), api.get<Category[]>("/categories")])
      .then(([brandList, categoryList]) => {
        if (!active) return;
        setBrands(brandList);
        setCategories(categoryList);
        setBrandSlug((current) => {
          if (current) return current;
          // Lead with H&M: it is the example most people can check against a
          // garment they already own.
          return brandList.find((brand) => brand.slug === "hm")?.slug ?? brandList[0]?.slug ?? "";
        });
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  const switchUnit = (next: Unit) => {
    if (next === unit) return;
    setChest((value) => convert(value, unit, next));
    setWaist((value) => convert(value, unit, next));
    setUnit(next);
    setResult(null);
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setResult(null);
    const chestValue = Number(chest);
    if (!chest.trim() || Number.isNaN(chestValue)) {
      setError(`Enter your chest in ${unit === "in" ? "inches" : "centimetres"}, for example ${LIMITS[unit].example}.`);
      return;
    }
    if (!brandSlug) {
      setError("Choose a brand to check against.");
      return;
    }
    setLoading(true);
    try {
      const response = await api.post<QuickFitResponse>("/quick-fit", {
        chest: chestValue,
        waist: waist.trim() ? Number(waist) : null,
        unit,
        brand_slug: brandSlug,
        category_slug: categorySlug,
      });
      setResult(response);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className={cn(
        "rounded-3xl border border-border bg-card p-5 shadow-sm sm:p-6",
        compact ? "" : "sm:p-7",
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <p className="eyebrow">Free size check</p>
          <h2 className="text-[17px] font-semibold tracking-tight sm:text-lg">
            Your chest, your waist, one brand.
          </h2>
        </div>
        <Badge variant="outline" className="gap-1.5">
          <Lock className="h-3 w-3" aria-hidden /> No sign-up
        </Badge>
      </div>

      <form className="mt-5 space-y-4" onSubmit={submit}>
        <div className="flex items-center justify-between gap-3">
          <span className="text-[12px] font-medium text-muted-foreground">Measured in</span>
          <div className="inline-flex rounded-full border border-border p-0.5" role="group" aria-label="Unit">
            {(["in", "cm"] as Unit[]).map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={unit === option}
                onClick={() => switchUnit(option)}
                className={cn(
                  "rounded-full px-3 py-1 text-[12px] font-medium transition-colors",
                  unit === option
                    ? "bg-foreground text-background"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {option === "in" ? "Inches" : "Centimetres"}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Chest" htmlFor="quick-chest" hint="Around the fullest part, tape level.">
            <div className="relative">
              <Input
                id="quick-chest"
                inputMode="decimal"
                type="number"
                step={LIMITS[unit].step}
                min={LIMITS[unit].min}
                max={LIMITS[unit].max}
                placeholder={LIMITS[unit].example}
                value={chest}
                onChange={(event) => {
                  setChest(event.target.value);
                  setResult(null);
                }}
                className="pr-10"
              />
              <span className="pointer-events-none absolute right-3.5 top-1/2 -translate-y-1/2 text-[12px] text-muted-foreground">
                {unit}
              </span>
            </div>
          </Field>

          <Field label="Waist" htmlFor="quick-waist" optional hint="Used as a cross-check.">
            <div className="relative">
              <Input
                id="quick-waist"
                inputMode="decimal"
                type="number"
                step={LIMITS[unit].step}
                min={LIMITS[unit].min}
                max={LIMITS[unit].max}
                placeholder={unit === "in" ? "34" : "86"}
                value={waist}
                onChange={(event) => {
                  setWaist(event.target.value);
                  setResult(null);
                }}
                className="pr-10"
              />
              <span className="pointer-events-none absolute right-3.5 top-1/2 -translate-y-1/2 text-[12px] text-muted-foreground">
                {unit}
              </span>
            </div>
          </Field>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Brand" htmlFor="quick-brand">
            <Select
              id="quick-brand"
              value={brandSlug}
              onChange={(event) => {
                setBrandSlug(event.target.value);
                setResult(null);
              }}
            >
              {brands.length === 0 && <option value="">Loading brands…</option>}
              {brands.map((brand) => (
                <option key={brand.slug} value={brand.slug}>
                  {brand.name}
                </option>
              ))}
            </Select>
          </Field>

          <Field label="Type of top" htmlFor="quick-category">
            <Select
              id="quick-category"
              value={categorySlug}
              onChange={(event) => {
                setCategorySlug(event.target.value);
                setResult(null);
              }}
            >
              {categories.map((category) => (
                <option key={category.slug} value={category.slug}>
                  {category.name}
                </option>
              ))}
            </Select>
          </Field>
        </div>

        <Button type="submit" className="w-full" size="lg" disabled={loading || !brandSlug}>
          {loading ? <Spinner /> : <Ruler className="h-4 w-4" />}
          {loading ? "Checking the chart…" : "Get my size"}
          {!loading && <ArrowRight className="h-4 w-4" />}
        </Button>

        <p className="text-center text-[11px] leading-relaxed text-muted-foreground">
          No account, no email, no profile. Your numbers are used for this answer and
          nothing is stored.
        </p>
      </form>

      {error && (
        <div className="mt-4">
          <Alert variant="error">{error}</Alert>
        </div>
      )}

      <div aria-live="polite">
        {result && (
          <div className="mt-5 animate-scale-in border-t border-border pt-5">
            {result.matched && result.best ? (
              <MatchedAnswer result={result} />
            ) : (
              <NoAnswer result={result} />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function MatchedAnswer({ result }: { result: QuickFitResponse }) {
  const best = result.best!;
  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-muted-foreground">
          {result.brand.name} · {result.category.name}
        </p>
        <p className="text-[21px] font-semibold leading-tight tracking-tight sm:text-[24px]">
          {result.headline}
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="muted">{best.size}</Badge>
        <Badge variant="muted">{best.fit_label}</Badge>
        <Badge variant={best.within_band ? "success" : "warning"}>
          {best.within_band ? "Inside the band" : "Close call"}
        </Badge>
        <DataQualityBadge quality={best.data_quality} />
      </div>

      <ul className="space-y-2">
        {(result.reasons ?? []).map((line, index) => (
          <li
            key={index}
            className="flex gap-2.5 text-[12.5px] leading-relaxed text-muted-foreground"
          >
            <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-foreground/40" aria-hidden />
            {line}
          </li>
        ))}
      </ul>

      {result.close_call ? (
        <Alert variant="warning">
          <p className="font-medium">Close call</p>
          <p>{result.close_call.note}</p>
        </Alert>
      ) : (
        <p className="text-[11.5px] leading-relaxed text-muted-foreground">
          {result.inputs_note}
        </p>
      )}

      {result.other_fits.length > 0 && (
        <div className="space-y-2">
          <p className="text-[12px] font-medium">The same brand's other cuts</p>
          <div className="grid gap-2 sm:grid-cols-2">
            {result.other_fits.map((entry) => (
              <div
                key={entry.fit}
                className={cn(
                  "rounded-xl border p-3",
                  entry.recommended ? "border-foreground/30 bg-muted/40" : "border-border",
                )}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-[12.5px] font-semibold">{entry.fit_label}</span>
                  <span className="text-[13px] font-semibold tabular-nums">
                    {entry.matched ? entry.size : "no match"}
                  </span>
                </div>
                <p className="mt-1 text-[11.5px] leading-relaxed text-muted-foreground">
                  {entry.matched
                    ? `${entry.garment_chest} chest · ${entry.room} of room`
                    : entry.note ?? "No size on file sits close to your chest."}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2">
        <DataNote>
          Based on {result.brand.name}'s stored size-chart row for {best.fit_label} size{" "}
          {best.size} (row #{best.chart_row_id}), which measures {best.garment_chest} around the
          chest. Confidence {best.confidence}% — {result.basis.data_quality === "verified"
            ? "verified source data."
            : "sample data, not an official brand chart."}
        </DataNote>
        <p className="text-[11px] leading-relaxed text-muted-foreground">{result.disclaimer}</p>
      </div>
    </div>
  );
}

function NoAnswer({ result }: { result: QuickFitResponse }) {
  return (
    <div className="space-y-3">
      <Alert variant="warning">
        <p className="font-medium">No size on file fits</p>
        <p>{result.message}</p>
      </Alert>
      {result.nearest && (
        <p className="text-[11.5px] leading-relaxed text-muted-foreground">
          Nearest row: {result.nearest.fit_label} size {result.nearest.size} at{" "}
          {result.nearest.garment_chest} around the chest (chart row #
          {result.nearest.chart_row_id}).
        </p>
      )}
      <p className="text-[11px] leading-relaxed text-muted-foreground">{result.disclaimer}</p>
    </div>
  );
}
