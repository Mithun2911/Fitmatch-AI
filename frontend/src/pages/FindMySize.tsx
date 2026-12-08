import { useEffect, useMemo, useState } from "react";
import {
  Bookmark,
  BookmarkCheck,
  ChevronDown,
  Info,
  MoveHorizontal,
  Shirt,
  Target,
  ThumbsUp,
} from "lucide-react";

import {
  ButtonLink,
  ConfidenceMeter,
  DataNote,
  DataQualityBadge,
  EmptyState,
  PageHeader,
} from "@/components/shared";
import { Alert, Badge, Skeleton, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Select } from "@/components/ui/form";
import { api, errorMessage } from "@/lib/api";
import { formatDelta, formatMeasurement } from "@/lib/units";
import type {
  Brand,
  Category,
  FitGuideResponse,
  Measurements,
  RecommendationResponse,
  RecommendationResult,
  SizeChartResponse,
} from "@/types";

const VERDICTS = [
  { value: "perfect", label: "Perfect fit" },
  { value: "slightly_tight", label: "Slightly tight" },
  { value: "too_tight", label: "Too tight" },
  { value: "slightly_loose", label: "Slightly loose" },
  { value: "too_loose", label: "Too loose" },
];

export default function FindMySize() {
  const [brands, setBrands] = useState<Brand[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [fits, setFits] = useState<FitGuideResponse["fits"]>([]);
  const [measurements, setMeasurements] = useState<Measurements | null>(null);

  const [brandId, setBrandId] = useState<number | "">("");
  const [categorySlug, setCategorySlug] = useState<string>("");
  const [preferredFit, setPreferredFit] = useState<string>("regular");
  const [fitType, setFitType] = useState<string>("");
  const [chart, setChart] = useState<SizeChartResponse | null>(null);

  const [result, setResult] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [bootError, setBootError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [showChart, setShowChart] = useState(false);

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
        setBrandId(brandList[0]?.id ?? "");
        setCategorySlug(categoryList[0]?.slug ?? "");
      })
      .catch((caught) => active && setBootError(errorMessage(caught)));
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!brandId || !categorySlug) return;
    let active = true;
    setChart(null);
    api
      .get<SizeChartResponse>(
        `/brands/${brandId}/size-charts?category_slug=${encodeURIComponent(categorySlug)}`,
      )
      .then((data) => active && setChart(data))
      .catch(() => active && setChart(null));
    return () => {
      active = false;
    };
  }, [brandId, categorySlug]);

  const unit = measurements?.unit ?? "in";
  const category = useMemo(
    () => categories.find((item) => item.slug === categorySlug),
    [categories, categorySlug],
  );
  const brand = useMemo(() => brands.find((item) => item.id === brandId), [brands, brandId]);
  const coreMissing = useMemo(() => {
    if (!measurements) return [];
    return measurements.missing;
  }, [measurements]);

  const reset = () => {
    setResult(null);
    setError(null);
    setSaved(false);
    setFeedback(null);
  };

  const run = async () => {
    if (!brandId || !categorySlug) return;
    setLoading(true);
    reset();
    try {
      const response = await api.post<RecommendationResponse>("/recommendations", {
        brand_id: brandId,
        category_slug: categorySlug,
        fit_type: fitType || null,
        preferred_fit: preferredFit,
      });
      setResult(response);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  };

  const toggleSave = async () => {
    if (!result?.recommendation_id) return;
    try {
      const response = await api.post<{ saved: boolean }>(
        `/recommendations/${result.recommendation_id}/save`,
      );
      setSaved(response.saved);
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  const sendFeedback = async (verdict: string) => {
    if (!result?.recommendation_id) return;
    try {
      await api.post(`/recommendations/${result.recommendation_id}/feedback`, { verdict });
      setFeedback(verdict);
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Find my size"
        title="One size, computed from the measurements"
        description="Pick a category and brand. FitMatch scores every size row on that brand's chart against your body and your preferred fit."
        actions={
          <ButtonLink to="/app/measurements" variant="outline" size="sm">
            Edit measurements
          </ButtonLink>
        }
      />

      {bootError && <Alert variant="error">{bootError}</Alert>}

      {measurements && coreMissing.length > 0 && (
        <Alert variant="warning">
          <p className="font-medium">Your profile is missing: {coreMissing.join(", ")}.</p>
          <p>
            You can still ask for a size, but the comparison will be weaker and the confidence
            score will show it.{" "}
            <a href="/app/measurements" className="underline underline-offset-2">
              Add them now
            </a>
            .
          </p>
        </Alert>
      )}

      {error && <Alert variant="error">{error}</Alert>}

      <div className="grid gap-5 lg:grid-cols-[1fr_1.35fr]">
        <section className="h-fit space-y-5 rounded-2xl border border-border bg-card p-6">
          <div className="space-y-1">
            <h2 className="text-[15px] font-semibold">Your request</h2>
            <p className="text-[12px] text-muted-foreground">
              The product fit filter is optional — leaving it open lets every fit compete.
            </p>
          </div>

          <Field label="Clothing category" htmlFor="category">
            <Select
              id="category"
              value={categorySlug}
              onChange={(event) => {
                setCategorySlug(event.target.value);
                setFitType("");
                reset();
              }}
            >
              {categories.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </Select>
          </Field>

          <Field label="Brand" htmlFor="brand">
            <Select
              id="brand"
              value={brandId}
              onChange={(event) => {
                setBrandId(Number(event.target.value));
                setFitType("");
                reset();
              }}
            >
              {brands.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </Select>
          </Field>

          <Field
            label="How you want it to fit"
            htmlFor="preferred-fit"
            hint="This sets the ease range your measurements are judged against."
          >
            <Select
              id="preferred-fit"
              value={preferredFit}
              onChange={(event) => {
                setPreferredFit(event.target.value);
                reset();
              }}
            >
              {fits.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.name}
                </option>
              ))}
            </Select>
          </Field>

          <Field
            label="Product fit (optional)"
            htmlFor="fit-type"
            hint="Narrow the comparison to cuts this brand actually sells in this category."
          >
            <Select
              id="fit-type"
              value={fitType}
              onChange={(event) => {
                setFitType(event.target.value);
                reset();
              }}
            >
              <option value="">Any available fit</option>
              {(chart?.groups ?? []).map((group) => (
                <option key={group.fit_type} value={group.fit_type}>
                  {group.fit_label}
                </option>
              ))}
            </Select>
          </Field>

          <Button className="w-full" onClick={run} disabled={loading || !brandId}>
            {loading ? <Spinner /> : <Target className="h-4 w-4" />}
            {loading ? "Computing…" : "Get my size"}
          </Button>

          {chart && !chart.data_available && (
            <Alert variant="info">{chart.message ?? "No measurements stored for this combination."}</Alert>
          )}

          {chart && chart.data_available && (
            <div className="rounded-xl bg-muted/50 p-3.5 text-[12px] leading-relaxed text-muted-foreground">
              <p className="flex items-center gap-1.5 font-medium text-foreground">
                <Shirt className="h-3.5 w-3.5" aria-hidden />
                {chart.groups.length} fit{chart.groups.length === 1 ? "" : "s"} on file
              </p>
              <p className="mt-1">
                {chart.groups
                  .map((group) => `${group.fit_label} (${group.rows.length} sizes)`)
                  .join(", ")}
              </p>
            </div>
          )}
        </section>

        <section className="space-y-5">
          {!result && !loading && (
            <EmptyState
              icon={<Target className="h-5 w-5" />}
              title="No recommendation yet"
              description="Choose a category, brand and fit preference, then press “Get my size”. The engine scores every size row on the chart."
            />
          )}

          {loading && (
            <div className="space-y-4 rounded-2xl border border-border bg-card p-6">
              <Skeleton className="h-6 w-40" />
              <Skeleton className="h-24 w-full" />
              <Skeleton className="h-20 w-full" />
            </div>
          )}

          {result && !result.result.data_available && (
            <Alert variant="warning">
              <p className="font-medium">No measurements available</p>
              <p>{result.result.message}</p>
            </Alert>
          )}

          {result?.result.data_available && (
            <ResultPanel
              payload={result}
              brandName={brand?.name ?? result.brand.name}
              categoryName={category?.name ?? result.category.name}
              unit={unit}
              saved={saved}
              feedback={feedback}
              onToggleSave={toggleSave}
              onFeedback={sendFeedback}
            />
          )}

          {chart && chart.data_available && (
            <div className="rounded-2xl border border-border bg-card">
              <button
                type="button"
                onClick={() => setShowChart((value) => !value)}
                className="flex w-full items-center justify-between px-6 py-4 text-left"
                aria-expanded={showChart}
              >
                <div>
                  <h2 className="text-[14px] font-semibold">Size chart used</h2>
                  <p className="text-[12px] text-muted-foreground">
                    Finished garment measurements in centimetres
                  </p>
                </div>
                <ChevronDown
                  className={`h-4 w-4 text-muted-foreground transition-transform ${
                    showChart ? "rotate-180" : ""
                  }`}
                />
              </button>
              {showChart && (
                <div className="overflow-x-auto border-t border-border">
                  <table className="w-full min-w-[520px] text-left text-[12px]">
                    <thead className="bg-muted/50 text-[11px] uppercase tracking-[0.08em] text-muted-foreground">
                      <tr>
                        <th className="px-4 py-2.5 font-medium">Size</th>
                        <th className="px-4 py-2.5 font-medium">Fit</th>
                        <th className="px-4 py-2.5 font-medium">Chest</th>
                        <th className="px-4 py-2.5 font-medium">Waist</th>
                        <th className="px-4 py-2.5 font-medium">Shoulder</th>
                        <th className="px-4 py-2.5 font-medium">Length</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {chart.groups.flatMap((group) =>
                        group.rows.map((row) => (
                          <tr key={row.id}>
                            <td className="px-4 py-2.5 font-medium">{row.size_label}</td>
                            <td className="px-4 py-2.5 text-muted-foreground">{row.fit_label}</td>
                            <td className="px-4 py-2.5 tabular-nums">{row.chest_cm ?? "—"}</td>
                            <td className="px-4 py-2.5 tabular-nums">{row.waist_cm ?? "—"}</td>
                            <td className="px-4 py-2.5 tabular-nums">{row.shoulder_cm ?? "—"}</td>
                            <td className="px-4 py-2.5 tabular-nums">
                              {row.garment_length_cm ?? "—"}
                            </td>
                          </tr>
                        )),
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

function ResultPanel({
  payload,
  brandName,
  categoryName,
  unit,
  saved,
  feedback,
  onToggleSave,
  onFeedback,
}: {
  payload: RecommendationResponse;
  brandName: string;
  categoryName: string;
  unit: "in" | "cm";
  saved: boolean;
  feedback: string | null;
  onToggleSave: () => void;
  onFeedback: (verdict: string) => void;
}) {
  const result: RecommendationResult = payload.result;

  return (
    <div className="animate-scale-in space-y-5">
      <div className="rounded-2xl border border-border bg-card">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border px-6 py-5">
          <div className="space-y-1.5">
            <p className="eyebrow">
              {brandName} · {categoryName}
            </p>
            <div className="flex flex-wrap items-end gap-3">
              <span className="text-5xl font-semibold leading-none tracking-tight">
                {result.recommended_size}
              </span>
              <div className="pb-1">
                <p className="text-[14px] font-medium">{result.recommended_fit_label}</p>
                <p className="text-[12px] text-muted-foreground">
                  {result.estimated_fit === result.recommended_fit
                    ? "The label matches the measured ease"
                    : `Ease reads closer to ${result.estimated_fit_label}`}
                </p>
              </div>
            </div>
          </div>

          <div className="flex flex-col items-end gap-2">
            <ConfidenceMeter value={result.confidence ?? 0} label="confidence" />
            <DataQualityBadge quality={result.data_quality} />
          </div>
        </div>

        <div className="grid gap-px bg-border sm:grid-cols-3">
          <Metric label="Compatibility" value={`${result.score_percent}%`} note="weighted measurement match" />
          <Metric
            label="Chest ease"
            value={formatDelta(result.measurements?.chest?.difference_cm, unit)}
            note="garment minus body"
          />
          <Metric
            label="Preferred fit"
            value={payload.preferred_fit_label}
            note="what you asked for"
          />
        </div>

        {result.confidence_note && (
          <div className="border-t border-border px-6 py-4">
            <DataNote>{result.confidence_note}</DataNote>
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-border bg-card p-6">
        <h2 className="flex items-center gap-2 text-[15px] font-semibold">
          <Info className="h-4 w-4" aria-hidden />
          Why this size
        </h2>
        <ul className="mt-3 space-y-2.5">
          {(result.explanation_lines ?? []).map((line, index) => (
            <li key={index} className="flex gap-2.5 text-[13px] leading-relaxed text-muted-foreground">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-foreground/40" aria-hidden />
              {line}
            </li>
          ))}
        </ul>
      </div>

      {result.measurements && (
        <div className="overflow-hidden rounded-2xl border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h2 className="text-[15px] font-semibold">Measurement comparison</h2>
            <p className="text-[12px] text-muted-foreground">
              Each dimension is scored against the tolerance band for your preferred fit.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-left text-[12px]">
              <thead className="bg-muted/50 text-[11px] uppercase tracking-[0.08em] text-muted-foreground">
                <tr>
                  <th className="px-6 py-2.5 font-medium">Dimension</th>
                  <th className="px-4 py-2.5 font-medium">Body</th>
                  <th className="px-4 py-2.5 font-medium">Garment</th>
                  <th className="px-4 py-2.5 font-medium">Difference</th>
                  <th className="px-4 py-2.5 font-medium">Target band</th>
                  <th className="px-6 py-2.5 font-medium">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {Object.entries(result.measurements).map(([key, value]) => {
                  const component = result.components?.find((item) => item.key === key);
                  const isLength = key === "length";
                  return (
                    <tr key={key}>
                      <td className="px-6 py-3 font-medium capitalize">{key}</td>
                      <td className="px-4 py-3 tabular-nums">
                        {isLength
                          ? `${Math.round(value.body_cm)} cm target`
                          : formatMeasurement(value.body_cm, unit)}
                      </td>
                      <td className="px-4 py-3 tabular-nums">
                        {formatMeasurement(value.garment_cm, unit)}
                      </td>
                      <td className="px-4 py-3 tabular-nums">
                        {formatDelta(value.difference_cm, unit)}
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">
                        {Math.round(value.band_cm.lo)}–{Math.round(value.band_cm.hi)} cm
                      </td>
                      <td className="px-6 py-3">
                        <div className="flex items-center gap-2">
                          <div className="h-1 w-14 overflow-hidden rounded-full bg-muted">
                            <div
                              className="h-full rounded-full bg-foreground"
                              style={{ width: `${Math.round((component?.score ?? 0) * 100)}%` }}
                            />
                          </div>
                          <span className="tabular-nums">
                            {Math.round((component?.score ?? 0) * 100)}%
                          </span>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {result.alternatives && result.alternatives.length > 0 && (
        <div className="rounded-2xl border border-border bg-card p-6">
          <h2 className="flex items-center gap-2 text-[15px] font-semibold">
            <MoveHorizontal className="h-4 w-4" aria-hidden />
            Alternatives
          </h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {result.alternatives.map((alternative) => (
              <div key={`${alternative.size}-${alternative.direction}`} className="rounded-xl border border-border p-4">
                <div className="flex items-center justify-between">
                  <span className="text-lg font-semibold">{alternative.size}</span>
                  <Badge variant="muted">
                    {alternative.direction === "tighter" ? "Tighter" : "Looser"}
                  </Badge>
                </div>
                <p className="mt-1 text-[12px] text-muted-foreground">
                  {alternative.fit_label} · {alternative.score_percent}% match ·{" "}
                  {alternative.confidence}% confidence
                </p>
                <p className="mt-2 text-[12px] text-muted-foreground">
                  Chest ease{" "}
                  {alternative.chest_ease_cm === null || alternative.chest_ease_cm === undefined
                    ? "—"
                    : formatDelta(alternative.chest_ease_cm, unit)}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {result.size_ladder && result.size_ladder.length > 0 && (
        <div className="rounded-2xl border border-border bg-card p-6">
          <h2 className="text-[15px] font-semibold">Every size scored</h2>
          <p className="text-[12px] text-muted-foreground">
            The full ranking, so you can see how close the decision was.
          </p>
          <ul className="mt-3 space-y-1.5">
            {result.size_ladder.map((entry) => (
              <li
                key={`${entry.size}-${entry.fit}`}
                className={`flex items-center gap-3 rounded-lg px-3 py-2 text-[12px] ${
                  entry.recommended ? "bg-muted font-medium" : ""
                }`}
              >
                <span className="w-8">{entry.size}</span>
                <span className="w-24 text-muted-foreground">{entry.fit_label}</span>
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-border">
                  <div
                    className="h-full rounded-full bg-foreground"
                    style={{ width: `${entry.score_percent}%` }}
                  />
                </div>
                <span className="w-10 text-right tabular-nums">{entry.score_percent}%</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={onToggleSave}>
            {saved ? <BookmarkCheck className="h-3.5 w-3.5" /> : <Bookmark className="h-3.5 w-3.5" />}
            {saved ? "Saved" : "Save recommendation"}
          </Button>
          <div className="flex items-center gap-1.5 text-[12px] text-muted-foreground">
            <ThumbsUp className="h-3.5 w-3.5" aria-hidden />
            Fit feedback:
          </div>
          <Select
            aria-label="Report how this size fits"
            className="h-9 w-auto py-0 text-[12px]"
            value={feedback ?? ""}
            onChange={(event) => event.target.value && onFeedback(event.target.value)}
          >
            <option value="">Not reported</option>
            {VERDICTS.map((verdict) => (
              <option key={verdict.value} value={verdict.value}>
                {verdict.label}
              </option>
            ))}
          </Select>
        </div>
        <p className="max-w-sm text-[11px] leading-relaxed text-muted-foreground">
          {result.disclaimer}
        </p>
      </div>
    </div>
  );
}

function Metric({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div className="bg-card px-6 py-4">
      <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">{label}</p>
      <p className="mt-1 text-lg font-semibold tabular-nums">{value}</p>
      <p className="text-[11px] text-muted-foreground">{note}</p>
    </div>
  );
}
