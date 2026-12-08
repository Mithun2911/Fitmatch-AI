import { useEffect, useMemo, useState } from "react";
import { Info, Ruler, Save } from "lucide-react";

import { ButtonLink, LoadingBlock, PageHeader } from "@/components/shared";
import { Alert, Badge, Progress, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { useAuth } from "@/context/AuthContext";
import { api, errorMessage } from "@/lib/api";
import { MEASUREMENT_FIELDS } from "@/lib/units";
import type { Measurements as MeasurementsPayload } from "@/types";

type Unit = "in" | "cm";

interface HistoryEntry {
  id: number;
  recorded_at: string | null;
  source: string;
  values: Record<string, number | null>;
}

const CORE = ["chest", "shoulder", "waist", "height"];

export default function Measurements() {
  const { user, setUser } = useAuth();
  const [unit, setUnit] = useState<Unit>(user?.preferred_unit ?? "in");
  const [values, setValues] = useState<Record<string, string>>({});
  const [weight, setWeight] = useState("");
  const [payload, setPayload] = useState<MeasurementsPayload | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<MeasurementsPayload>("/measurements"),
      api.get<HistoryEntry[]>("/measurements/history?limit=6"),
    ])
      .then(([measurements, entries]) => {
        if (!active) return;
        setPayload(measurements);
        setUnit(measurements.unit as Unit);
        setValues(toFormValues(measurements.values));
        setWeight(measurements.values.weight_kg ? String(measurements.values.weight_kg) : "");
        setHistory(entries);
      })
      .catch((caught) => active && setError(errorMessage(caught)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const completeness = useMemo(() => {
    const present = CORE.filter((key) => values[key] && Number(values[key]) > 0).length;
    return Math.round((present / CORE.length) * 100);
  }, [values]);

  const switchUnit = (next: Unit) => {
    if (next === unit) return;
    setValues((current) => {
      const converted: Record<string, string> = {};
      for (const [key, raw] of Object.entries(current)) {
        const numeric = Number(raw);
        if (!raw || Number.isNaN(numeric)) {
          converted[key] = raw;
          continue;
        }
        const value = next === "cm" ? numeric * 2.54 : numeric / 2.54;
        converted[key] = String(Math.round(value * 10) / 10);
      }
      return converted;
    });
    setUnit(next);
    setSaved(false);
  };

  const updateField = (key: string, value: string) => {
    setValues((current) => ({ ...current, [key]: value }));
    setSaved(false);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSaving(true);
    setSaved(false);
    try {
      const body: Record<string, unknown> = { unit };
      for (const field of MEASUREMENT_FIELDS) {
        const raw = values[field.key];
        body[field.key] = raw && raw.trim() !== "" ? Number(raw) : null;
      }
      body.weight = weight.trim() !== "" ? Number(weight) : null;

      const updated = await api.put<MeasurementsPayload>("/measurements", body);
      setPayload(updated);
      setValues(toFormValues(updated.values));
      setWeight(updated.values.weight_kg ? String(updated.values.weight_kg) : "");
      setSaved(true);

      const entries = await api.get<HistoryEntry[]>("/measurements/history?limit=6");
      setHistory(entries);

      if (user && user.preferred_unit !== unit) {
        const me = await api.put<typeof user>("/users/me", { preferred_unit: unit });
        setUser(me);
      }
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingBlock label="Loading your measurements" />;

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="My measurements"
        title="Your body, in numbers"
        description="Everything is stored in centimetres on the server; the unit you pick is only for display and entry."
        actions={
          <div className="flex rounded-full border border-border p-1" role="group" aria-label="Measurement unit">
            {(["in", "cm"] as Unit[]).map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => switchUnit(option)}
                aria-pressed={unit === option}
                className={`rounded-full px-4 py-1.5 text-[12px] font-medium transition-colors ${
                  unit === option
                    ? "bg-foreground text-background"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {option === "in" ? "Inches" : "Centimetres"}
              </button>
            ))}
          </div>
        }
      />

      {error && <Alert variant="error">{error}</Alert>}
      {saved && <Alert variant="success">Measurements saved. Future recommendations will use them.</Alert>}

      <div className="grid gap-5 lg:grid-cols-[1.5fr_1fr]">
        <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-border bg-card p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="text-[15px] font-semibold">Body measurements</h2>
              <p className="text-[12px] text-muted-foreground">
                Fill in what you can. Missing values are handled — and lower the confidence.
              </p>
            </div>
            <Badge variant="muted">{unit === "in" ? "in" : "cm"}</Badge>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {MEASUREMENT_FIELDS.map((field) => (
              <Field
                key={field.key}
                label={`${field.label}${unit === "in" ? " (in)" : " (cm)"}`}
                htmlFor={field.key}
                hint={field.hint}
                optional={!field.required}
              >
                <Input
                  id={field.key}
                  type="number"
                  inputMode="decimal"
                  step="0.1"
                  min="0"
                  value={values[field.key] ?? ""}
                  onChange={(event) => updateField(field.key, event.target.value)}
                  placeholder={unit === "in" ? "e.g. 38" : "e.g. 96"}
                />
              </Field>
            ))}

            <Field label="Weight (kg)" htmlFor="weight" hint="Optional. Used only as context." optional>
              <Input
                id="weight"
                type="number"
                inputMode="decimal"
                step="0.1"
                min="0"
                value={weight}
                onChange={(event) => {
                  setWeight(event.target.value);
                  setSaved(false);
                }}
                placeholder="e.g. 74"
              />
            </Field>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
            <div className="min-w-[180px] flex-1">
              <div className="flex items-baseline justify-between">
                <span className="text-[12px] text-muted-foreground">Core completeness</span>
                <span className="text-[12px] font-medium tabular-nums">{completeness}%</span>
              </div>
              <Progress value={completeness} className="mt-1.5" label="Measurement completeness" />
            </div>
            <Button type="submit" disabled={saving}>
              {saving ? <Spinner /> : <Save className="h-4 w-4" />}
              {saving ? "Saving…" : "Save measurements"}
            </Button>
          </div>
        </form>

        <div className="space-y-5">
          <section className="rounded-2xl border border-border bg-card p-6">
            <h2 className="text-[15px] font-semibold">How to measure</h2>
            <ul className="mt-3 space-y-3">
              {[
                "Use a soft tape measure and keep it level all the way around.",
                "Breathe normally — don't hold your breath or pull the tape tight.",
                "Wear light clothing, or measure against a thin t-shirt.",
                "For shoulder width, ask someone to help: it's hard to do alone.",
              ].map((tip) => (
                <li key={tip} className="flex gap-2 text-[12px] leading-relaxed text-muted-foreground">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
                  {tip}
                </li>
              ))}
            </ul>
            {payload && payload.missing.length > 0 && (
              <p className="mt-4 rounded-xl bg-muted/60 px-3 py-2.5 text-[12px] text-muted-foreground">
                Still missing: {payload.missing.join(", ")}
              </p>
            )}
          </section>

          <section className="rounded-2xl border border-border bg-card p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-[15px] font-semibold">Measurement history</h2>
              <Ruler className="h-4 w-4 text-muted-foreground" aria-hidden />
            </div>
            {history.length === 0 ? (
              <p className="mt-3 text-[12px] text-muted-foreground">
                Changes appear here once you save your first set.
              </p>
            ) : (
              <ul className="mt-3 space-y-2.5">
                {history.map((entry) => (
                  <li key={entry.id} className="rounded-xl border border-border px-3 py-2.5">
                    <p className="text-[12px] font-medium">
                      {entry.recorded_at
                        ? new Date(entry.recorded_at).toLocaleString(undefined, {
                            dateStyle: "medium",
                            timeStyle: "short",
                          })
                        : "Saved"}
                    </p>
                    <p className="mt-0.5 text-[11px] text-muted-foreground">
                      {[
                        entry.values.chest_cm ? `chest ${entry.values.chest_cm}` : null,
                        entry.values.shoulder_cm ? `shoulder ${entry.values.shoulder_cm}` : null,
                        entry.values.waist_cm ? `waist ${entry.values.waist_cm}` : null,
                        entry.values.height_cm ? `height ${entry.values.height_cm}` : null,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-border bg-muted/40 p-6">
            <h2 className="text-[14px] font-semibold">Set your preferred fit</h2>
            <p className="mt-1 text-[12px] leading-relaxed text-muted-foreground">
              Measurements say what your body is. Your fit preference says how you want clothes
              to sit on it.
            </p>
            <ButtonLink to="/app/profile" variant="outline" size="sm" className="mt-3">
              Choose a fit profile
            </ButtonLink>
          </section>
        </div>
      </div>
    </div>
  );
}

function toFormValues(values: Record<string, number | null>): Record<string, string> {
  const form: Record<string, string> = {};
  for (const field of MEASUREMENT_FIELDS) {
    const value = values[`${field.key}_cm`];
    form[field.key] = value === null || value === undefined ? "" : String(Math.round(value * 10) / 10);
  }
  return form;
}
