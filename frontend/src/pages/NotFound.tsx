import { Logo } from "@/components/shared";
import { ButtonLink } from "@/components/shared";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-background px-6 text-center">
      <Logo />
      <div className="space-y-2">
        <p className="eyebrow">404</p>
        <h1 className="text-3xl font-semibold tracking-tight">This page doesn't fit</h1>
        <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">
          The page you were looking for has moved or never existed. Try the dashboard or the fit
          guide instead.
        </p>
      </div>
      <div className="flex gap-2">
        <ButtonLink to="/">Back home</ButtonLink>
        <ButtonLink to="/fit-guide" variant="outline">
          Fit guide
        </ButtonLink>
      </div>
    </div>
  );
}
