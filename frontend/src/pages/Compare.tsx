import { useEffect, useState } from "react";
import { Check, GitCompare, Info, Minus, Trophy } from "lucide-react";

import { DataQualityBadge, EmptyState, PageHeader } from "@/components/shared";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { api, errorMessage } from "@/lib/api";
import { formatDelta, formatMeasurement } from "@/lib/units";
import type { Brand, Category, CompareResponse, FitGuideResponse, Measurements } from "@/types";

const MAX_BRANDS = 8;

export default function Compare() {
  const [brands, setBrands] = useState<Brand[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [fits, setFits] = useState<FitGuideResponse["fits"]>([]);
  const [measurements, setMeasurements] = useState<Measurements | null>(null);

  const [selected, setSelected] = useState<number[]>([]);
  const [categorySlug, setCategorySlug] = useState("");
  const [preferredFit, setPreferredFit] = useState("regular");
  const [currentBrandId, setCurrentBrandId] = useState<number | "">("");
  const [currentSize, setCurrentSize] = useState("");

  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<Brand[]>("/brands"),
      api.get<Category[]>("/categories"),
      api.get<FitGuideResponse>("/fit-guide"),
      api.get<Measurements>("/measurements"),
      api.get<{ preferred_fit: string }>("/users/me/fit-preference"),
    ])
      .then(([brandList, categoryList, guide, measurementData, preference]) => {
        if (!active) return;
        setBrands(brandList);
        setCategories(categoryList);
        setFits(guide.fits);
        setMeasurements(measurementData);
        setPreferredFit(preference.preferred_fit);
        setCategorySlug(categoryList[0]?.slug ?? "");
        setSelected(brandList.slice(0, 3).map((brand) => brand.id));
      })
      .catch((caught) => active && setError(errorMessage(caught)));
    return () => {
      active = false;
    };
  }, []);

  const unit = measurements?.unit ?? "in";

  const toggleBrand = (id: number) => {
    setResult(null);
    setSelected((current) => {
      if (current.includes(id)) return current.filter((item) => item !== id);
      if (current.length >= MAX_BRANDS) return current;
      return [...current, id];
    });
  };

  const run = async () => {
    if (selected.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const response = await api.post<CompareResponse>("/compare", {
        brand_ids: selected,
        category_slug: categorySlug,
        preferred_fit: preferredFit,
        current_brand_id: currentBrandId || null,
        current_size: currentSize || null,
      });
      setResult(response);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Compare my size"
        title="One body, many brands"
        description="FitMatch translates your measurements into a size per brand. Labels are never compared with labels — everything goes through the garment measurements."
      />

      {error && <Alert variant="error">{error}</Alert>}

      <section className="space-y-5 rounded-2xl border border-border bg-card p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Clothing category" htmlFor="compare-category">
            <Select
              id="compare-category"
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

          <Field label="Preferred fit" htmlFor="compare-fit">
            <Select
              id="compare-fit"
              value={preferredFit}
              onChange={(event) => {
                setPreferredFit(event.target.value);
                setResult(null);
              }}
            >
              {fits.map((fit) => (
                <option key={fit.key} value={fit.key}>
                  {fit.name}
                </option>
              ))}
            </Select>
          </Field>
        </div>

        <div className="space-y-2">
          <div className="flex items-baseline justify-between">
            <p className="text-[13px] font-medium">Brands to compare</p>
            <p className="text-[11px] text-muted-foreground">
              {selected.length}/{MAX_BRANDS} selected
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {brands.map((brand) => {
              const isSelected = selected.includes(brand.id);
              return (
                <button
                  key={brand.id}
                  type="button"
                  onClick={() => toggleBrand(brand.id)}
                  aria-pressed={isSelected}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-[12px] transition-colors ${
                    isSelected
                      ? "border-foreground bg-foreground text-background"
                      : "border-border text-muted-foreground hover:border-foreground/30 hover:text-foreground"
                  }`}
                >
                  {isSelected && <Check className="h-3 w-3" aria-hidden />}
                  {brand.name}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid gap-4 rounded-xl bg-muted/40 p-4 sm:grid-cols-2">
          <Field
            label="Currently wearing (optional)"
            htmlFor="current-brand"
            hint="Used only to estimate measurements if your profile is empty."
          >
            <Select
              id="current-brand"
              value={currentBrandId}
              onChange={(event) =>
                setCurrentBrandId(event.target.value ? Number(event.target.value) : "")
              }
            >
              <option value="">No current brand</option>
              {brands.map((brand) => (
                <option key={brand.id} value={brand.id}>
                  {brand.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Current size" htmlFor="current-size">
            <Input
              id="current-size"
              value={currentSize}
              onChange={(event) => setCurrentSize(event.target.value.toUpperCase())}
              placeholder="M"
              maxLength={8}
            />
          </Field>
        </div>

        <Button onClick={run} disabled={loading || selected.length === 0}>
          {loading ? <Spinner /> : <GitCompare className="h-4 w-4" />}
          {loading ? "Comparing…" : `Compare ${selected.length} brand${selected.length === 1 ? "" : "s"}`}
        </Button>
      </section>

      {!result && !loading && (
        <EmptyState
          icon={<GitCompare className="h-5 w-5" />}
          title="Nothing to compare yet"
          description="Pick your category, the fits you like, and two or more brands. FitMatch will compute a size for each."
        />
      )}

      {result && (
        <div className="animate-fade-in space-y-5">
          {result.measurements_estimated && (
            <Alert variant="warning">
              <p className="font-medium">Your measurements were estimated from a size you wear.</p>
              <p>
                We inverted {result.current?.brand_name} size {result.current?.size} to estimate
                your body. Add real measurements for a sharper comparison.
              </p>
            </Alert>
          )}

          {!result.data_available && (
            <Alert variant="warning">{result.message ?? "No comparison data available."}</Alert>
          )}

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-border bg-card p-4">
              <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">Chest</p>
              <p className="mt-1 text-[15px] font-medium tabular-nums">
                {formatMeasurement(result.body.chest_cm, unit)}
              </p>
            </div>
            <div className="rounded-2xl border border-border bg-card p-4">
              <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">Shoulder</p>
              <p className="mt-1 text-[15px] font-medium tabular-nums">
                {formatMeasurement(result.body.shoulder_cm, unit)}
              </p>
            </div>
            <div className="rounded-2xl border border-border bg-card p-4">
              <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
                Preferred fit
              </p>
              <p className="mt-1 text-[15px] font-medium">{result.preferred_fit_label}</p>
            </div>
          </div>

          <div className="overflow-hidden rounded-2xl border border-border bg-card">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-6 py-4">
              <div>
                <h2 className="text-[15px] font-semibold">
                  {result.category.name} across {result.results.length} brands
                </h2>
                <p className="text-[12px] text-muted-foreground">
                  Score is the weighted measurement match for your preferred fit.
                </p>
              </div>
              {result.best_match_brand_name && (
                <Badge variant="outline" className="gap-1.5">
                  <Trophy className="h-3 w-3" aria-hidden />
                  Best match: {result.best_match_brand_name}
                </Badge>
              )}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[680px] text-left text-[12px]">
                <thead className="bg-muted/50 text-[11px] uppercase tracking-[0.08em] text-muted-foreground">
                  <tr>
                    <th className="px-6 py-3 font-medium">Brand</th>
                    <th className="px-4 py-3 font-medium">Size</th>
                    <th className="px-4 py-3 font-medium">Fit</th>
                    <th className="px-4 py-3 font-medium">Chest ease</th>
                    <th className="px-4 py-3 font-medium">Confidence</th>
                    <th className="px-4 py-3 font-medium">Match</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {result.results.map((entry) => {
                    const isBest = entry.brand_id === result.best_match_brand_id;
                    return (
                      <tr key={entry.brand_id} className={isBest ? "bg-muted/50" : undefined}>
                        <td className="px-6 py-3.5">
                          <div className="flex items-center gap-2">
                            <span className="font-medium">{entry.brand_name}</span>
                            {isBest && <Badge variant="default">Best</Badge>}
                          </div>
                          {!entry.data_available && (
                            <p className="mt-0.5 text-[11px] text-muted-foreground">
                              {entry.message}
                            </p>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-[15px] font-semibold">
                          {entry.recommended_size ?? <Minus className="h-4 w-4 text-muted-foreground" />}
                        </td>
                        <td className="px-4 py-3.5 text-muted-foreground">
                          {entry.recommended_fit_label ?? "—"}
                        </td>
                        <td className="px-4 py-3.5 tabular-nums">
                          {entry.chest_ease_cm === undefined || entry.chest_ease_cm === null
                            ? "—"
                            : formatDelta(entry.chest_ease_cm, unit)}
                        </td>
                        <td className="px-4 py-3.5">
                          {entry.data_available ? (
                            <div className="space-y-1">
                              <span className="tabular-nums">{entry.confidence}%</span>
                              <DataQualityBadge quality={entry.data_quality} />
                            </div>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-4 py-3.5">
                          {entry.data_available ? (
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-16 overflow-hidden rounded-full bg-border">
                                <div
                                  className="h-full rounded-full bg-foreground"
                                  style={{ width: `${entry.score_percent ?? 0}%` }}
                                />
                              </div>
                              <span className="tabular-nums">{entry.score_percent}%</span>
                            </div>
                          ) : (
                            "—"
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {result.results
              .filter((entry) => entry.data_available && entry.reason_short)
              .map((entry) => (
                <div key={entry.brand_id} className="rounded-2xl border border-border bg-card p-4">
                  <p className="text-[12px] font-semibold">{entry.brand_name}</p>
                  <p className="mt-1 text-[12px] leading-relaxed text-muted-foreground">
                    {entry.reason_short}
                  </p>
                </div>
              ))}
          </div>

          <div className="flex items-start gap-2.5 rounded-xl bg-muted/50 px-4 py-3 text-[11px] leading-relaxed text-muted-foreground">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            {result.disclaimer}
          </div>
        </div>
      )}
    </div>
  );
}
