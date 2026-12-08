import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Check } from "lucide-react";

import { Logo } from "@/components/shared";
import { Alert, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { useAuth } from "@/context/AuthContext";
import { errorMessage } from "@/lib/api";

const COUNTRIES = [
  "India",
  "United States",
  "United Kingdom",
  "Germany",
  "France",
  "Spain",
  "Japan",
  "Australia",
  "Canada",
  "Other",
];

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    country: "India",
    preferred_unit: "in",
    gender: "men",
  });
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const update = (key: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        ...form,
        preferred_unit: form.preferred_unit as "in" | "cm",
        gender: form.gender as "men" | "women" | "unisex",
      });
      navigate("/app/measurements", { replace: true });
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.05fr]">
      <div className="flex flex-col px-6 py-8 sm:px-10">
        <div className="flex items-center justify-between">
          <Link to="/" aria-label="FitMatch AI home">
            <Logo />
          </Link>
          <Link
            to="/login"
            className="text-[13px] text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          >
            Sign in
          </Link>
        </div>

        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <div className="space-y-2">
            <p className="eyebrow">Create your profile</p>
            <h1 className="text-3xl font-semibold tracking-tight">Start with the basics</h1>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Next you'll add a few measurements. Nothing is shared, and you can fill the rest
              in later.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="mt-8 space-y-4" noValidate>
            {error && <Alert variant="error">{error}</Alert>}

            <Field label="Full name" htmlFor="name">
              <Input
                id="name"
                required
                value={form.name}
                onChange={(event) => update("name", event.target.value)}
                placeholder="Alex Mehta"
                autoComplete="name"
              />
            </Field>

            <Field label="Email" htmlFor="email">
              <Input
                id="email"
                type="email"
                required
                value={form.email}
                onChange={(event) => update("email", event.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </Field>

            <Field
              label="Password"
              htmlFor="password"
              hint="At least 8 characters, including a number."
            >
              <Input
                id="password"
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(event) => update("password", event.target.value)}
                placeholder="••••••••"
                autoComplete="new-password"
              />
            </Field>

            <div className="grid grid-cols-2 gap-3">
              <Field label="Country" htmlFor="country">
                <Select
                  id="country"
                  value={form.country}
                  onChange={(event) => update("country", event.target.value)}
                >
                  {COUNTRIES.map((country) => (
                    <option key={country} value={country}>
                      {country}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Units" htmlFor="unit">
                <Select
                  id="unit"
                  value={form.preferred_unit}
                  onChange={(event) => update("preferred_unit", event.target.value)}
                >
                  <option value="in">Inches</option>
                  <option value="cm">Centimetres</option>
                </Select>
              </Field>
            </div>

            <Field
              label="Size charts to use"
              htmlFor="gender"
              hint="Men's charts are loaded today; women's charts are supported but not yet filled."
            >
              <Select
                id="gender"
                value={form.gender}
                onChange={(event) => update("gender", event.target.value)}
              >
                <option value="men">Men's clothing</option>
                <option value="women">Women's clothing</option>
                <option value="unisex">Unisex</option>
              </Select>
            </Field>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting && <Spinner />}
              {submitting ? "Creating your account…" : "Create account"}
            </Button>
          </form>

          <p className="mt-5 text-[12px] leading-relaxed text-muted-foreground">
            By creating an account you agree that FitMatch stores the measurements you enter
            so it can compute size recommendations. You can delete them at any time.
          </p>
        </div>

        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-[13px] text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to home
        </Link>
      </div>

      <div className="relative hidden border-l border-border bg-muted/40 lg:block">
        <div className="flex h-full flex-col justify-center gap-8 p-12">
          <p className="eyebrow">What you get</p>
          <ul className="space-y-5">
            {[
              {
                title: "A size per brand, from your measurements",
                body: "Each recommendation compares finished garment measurements to your body — not one brand's label to another's.",
              },
              {
                title: "An explanation you can check",
                body: "Chest, shoulder, waist and length differences are listed, with the ease range each one was judged against.",
              },
              {
                title: "Honest confidence",
                body: "Sample or incomplete data lowers the confidence score instead of hiding it.",
              },
              {
                title: "Alternatives, always",
                body: "See the size either side of the recommendation and what changes if you prefer a closer or looser fit.",
              },
            ].map((item) => (
              <li key={item.title} className="flex gap-3">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-foreground text-background">
                  <Check className="h-3 w-3" />
                </span>
                <div className="space-y-1">
                  <p className="text-[14px] font-medium">{item.title}</p>
                  <p className="text-[13px] leading-relaxed text-muted-foreground">{item.body}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
