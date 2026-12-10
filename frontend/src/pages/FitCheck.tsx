import { Link } from "react-router-dom";
import { ArrowRight, Check, Lock, Ruler, Shirt } from "lucide-react";

import { QuickFitCheck } from "@/components/QuickFitCheck";
import { SiteHeader } from "@/components/SiteHeader";
import { Logo } from "@/components/shared";

const POINTS = [
  {
    icon: Lock,
    title: "Nothing to sign up for",
    body: "No account, no email, no saved profile. Two numbers and a brand are enough.",
  },
  {
    icon: Ruler,
    title: "Your chest decides",
    body: "The size is the smallest row on that brand's chart that still leaves the room the cut is designed for.",
  },
  {
    icon: Shirt,
    title: "Every answer shows its row",
    body: "The chart row, its measurements and whether the data is verified or sample travel with the answer.",
  },
];

export default function FitCheck() {
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader />

      <main>
        <section className="border-b border-border">
          <div className="container grid gap-10 py-12 lg:grid-cols-[0.95fr_1.05fr] lg:py-16">
            <div className="space-y-6">
              <p className="eyebrow">Free size check</p>
              <h1 className="max-w-[16ch] text-[34px] font-semibold leading-[1.08] tracking-tight sm:text-5xl">
                Which size should you buy at this brand?
              </h1>
              <p className="max-w-md text-[15px] leading-relaxed text-muted-foreground">
                Enter your chest and waist, pick a brand, and get the size and the cut that
                matches — with the reason, the other cuts and the chart row behind it.
              </p>

              <ul className="space-y-3 border-t border-border pt-5">
                {POINTS.map((point) => (
                  <li key={point.title} className="flex gap-3">
                    <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-muted">
                      <point.icon className="h-4 w-4" aria-hidden />
                    </span>
                    <div>
                      <p className="text-[13px] font-semibold">{point.title}</p>
                      <p className="text-[12px] leading-relaxed text-muted-foreground">
                        {point.body}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>

              <Link
                to="/fit-guide"
                className="inline-flex items-center gap-1.5 text-[13px] font-medium hover:underline"
              >
                Read what each cut means
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <QuickFitCheck />
          </div>
        </section>

        <section className="py-12">
          <div className="container flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-2 text-[12px] leading-relaxed text-muted-foreground">
              <Check className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
              <p className="max-w-xl">
                Sizes come from stored garment measurements, not from labels. Where a brand has
                no row that fits, the check says so instead of guessing.
              </p>
            </div>
            <Link
              to="/login"
              className="text-[12px] text-muted-foreground hover:text-foreground"
            >
              Want saved history? Sign in
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-border py-8">
        <div className="container flex flex-wrap items-center justify-between gap-4">
          <Logo />
          <p className="text-[11px] text-muted-foreground">
            FitMatch AI is a measurement-based fit assistant. Sizes are estimates, not a
            guarantee of fit.
          </p>
        </div>
      </footer>
    </div>
  );
}
