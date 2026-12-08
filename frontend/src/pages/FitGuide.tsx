import { useEffect, useState } from "react";
import { ArrowRight, Info, Ruler } from "lucide-react";

import { FitSilhouette } from "@/components/FitSilhouette";
import { SiteHeader } from "@/components/SiteHeader";
import { ButtonLink, DataNote, LoadingBlock } from "@/components/shared";
import { Alert, Badge } from "@/components/ui/feedback";
import { api, errorMessage } from "@/lib/api";
import type { FitGuideEntry, FitGuideResponse } from "@/types";

export default function FitGuide({ publicView = false }: { publicView?: boolean }) {
  const [data, setData] = useState<FitGuideResponse | null>(null);
  const [selectedKey, setSelectedKey] = useState<string>("regular");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .get<FitGuideResponse>("/fit-guide")
      .then((payload) => active && setData(payload))
      .catch((caught) => active && setError(errorMessage(caught)));
    return () => {
      active = false;
    };
  }, []);

  const selected = data?.fits.find((fit) => fit.key === selectedKey) ?? null;

  const content = (
    <div className="space-y-8">
      <div className="space-y-3">
        <p className="eyebrow">Fit intelligence</p>
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
          What “Regular Fit” actually means
        </h1>
        <p className="max-w-2xl text-[15px] leading-relaxed text-muted-foreground">
          Fit words describe how much room a garment leaves over your body. Brands use them
          inconsistently — so these are the ranges FitMatch uses to translate centimetres into
          fit language, not universal standards.
        </p>
      </div>

      {error && <Alert variant="error">{error}</Alert>}
      {!data && !error && <LoadingBlock label="Loading the fit guide" />}

      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {data.fits.map((fit) => (
              <button
                key={fit.key}
                type="button"
                onClick={() => setSelectedKey(fit.key)}
                aria-pressed={selectedKey === fit.key}
                className={`group rounded-2xl border p-4 text-left transition-all ${
                  selectedKey === fit.key
                    ? "border-foreground bg-muted/50"
                    : "border-border bg-card hover:border-foreground/25"
                }`}
              >
                <div className="h-24 w-full">
                  <FitSilhouette fit={fit.key} muted={selectedKey !== fit.key} />
                </div>
                <p className="mt-3 text-[13px] font-semibold">{fit.name}</p>
                <p className="text-[11px] leading-snug text-muted-foreground">{fit.tagline}</p>
              </button>
            ))}
          </div>

          {selected && <FitDetail fit={selected} />}

          <DataNote>{data.note}</DataNote>
          <p className="text-[11px] leading-relaxed text-muted-foreground">{data.disclaimer}</p>

          <div className="flex flex-wrap gap-3 rounded-2xl border border-border bg-muted/40 p-6">
            <div className="flex-1 space-y-1">
              <p className="text-[14px] font-semibold">Know what you want? Get the size.</p>
              <p className="text-[12px] text-muted-foreground">
                Pick a fit, add your measurements, and every brand in the catalog becomes readable.
              </p>
            </div>
            <ButtonLink to="/app/find-my-size" size="sm">
              Find my size
              <ArrowRight className="h-3.5 w-3.5" />
            </ButtonLink>
          </div>
        </>
      )}
    </div>
  );

  if (publicView) {
    return (
      <div className="min-h-screen bg-background">
        <SiteHeader />
        <main className="container py-12 sm:py-16">{content}</main>
      </div>
    );
  }

  return content;
}

function FitDetail({ fit }: { fit: FitGuideEntry }) {
  return (
    <div className="animate-fade-in overflow-hidden rounded-2xl border border-border bg-card">
      <div className="grid gap-6 p-6 sm:p-8 lg:grid-cols-[220px_1fr]">
        <div className="flex flex-col items-center gap-3">
          <div className="h-48 w-full rounded-2xl bg-muted/40 p-4">
            <FitSilhouette fit={fit.key} />
          </div>
          <Badge variant="outline" className="gap-1.5">
            <Ruler className="h-3 w-3" aria-hidden />
            {fit.name}
          </Badge>
        </div>

        <div className="space-y-5">
          <div className="space-y-2">
            <h2 className="text-2xl font-semibold tracking-tight">{fit.name}</h2>
            <p className="text-[13px] font-medium text-muted-foreground">{fit.tagline}</p>
            <p className="max-w-2xl text-[14px] leading-relaxed text-muted-foreground">
              {fit.description}
            </p>
          </div>

          <dl className="grid gap-4 sm:grid-cols-2">
            {[
              { label: "How it sits", value: fit.sits_on_body },
              { label: "Chest", value: fit.chest },
              { label: "Waist", value: fit.waist },
              { label: "Shoulder", value: fit.shoulder },
            ].map((item) => (
              <div key={item.label} className="rounded-xl border border-border p-4">
                <dt className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
                  {item.label}
                </dt>
                <dd className="mt-1.5 text-[13px] leading-relaxed">{item.value}</dd>
              </div>
            ))}
          </dl>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl bg-muted/40 p-4">
              <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
                Ideal for
              </p>
              <ul className="mt-2 space-y-1.5">
                {fit.use_cases.map((useCase) => (
                  <li key={useCase} className="flex gap-2 text-[13px]">
                    <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-foreground/40" />
                    {useCase}
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl bg-muted/40 p-4">
              <p className="flex items-center gap-1.5 text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
                <Info className="h-3 w-3" aria-hidden />
                How it differs
              </p>
              <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
                {fit.differs_from}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
