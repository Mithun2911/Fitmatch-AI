import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

import { Logo } from "@/components/shared";
import { Alert, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { useAuth } from "@/context/AuthContext";
import { errorMessage } from "@/lib/api";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = (location.state as { from?: string } | null)?.from ?? "/app";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate(redirectTo, { replace: true });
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
            to="/register"
            className="text-[13px] text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          >
            Create an account
          </Link>
        </div>

        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-12">
          <div className="space-y-2">
            <p className="eyebrow">Welcome back</p>
            <h1 className="text-3xl font-semibold tracking-tight">Sign in to FitMatch</h1>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Your measurements, preferences and saved recommendations are waiting.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="mt-8 space-y-4" noValidate>
            {error && <Alert variant="error">{error}</Alert>}

            <Field label="Email" htmlFor="email">
              <Input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
              />
            </Field>

            <Field label="Password" htmlFor="password">
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="••••••••"
              />
            </Field>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting && <Spinner />}
              {submitting ? "Signing in…" : "Sign in"}
            </Button>
          </form>

          <p className="mt-6 text-[13px] text-muted-foreground">
            New here?{" "}
            <Link to="/register" className="font-medium text-foreground underline underline-offset-4">
              Create an account
            </Link>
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

      <div className="relative hidden overflow-hidden border-l border-border bg-foreground text-background lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div className="max-w-md space-y-5">
          <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-background/50">
            Why measurements, not labels
          </p>
          <p className="text-[26px] font-medium leading-snug tracking-tight">
            “A Medium is not a Medium. It is a set of centimetres that one brand
            happened to label Medium.”
          </p>
          <p className="text-sm leading-relaxed text-background/60">
            FitMatch compares the garment's finished measurements with your body and your
            preferred fit, then shows you the maths behind every size it recommends.
          </p>
        </div>

        <dl className="grid grid-cols-3 gap-6 border-t border-background/15 pt-6">
          {[
            { value: "8", label: "Brands" },
            { value: "5", label: "Categories" },
            { value: "8", label: "Fit types" },
          ].map((stat) => (
            <div key={stat.label}>
              <dt className="text-[11px] uppercase tracking-[0.14em] text-background/50">
                {stat.label}
              </dt>
              <dd className="mt-1 text-2xl font-semibold tabular-nums">{stat.value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
