import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  Check,
  GitCompare,
  Ruler,
  ScanSearch,
  ShieldCheck,
  Shirt,
  Sparkles,
} from "lucide-react";

import { FitSilhouette } from "@/components/FitSilhouette";
import { SiteHeader } from "@/components/SiteHeader";
import { ButtonLink, Logo } from "@/components/shared";
import { Badge } from "@/components/ui/feedback";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { Brand } from "@/types";

const STEPS = [
  {
    icon: Ruler,
    title: "Enter your measurements",
    body: "Chest, shoulder, waist and height are enough to start. Add hips, neck and sleeve whenever you like.",
  },
  {
    icon: ScanSearch,
    title: "Pick a brand and category",
    body: "FitMatch reads that brand's finished garment measurements — the actual numbers, not its size label.",
  },
  {
    icon: Shirt,
    title: "Get a size and the reasoning",
    body: "See the ease at your chest and shoulder, the alternatives either side, and why the recommendation won.",
  },
];

const BENEFITS = [
  {
    icon: GitCompare,
    title: "Sizes translated, not guessed",
    body: "Because everything goes through your body measurements, an H&M Medium becomes the right size at Zara, Levi's or Pepe Jeans — even when the labels disagree.",
  },
  {
    icon: ShieldCheck,
    title: "Data quality is visible",
    body: "Every chart row is marked verified or illustrative sample, so you always know how much the number is worth.",
  },
  {
    icon: BookOpen,
    title: "Fits explained, not assumed",
    body: "Slim, regular, relaxed, oversized, boxy, athletic, skinny and straight — with the ease ranges each one implies.",
  },
];

const FIT_PREVIEW = [
  { key: "slim", name: "Slim", note: "Close through chest and waist" },
  { key: "regular", name: "Regular", note: "The balanced default" },
  { key: "relaxed", name: "Relaxed", note: "Room to move" },
  { key: "oversized", name: "Oversized", note: "Intentionally large" },
  { key: "boxy", name: "Boxy", note: "Wide and short" },
  { key: "athletic", name: "Athletic", note: "Roomy chest, tapered waist" },
];

