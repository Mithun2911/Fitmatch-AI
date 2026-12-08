import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Bookmark,
  GitCompare,
  Ruler,
  Shirt,
  ThumbsUp,
} from "lucide-react";

import {
  ButtonLink,
  CompletionBar,
  DataQualityBadge,
  EmptyState,
  FitScoreBar,
  LoadingBlock,
  PageHeader,
  StatCard,
} from "@/components/shared";
import { Alert, Badge } from "@/components/ui/feedback";
import { useAuth } from "@/context/AuthContext";
import { api, errorMessage } from "@/lib/api";
import { formatMeasurement } from "@/lib/units";
import type { DashboardData } from "@/types";

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .get<DashboardData>("/users/me/dashboard")
      .then((payload) => active && setData(payload))
      .catch((caught) => active && setError(errorMessage(caught)));
    return () => {
      active = false;
    };
  }, []);

  const firstName = user?.name.split(" ")[0] ?? "there";
  const unit = data?.measurements.unit ?? user?.preferred_unit ?? "in";

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Dashboard"
        title={`Hello, ${firstName}.`}
        description="Your measurements, fit profile and recent recommendations in one place."
        actions={
          <>
            <ButtonLink to="/app/find-my-size" size="sm">
              <Shirt className="h-3.5 w-3.5" />
              Find my size
            </ButtonLink>
            <ButtonLink to="/app/compare" variant="outline" size="sm">
              <GitCompare className="h-3.5 w-3.5" />
              Compare
            </ButtonLink>
          </>
        }
      />

      {error && <Alert variant="error">{error}</Alert>}

      {!data && !error && <LoadingBlock label="Loading your dashboard" />}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard
              label="Recommendations"
              value={data.stats.recommendations}
              hint="Every one stored with its reasoning"
              icon={<BarChart3 className="h-4 w-4" />}
            />
            <StatCard
              label="Saved brands"
              value={data.stats.saved_brands}
              hint="Used as a reference point"
              icon={<Bookmark className="h-4 w-4" />}
            />
            <StatCard
              label="Fit feedback"
              value={data.stats.feedback}
              hint="How the sizes actually felt"
              icon={<ThumbsUp className="h-4 w-4" />}
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
            <section className="rounded-2xl border border-border bg-card">
              <div className="flex items-center justify-between gap-3 border-b border-border px-6 py-4">
                <div>
                  <h2 className="text-[15px] font-semibold">Measurement snapshot</h2>
                  <p className="text-[12px] text-muted-foreground">
                    {data.measurements.completeness >= 1
                      ? "All core measurements saved"
                      : `${data.measurements.missing.length} core measurement${
                          data.measurements.missing.length === 1 ? "" : "s"
                        } missing`}
                  </p>
                </div>
                <ButtonLink to="/app/measurements" variant="outline" size="sm">
                  <Ruler className="h-3.5 w-3.5" />
                  Edit
                </ButtonLink>
              </div>

              <dl className="grid grid-cols-2 gap-px bg-border sm:grid-cols-4">
                {[
                  { key: "chest_cm", label: "Chest" },
                  { key: "shoulder_cm", label: "Shoulder" },
                  { key: "waist_cm", label: "Waist" },
                  { key: "height_cm", label: "Height" },
                ].map((item) => (
                  <div key={item.key} className="bg-card p-4">
                    <dt className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
                      {item.label}
                    </dt>
                    <dd className="mt-1.5 text-[15px] font-medium tabular-nums">
                      {formatMeasurement(data.measurements.values_cm[item.key], unit)}
                    </dd>
                  </div>
                ))}
              </dl>

              <div className="space-y-3 px-6 py-5">
                <div className="flex items-center justify-between text-[12px]">
                  <span className="text-muted-foreground">Preferred fit</span>
                  <Badge variant="outline">{data.fit_preference.preferred_fit_label}</Badge>
                </div>
                <CompletionBar percent={data.profile_completion.percent} />
              </div>
            </section>

            <section className="rounded-2xl border border-border bg-card">
              <div className="border-b border-border px-6 py-4">
                <h2 className="text-[15px] font-semibold">Next steps</h2>
                <p className="text-[12px] text-muted-foreground">
                  A complete profile produces more confident sizes.
                </p>
              </div>
              <ul className="divide-y divide-border">
                {data.profile_completion.steps.map((step) => (
                  <li key={step.key} className="flex items-start gap-3 px-6 py-3.5">
                    <span
                      className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border text-[9px] ${
                        step.done
                          ? "border-success bg-success text-success-foreground"
                          : "border-border text-transparent"
                      }`}
                      aria-hidden
                    >
                      ✓
                    </span>
                    <div className="min-w-0">
                      <p
                        className={`text-[13px] ${
                          step.done ? "text-muted-foreground line-through" : "font-medium"
                        }`}
                      >
                        {step.label}
                      </p>
                      <p className="text-[11px] text-muted-foreground">{step.detail}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          </div>

          <section className="rounded-2xl border border-border bg-card">
            <div className="flex items-center justify-between border-b border-border px-6 py-4">
              <div>
                <h2 className="text-[15px] font-semibold">Recent recommendations</h2>
                <p className="text-[12px] text-muted-foreground">
                  Stored on the server with the measurements they were computed from.
                </p>
              </div>
              <Link
                to="/app/find-my-size"
                className="inline-flex items-center gap-1 text-[12px] font-medium hover:underline"
              >
                New
                <ArrowRight className="h-3 w-3" />
              </Link>
            </div>

            {data.recent_recommendations.length === 0 ? (
              <div className="p-5">
                <EmptyState
                  icon={<Shirt className="h-5 w-5" />}
                  title="No recommendations yet"
                  description="Add your measurements, then ask FitMatch for a size in any supported brand."
                  actionLabel="Find my size"
                  actionTo="/app/find-my-size"
                />
              </div>
            ) : (
              <ul className="divide-y divide-border">
                {data.recent_recommendations.map((item) => (
                  <li
                    key={item.id}
                    className="flex flex-wrap items-center justify-between gap-3 px-6 py-4"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-muted text-[13px] font-semibold">
                        {item.recommended_size}
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-[13px] font-medium">
                          {item.brand_name} · {item.category_name}
                        </p>
                        <p className="text-[11px] text-muted-foreground">
                          {item.recommended_fit} · {item.confidence}% confidence
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <DataQualityBadge quality={item.data_quality} />
                      <div className="w-24">
                        <FitScoreBar score={item.compatibility_score} />
                      </div>
                      <span className="w-10 text-right text-[12px] font-medium tabular-nums">
                        {Math.round(item.compatibility_score * 100)}%
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-border bg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1">
                <h2 className="text-[15px] font-semibold">Saved brands</h2>
                <p className="text-[12px] text-muted-foreground">
                  The sizes you already wear, used only as a small reference nudge.
                </p>
              </div>
              <ButtonLink to="/app/profile" variant="outline" size="sm">
                Manage
              </ButtonLink>
            </div>

            {data.saved_brands.length === 0 ? (
              <p className="mt-4 rounded-xl bg-muted/50 px-4 py-3 text-[12px] text-muted-foreground">
                Nothing saved yet. Adding the brand and size you currently wear helps FitMatch
                sanity-check its recommendation.
              </p>
            ) : (
              <div className="mt-4 flex flex-wrap gap-2">
                {data.saved_brands.map((brand) => (
                  <span
                    key={brand.id}
                    className="inline-flex items-center gap-2 rounded-full border border-border px-3 py-1.5 text-[12px]"
                  >
                    <span className="font-medium">{brand.brand_name}</span>
                    {brand.current_size && (
                      <span className="text-muted-foreground">{brand.current_size}</span>
                    )}
                    {brand.category_name && (
                      <span className="text-muted-foreground">· {brand.category_name}</span>
                    )}
                  </span>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
