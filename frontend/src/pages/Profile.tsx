import { useEffect, useState } from "react";
import { Plus, Save, Trash2 } from "lucide-react";

import { FitSilhouette } from "@/components/FitSilhouette";
import { DataNote, LoadingBlock, PageHeader } from "@/components/shared";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { useAuth } from "@/context/AuthContext";
import { api, errorMessage } from "@/lib/api";
import { formatValue } from "@/lib/units";
import type {
  Brand,
  Category,
  FitGuideResponse,
  FitPreference,
  Measurements,
  SavedBrand,
  User,
} from "@/types";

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

const EXPERIENCES = [
  { value: "comfortable", label: "Comfortable" },
  { value: "perfect", label: "Perfect" },
  { value: "slightly_tight", label: "Slightly tight" },
  { value: "tight", label: "Tight" },
  { value: "slightly_loose", label: "Slightly loose" },
  { value: "loose", label: "Loose" },
];

interface HistoryEntry {
  id: number;
  recorded_at: string | null;
  source: string;
  values: Record<string, number | null>;
}

export default function Profile() {
  const { user, setUser } = useAuth();
  const [brands, setBrands] = useState<Brand[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [fits, setFits] = useState<FitGuideResponse["fits"]>([]);
  const [preference, setPreference] = useState<FitPreference | null>(null);
  const [savedBrands, setSavedBrands] = useState<SavedBrand[]>([]);
  const [measurements, setMeasurements] = useState<Measurements | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  const [profile, setProfile] = useState({
    name: user?.name ?? "",
    age: user?.age ? String(user.age) : "",
    country: user?.country ?? "India",
    gender: user?.gender ?? "men",
    preferred_unit: user?.preferred_unit ?? "in",
  });
  const [fitChoice, setFitChoice] = useState("regular");
  const [newBrand, setNewBrand] = useState({
    brand_id: "",
    category_id: "",
    current_size: "",
    fit_experience: "comfortable",
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<Brand[]>("/brands"),
      api.get<Category[]>("/categories"),
      api.get<FitGuideResponse>("/fit-guide"),
      api.get<FitPreference>("/users/me/fit-preference"),
      api.get<SavedBrand[]>("/users/me/saved-brands"),
      api.get<Measurements>("/measurements"),
      api.get<HistoryEntry[]>("/measurements/history?limit=5"),
    ])
      .then(([brandList, categoryList, guide, fitPreference, saved, measurementData, entries]) => {
        if (!active) return;
        setBrands(brandList);
        setCategories(categoryList);
        setFits(guide.fits);
        setPreference(fitPreference);
        setFitChoice(fitPreference.preferred_fit);
        setSavedBrands(saved);
        setMeasurements(measurementData);
        setHistory(entries);
        setNewBrand((current) => ({
          ...current,
          brand_id: current.brand_id || String(brandList[0]?.id ?? ""),
          category_id: current.category_id || String(categoryList[0]?.id ?? ""),
        }));
      })
      .catch((caught) => active && setError(errorMessage(caught)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const flash = (message: string) => {
    setSavedMessage(message);
    window.setTimeout(() => setSavedMessage(null), 4000);
  };

  const saveProfile = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setBusy("profile");
    try {
      const updated = await api.put<User>("/users/me", {
        name: profile.name,
        age: profile.age ? Number(profile.age) : null,
        country: profile.country,
        gender: profile.gender,
        preferred_unit: profile.preferred_unit,
      });
      setUser(updated);
      flash("Profile updated.");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  const saveFit = async () => {
    setError(null);
    setBusy("fit");
    try {
      const updated = await api.put<FitPreference>("/users/me/fit-preference", {
        preferred_fit: fitChoice,
      });
      setPreference(updated);
      flash(`Preferred fit set to ${updated.preferred_fit_label}.`);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  const addBrand = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!newBrand.brand_id) return;
    setError(null);
    setBusy("brand");
    try {
      const created = await api.post<SavedBrand>("/users/me/saved-brands", {
        brand_id: Number(newBrand.brand_id),
        category_id: newBrand.category_id ? Number(newBrand.category_id) : null,
        current_size: newBrand.current_size || null,
        fit_experience: newBrand.fit_experience,
      });
      setSavedBrands((current) => [...current, created]);
      setNewBrand((current) => ({ ...current, current_size: "" }));
      flash(`${created.brand_name} saved.`);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  const removeBrand = async (id: number) => {
    setError(null);
    try {
      await api.delete(`/users/me/saved-brands/${id}`);
      setSavedBrands((current) => current.filter((item) => item.id !== id));
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  if (loading) return <LoadingBlock label="Loading your profile" />;

  const unit = measurements?.unit ?? "in";

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Profile"
        title="Your fit profile"
        description="Personal details, the fit you prefer, and the brands you already wear."
      />

      {error && <Alert variant="error">{error}</Alert>}
      {savedMessage && <Alert variant="success">{savedMessage}</Alert>}

      <form onSubmit={saveProfile} className="space-y-5 rounded-2xl border border-border bg-card p-6">
        <div>
          <h2 className="text-[15px] font-semibold">Personal details</h2>
          <p className="text-[12px] text-muted-foreground">
            Your name is only used for greetings inside FitMatch.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name" htmlFor="profile-name">
            <Input
              id="profile-name"
              value={profile.name}
              onChange={(event) => setProfile({ ...profile, name: event.target.value })}
              required
            />
          </Field>
          <Field label="Age" htmlFor="profile-age" optional>
            <Input
              id="profile-age"
              type="number"
              min={13}
              max={110}
              value={profile.age}
              onChange={(event) => setProfile({ ...profile, age: event.target.value })}
            />
          </Field>
          <Field label="Country" htmlFor="profile-country">
            <Select
              id="profile-country"
              value={profile.country}
              onChange={(event) => setProfile({ ...profile, country: event.target.value })}
            >
              {COUNTRIES.map((country) => (
                <option key={country} value={country}>
                  {country}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Clothing category" htmlFor="profile-gender">
            <Select
              id="profile-gender"
              value={profile.gender}
              onChange={(event) => setProfile({ ...profile, gender: event.target.value })}
            >
              <option value="men">Men's clothing</option>
              <option value="women">Women's clothing</option>
              <option value="unisex">Unisex</option>
            </Select>
          </Field>
          <Field label="Preferred units" htmlFor="profile-unit">
            <Select
              id="profile-unit"
              value={profile.preferred_unit}
              onChange={(event) =>
                setProfile({ ...profile, preferred_unit: event.target.value as "in" | "cm" })
              }
            >
              <option value="in">Inches</option>
              <option value="cm">Centimetres</option>
            </Select>
          </Field>
        </div>

        <div className="flex justify-end">
          <Button type="submit" size="sm" disabled={busy === "profile"}>
            {busy === "profile" ? <Spinner /> : <Save className="h-3.5 w-3.5" />}
            Save details
          </Button>
        </div>
      </form>

      <section className="space-y-4 rounded-2xl border border-border bg-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-[15px] font-semibold">Fit preference</h2>
            <p className="text-[12px] text-muted-foreground">
              This sets the ease range every recommendation is scored against.
            </p>
          </div>
          {preference && <Badge variant="outline">{preference.preferred_fit_label}</Badge>}
        </div>

        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {fits.map((fit) => (
            <button
              key={fit.key}
              type="button"
              onClick={() => setFitChoice(fit.key)}
              aria-pressed={fitChoice === fit.key}
              className={`rounded-xl border p-3 text-left transition-colors ${
                fitChoice === fit.key
                  ? "border-foreground bg-muted/50"
                  : "border-border hover:border-foreground/25"
              }`}
            >
              <div className="h-14 w-full">
                <FitSilhouette fit={fit.key} muted={fitChoice !== fit.key} />
              </div>
              <p className="mt-1.5 text-[12px] font-medium">{fit.name}</p>
            </button>
          ))}
        </div>

        <div className="flex justify-end">
          <Button size="sm" onClick={saveFit} disabled={busy === "fit"}>
            {busy === "fit" ? <Spinner /> : <Save className="h-3.5 w-3.5" />}
            Save preference
          </Button>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
        <section className="space-y-4 rounded-2xl border border-border bg-card p-6">
          <div>
            <h2 className="text-[15px] font-semibold">Brands you already wear</h2>
            <p className="text-[12px] text-muted-foreground">
              Reference data only — it nudges the score, it never overrides the measurements.
            </p>
          </div>

          {savedBrands.length === 0 ? (
            <p className="rounded-xl bg-muted/50 px-4 py-3 text-[12px] text-muted-foreground">
              Nothing saved yet.
            </p>
          ) : (
            <ul className="divide-y divide-border">
              {savedBrands.map((brand) => (
                <li key={brand.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div>
                    <p className="text-[13px] font-medium">
                      {brand.brand_name}
                      {brand.current_size && (
                        <span className="ml-2 text-muted-foreground">size {brand.current_size}</span>
                      )}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      {[brand.category_name, brand.fit_experience?.replace("_", " ")]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Remove ${brand.brand_name}`}
                    onClick={() => removeBrand(brand.id)}
                  >
                    <Trash2 className="h-4 w-4 text-muted-foreground" />
                  </Button>
                </li>
              ))}
            </ul>
          )}

          <form onSubmit={addBrand} className="grid gap-3 border-t border-border pt-4 sm:grid-cols-2">
            <Field label="Brand" htmlFor="saved-brand">
              <Select
                id="saved-brand"
                value={newBrand.brand_id}
                onChange={(event) => setNewBrand({ ...newBrand, brand_id: event.target.value })}
              >
                {brands.map((brand) => (
                  <option key={brand.id} value={brand.id}>
                    {brand.name}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Category" htmlFor="saved-category">
              <Select
                id="saved-category"
                value={newBrand.category_id}
                onChange={(event) => setNewBrand({ ...newBrand, category_id: event.target.value })}
              >
                <option value="">Any</option>
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Current size" htmlFor="saved-size">
              <Input
                id="saved-size"
                value={newBrand.current_size}
                onChange={(event) =>
                  setNewBrand({ ...newBrand, current_size: event.target.value.toUpperCase() })
                }
                placeholder="M"
                maxLength={8}
              />
            </Field>
            <Field label="How it fits" htmlFor="saved-experience">
              <Select
                id="saved-experience"
                value={newBrand.fit_experience}
                onChange={(event) =>
                  setNewBrand({ ...newBrand, fit_experience: event.target.value })
                }
              >
                {EXPERIENCES.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </Select>
            </Field>
            <div className="sm:col-span-2 flex justify-end">
              <Button type="submit" size="sm" disabled={busy === "brand"}>
                {busy === "brand" ? <Spinner /> : <Plus className="h-3.5 w-3.5" />}
                Add brand
              </Button>
            </div>
          </form>
        </section>

        <div className="space-y-5">
          <section className="rounded-2xl border border-border bg-card p-6">
            <h2 className="text-[15px] font-semibold">Measurement history</h2>
            {history.length === 0 ? (
              <p className="mt-2 text-[12px] text-muted-foreground">No saved sets yet.</p>
            ) : (
              <ul className="mt-3 space-y-2">
                {history.map((entry) => (
                  <li key={entry.id} className="rounded-lg border border-border px-3 py-2 text-[12px]">
                    <p className="font-medium">
                      {entry.recorded_at
                        ? new Date(entry.recorded_at).toLocaleDateString(undefined, {
                            dateStyle: "medium",
                          })
                        : "Saved"}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      chest {formatValue(entry.values.chest_cm, unit)} · shoulder{" "}
                      {formatValue(entry.values.shoulder_cm, unit)} · waist{" "}
                      {formatValue(entry.values.waist_cm, unit)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <DataNote>
            FitMatch never sells or shares your measurements. They are used only to compute the
            size recommendations you ask for.
          </DataNote>
        </div>
      </div>
    </div>
  );
}