export default function Landing({ section }: { section?: string }) {
  const { user } = useAuth();
  const [brands, setBrands] = useState<Brand[]>([]);
  const [rowCount, setRowCount] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    api
      .get<Brand[]>("/brands")
      .then((data) => active && setBrands(data))
      .catch(() => undefined);
    api
      .get<{ size_chart_rows: number }>("/meta")
      .then((data) => active && setRowCount(data.size_chart_rows))
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (section === "how") {
      const target = document.getElementById("how");
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [section]);

  const primary = user ? "/app/find-my-size" : "/register";

  return (
    <div className="min-h-screen bg-background">
      <SiteHeader />

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden border-b border-border">
          <div className="container grid gap-12 py-16 lg:grid-cols-[1.05fr_0.95fr] lg:py-24">
            <div className="flex flex-col justify-center gap-7 animate-slide-up">
              <Badge variant="outline" className="w-fit gap-1.5 py-1">
                <Sparkles className="h-3 w-3" aria-hidden />
                Explainable size intelligence
              </Badge>

              <h1 className="max-w-[18ch] text-[40px] font-semibold leading-[1.05] tracking-tight sm:text-6xl">
                Your size isn't <span className="italic">one</span> size.
              </h1>

              <p className="max-w-lg text-[15px] leading-relaxed text-muted-foreground sm:text-base">
                A Medium at H&amp;M is not a Medium at Zara. FitMatch compares each brand's
                actual garment measurements with your body and your preferred fit — then shows
                you exactly why a size is the right one.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                <ButtonLink to={primary} size="lg">
                  Find my size
                  <ArrowRight className="h-4 w-4" />
                </ButtonLink>
                <ButtonLink to={user ? "/app/compare" : "/how-it-works"} variant="outline" size="lg">
                  <GitCompare className="h-4 w-4" />
                  Compare brands
                </ButtonLink>
              </div>

              <dl className="mt-2 flex flex-wrap gap-x-10 gap-y-4 border-t border-border pt-6">
                <div>
                  <dt className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
                    Brands
                  </dt>
                  <dd className="mt-1 text-xl font-semibold tabular-nums">
                    {brands.length || "8"}
                  </dd>
                </div>
                <div>
                  <dt className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
                    Measurement rows
                  </dt>
                  <dd className="mt-1 text-xl font-semibold tabular-nums">
                    {rowCount ?? "—"}
                  </dd>
                </div>
                <div>
                  <dt className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
                    Fit types
                  </dt>
                  <dd className="mt-1 text-xl font-semibold tabular-nums">8</dd>
                </div>
              </dl>
            </div>

            <div className="relative animate-fade-in">
              <div className="rounded-3xl border border-border bg-muted/40 p-5 sm:p-7">
                <div className="flex items-center justify-between">
                  <p className="eyebrow">Fit spectrum</p>
                  <span className="text-[11px] text-muted-foreground">ease over the chest</span>
                </div>

                <div className="mt-6 grid grid-cols-3 gap-3">
                  {[
                    { key: "slim", label: "Slim", range: "3–10 cm" },
                    { key: "regular", label: "Regular", range: "9–18 cm" },
                    { key: "oversized", label: "Oversized", range: "22–36 cm" },
                  ].map((item) => (
                    <div
                      key={item.key}
                      className="rounded-2xl border border-border bg-background p-3 text-center"
                    >
                      <div className="mx-auto h-24 w-full">
                        <FitSilhouette fit={item.key} />
                      </div>
                      <p className="mt-2 text-[13px] font-medium">{item.label}</p>
                      <p className="text-[11px] text-muted-foreground">{item.range}</p>
                    </div>
                  ))}
                </div>

                <div className="mt-5 space-y-2.5 rounded-2xl border border-border bg-background p-4">
                  <p className="text-[12px] font-medium">What FitMatch compares</p>
                  {[
                    "Finished chest circumference → your chest",
                    "Garment shoulder width → your shoulder",
                    "Body length → a length target for your height",
                    "Declared fit label → the fit you actually want",
                  ].map((line) => (
                    <p key={line} className="flex items-start gap-2 text-[12px] text-muted-foreground">
                      <Check className="mt-0.5 h-3 w-3 shrink-0 text-foreground" aria-hidden />
                      {line}
                    </p>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="border-b border-border py-16 sm:py-20">
          <div className="container space-y-10">
            <div className="max-w-2xl space-y-3">
              <p className="eyebrow">How it works</p>
              <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                Three inputs, one honest answer.
              </h2>
              <p className="text-[15px] leading-relaxed text-muted-foreground">
                No photos, no guessing, no black box. The engine is arithmetic you can audit —
                and every number it used is shown with the result.
              </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              {STEPS.map((step, index) => (
                <div
                  key={step.title}
                  className="group relative rounded-2xl border border-border bg-card p-6 transition-colors hover:bg-muted/40"
                >
                  <span className="absolute right-5 top-5 text-[11px] font-medium text-muted-foreground">
                    0{index + 1}
                  </span>
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-muted text-foreground">
                    <step.icon className="h-4.5 w-4.5" aria-hidden />
                  </span>
                  <h3 className="mt-4 text-[15px] font-semibold">{step.title}</h3>
                  <p className="mt-1.5 text-[13px] leading-relaxed text-muted-foreground">
                    {step.body}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Brands */}
        <section id="brands" className="border-b border-border py-16 sm:py-20">
          <div className="container space-y-8">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="max-w-xl space-y-3">
                <p className="eyebrow">Supported brands</p>
                <h2 className="text-3xl font-semibold tracking-tight">
                  Measurements stored per brand, per size, per fit.
                </h2>
              </div>
              <p className="max-w-sm text-[13px] leading-relaxed text-muted-foreground">
                The catalog ships with illustrative sample data, clearly labelled. Verified
                source URLs replace it through the admin dashboard.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {brands.length === 0
                ? Array.from({ length: 8 }).map((_, index) => (
                    <div
                      key={index}
                      className="h-[86px] animate-pulse rounded-2xl border border-border bg-muted/40"
                    />
                  ))
                : brands.map((brand) => (
                    <div
                      key={brand.id}
                      className="rounded-2xl border border-border bg-card p-4 transition-colors hover:border-foreground/20"
                    >
                      <p className="text-[15px] font-semibold tracking-tight">{brand.name}</p>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">{brand.country}</p>
                      <p className="mt-3 text-[11px] text-muted-foreground">
                        {brand.sizes_covered} size rows ·{" "}
                        {brand.data_quality === "verified" ? "verified" : "sample"}
                      </p>
                    </div>
                  ))}
            </div>
          </div>
        </section>

        {/* Benefits */}
        <section className="border-b border-border py-16 sm:py-20">
          <div className="container grid gap-10 lg:grid-cols-[0.9fr_1.1fr]">
            <div className="space-y-3">
              <p className="eyebrow">Why it works</p>
              <h2 className="text-3xl font-semibold tracking-tight">
                Built on measurements, honest about limits.
              </h2>
              <p className="text-[15px] leading-relaxed text-muted-foreground">
                FitMatch is not a chatbot and does not claim to be AI magic. It is a transparent
                measurement-matching engine with a clear confidence indicator.
              </p>
              <ButtonLink to={primary} variant="outline" className="mt-2">
                Start with your measurements
                <ArrowRight className="h-4 w-4" />
              </ButtonLink>
            </div>

            <div className="grid gap-4 sm:grid-cols-1">
              {BENEFITS.map((benefit) => (
                <div
                  key={benefit.title}
                  className="flex gap-4 rounded-2xl border border-border bg-card p-5"
                >
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-muted">
                    <benefit.icon className="h-4 w-4" aria-hidden />
                  </span>
                  <div className="space-y-1">
                    <h3 className="text-[14px] font-semibold">{benefit.title}</h3>
                    <p className="text-[13px] leading-relaxed text-muted-foreground">
                      {benefit.body}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Fit preview */}
        <section className="border-b border-border py-16 sm:py-20">
          <div className="container space-y-8">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="space-y-3">
                <p className="eyebrow">Fit categories</p>
                <h2 className="text-3xl font-semibold tracking-tight">
                  The same body, eight different silhouettes.
                </h2>
              </div>
              <ButtonLink to="/fit-guide" variant="ghost">
                Open the full fit guide
                <ArrowRight className="h-4 w-4" />
              </ButtonLink>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {FIT_PREVIEW.map((fit) => (
                <Link
                  key={fit.key}
                  to="/fit-guide"
                  className="group rounded-2xl border border-border bg-card p-4 transition-colors hover:border-foreground/25"
                >
                  <div className="h-24 w-full">
                    <FitSilhouette fit={fit.key} />
                  </div>
                  <p className="mt-3 text-[13px] font-semibold">{fit.name}</p>
                  <p className="text-[11px] leading-snug text-muted-foreground">{fit.note}</p>
                </Link>
              ))}
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="py-16 sm:py-20">
          <div className="container">
            <div className="relative overflow-hidden rounded-3xl bg-foreground px-6 py-12 text-background sm:px-12 sm:py-16">
              <div className="max-w-2xl space-y-5">
                <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-background/50">
                  Ready when you are
                </p>
                <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                  Stop guessing. Start measuring.
                </h2>
                <p className="text-[15px] leading-relaxed text-background/70">
                  Two minutes of measuring now saves a return later. Add your numbers once and
                  every brand in the catalog becomes readable.
                </p>
                <div className="flex flex-wrap gap-3 pt-2">
                  <ButtonLink
                    to={primary}
                    size="lg"
                    className="bg-background text-foreground hover:bg-background/90"
                  >
                    {user ? "Find my size" : "Create your profile"}
                    <ArrowRight className="h-4 w-4" />
                  </ButtonLink>
                  <ButtonLink
                    to="/fit-guide"
                    size="lg"
                    variant="ghost"
                    className="text-background hover:bg-background/10"
                  >
                    Read the fit guide
                  </ButtonLink>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border py-10">
        <div className="container flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-2">
            <Logo />
            <p className="max-w-sm text-[12px] leading-relaxed text-muted-foreground">
              FitMatch AI is a measurement-based fit assistant. Recommendations are estimates
              from stored garment measurements, not a guarantee of fit.
            </p>
          </div>
          <div className="flex flex-wrap gap-x-8 gap-y-2 text-[12px] text-muted-foreground">
            <Link to="/fit-guide" className="hover:text-foreground">
              Fit guide
            </Link>
            <Link to="/login" className="hover:text-foreground">
              Sign in
            </Link>
            <Link to="/register" className="hover:text-foreground">
              Create account
            </Link>
            <a href="/docs" className="hover:text-foreground">
              API docs
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
