import { useCallback, useEffect, useState } from "react";
import { Check, Pencil, Plus, RefreshCw, ShieldCheck, Trash2, X } from "lucide-react";

import { DataQualityBadge, LoadingBlock, PageHeader, StatCard } from "@/components/shared";
import { Alert, Badge, Spinner } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { api, errorMessage } from "@/lib/api";
import type { AdminChartRow, AdminSummary, Brand, Category } from "@/types";

const QUALITIES = ["verified", "illustrative_sample", "unavailable"];
const FITS = ["regular", "slim", "relaxed", "oversized", "boxy", "athletic", "skinny", "straight"];

interface QualityReport {
  brands: { brand: string; rows: number; verified_rows: number }[];
  note: string;
}

const emptyRow = {
  size_label: "",
  fit_type: "regular",
  chest_cm: "",
  waist_cm: "",
  shoulder_cm: "",
  garment_length_cm: "",
  data_quality: "illustrative_sample",
  source_url: "",
  verified_at: "",
};

export default function Admin() {
  const [summary, setSummary] = useState<AdminSummary | null>(null);
  const [quality, setQuality] = useState<QualityReport | null>(null);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [rows, setRows] = useState<AdminChartRow[]>([]);

  const [brandId, setBrandId] = useState<string>("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [qualityFilter, setQualityFilter] = useState<string>("");

  const [draft, setDraft] = useState({ ...emptyRow });
  const [editing, setEditing] = useState<{ id: number; values: Record<string, string> } | null>(null);
  const [newBrand, setNewBrand] = useState({ name: "", country: "", website: "" });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadRows = useCallback(async () => {
    const params = new URLSearchParams();
    if (brandId) params.set("brand_id", brandId);
    if (categoryId) params.set("category_id", categoryId);
    if (qualityFilter) params.set("data_quality", qualityFilter);
    const data = await api.get<AdminChartRow[]>(`/admin/size-charts?${params.toString()}`);
    setRows(data);
  }, [brandId, categoryId, qualityFilter]);

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [summaryData, qualityData, brandList, categoryList] = await Promise.all([
        api.get<AdminSummary>("/admin/summary"),
        api.get<QualityReport>("/admin/quality"),
        api.get<Brand[]>("/brands"),
        api.get<Category[]>("/categories"),
      ]);
      setSummary(summaryData);
      setQuality(qualityData);
      setBrands(brandList);
      setCategories(categoryList);
      if (!brandId && brandList[0]) setBrandId(String(brandList[0].id));
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  }, [brandId]);

  useEffect(() => {
    void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!brandId) return;
    loadRows().catch((caught) => setError(errorMessage(caught)));
  }, [brandId, categoryId, qualityFilter, loadRows]);

  const flash = (text: string) => {
    setMessage(text);
    window.setTimeout(() => setMessage(null), 4000);
  };

  const createRow = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!brandId || !categoryId) {
      setError("Choose a brand and a category first.");
      return;
    }
    setBusy("create");
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        brand_id: Number(brandId),
        category_id: Number(categoryId),
        size_label: draft.size_label.toUpperCase(),
        fit_type: draft.fit_type,
        data_quality: draft.data_quality,
        size_order: rows.filter((row) => row.fit_type === draft.fit_type).length,
      };
      for (const key of ["chest_cm", "waist_cm", "shoulder_cm", "garment_length_cm"] as const) {
        payload[key] = draft[key] === "" ? null : Number(draft[key]);
      }
      if (draft.source_url) payload.source_url = draft.source_url;
      if (draft.verified_at) payload.verified_at = draft.verified_at;

      await api.post("/admin/size-charts", payload);
      setDraft({ ...emptyRow });
      await loadRows();
      flash("Size row created.");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  const saveEdit = async () => {
    if (!editing) return;
    setBusy(`edit-${editing.id}`);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        data_quality: editing.values.data_quality,
      };
      for (const key of ["chest_cm", "waist_cm", "shoulder_cm", "garment_length_cm"] as const) {
        payload[key] = editing.values[key] === "" ? null : Number(editing.values[key]);
      }
      if (editing.values.source_url) payload.source_url = editing.values.source_url;
      if (editing.values.verified_at) payload.verified_at = editing.values.verified_at;

      await api.put(`/admin/size-charts/${editing.id}`, payload);
      setEditing(null);
      await loadRows();
      flash("Row updated.");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  const deleteRow = async (id: number) => {
    setError(null);
    try {
      await api.delete(`/admin/size-charts/${id}`);
      setRows((current) => current.filter((row) => row.id !== id));
    } catch (caught) {
      setError(errorMessage(caught));
    }
  };

  const createBrand = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy("brand");
    setError(null);
    try {
      await api.post("/admin/brands", {
        name: newBrand.name,
        country: newBrand.country || null,
        website: newBrand.website || null,
      });
      setNewBrand({ name: "", country: "", website: "" });
      await loadAll();
      flash("Brand created.");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <LoadingBlock label="Loading the admin console" />;

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow="Admin"
        title="Catalog & data quality"
        description="Manage brands, garment measurements and verification status. Sample data must be replaced with verified rows before it can be trusted."
        actions={
          <Button variant="outline" size="sm" onClick={() => void loadAll()}>
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        }
      />

      {error && <Alert variant="error">{error}</Alert>}
      {message && <Alert variant="success">{message}</Alert>}

      {summary && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Brands" value={summary.brands} hint={`${summary.categories} categories`} />
            <StatCard label="Size rows" value={summary.chart_rows} hint={`${summary.products} products`} />
            <StatCard
              label="Verified share"
              value={`${Math.round(summary.verified_share * 100)}%`}
              hint={`${summary.rows_by_quality.verified ?? 0} verified rows`}
            />
            <StatCard
              label="Incomplete rows"
              value={summary.rows_missing_measurements}
              hint="Missing chest, shoulder or length"
            />
          </div>

          {(summary.brands_without_charts.length > 0 || summary.rows_missing_measurements > 0) && (
            <Alert variant="warning">
              <p className="font-medium">Data gaps to close</p>
              <p>
                {summary.brands_without_charts.length > 0 &&
                  `No measurements: ${summary.brands_without_charts.join(", ")}. `}
                {summary.rows_missing_measurements > 0 &&
                  `${summary.rows_missing_measurements} rows are missing chest, shoulder or length measurements.`}
              </p>
            </Alert>
          )}
        </>
      )}

      <section className="space-y-4 rounded-2xl border border-border bg-card p-6">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4" aria-hidden />
          <h2 className="text-[15px] font-semibold">Measurement rows</h2>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Brand" htmlFor="admin-brand">
            <Select id="admin-brand" value={brandId} onChange={(event) => setBrandId(event.target.value)}>
              {brands.map((brand) => (
                <option key={brand.id} value={brand.id}>
                  {brand.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Category" htmlFor="admin-category">
            <Select
              id="admin-category"
              value={categoryId}
              onChange={(event) => setCategoryId(event.target.value)}
            >
              <option value="">All categories</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Quality" htmlFor="admin-quality">
            <Select
              id="admin-quality"
              value={qualityFilter}
              onChange={(event) => setQualityFilter(event.target.value)}
            >
              <option value="">All</option>
              {QUALITIES.map((option) => (
                <option key={option} value={option}>
                  {option.replace("_", " ")}
                </option>
              ))}
            </Select>
          </Field>
        </div>

        <div className="max-h-[420px] overflow-auto rounded-xl border border-border">
          <table className="w-full min-w-[760px] text-left text-[12px]">
            <thead className="sticky top-0 bg-muted text-[11px] uppercase tracking-[0.08em] text-muted-foreground">
              <tr>
                <th className="px-3 py-2.5 font-medium">Size</th>
                <th className="px-3 py-2.5 font-medium">Fit</th>
                <th className="px-3 py-2.5 font-medium">Chest</th>
                <th className="px-3 py-2.5 font-medium">Waist</th>
                <th className="px-3 py-2.5 font-medium">Shoulder</th>
                <th className="px-3 py-2.5 font-medium">Length</th>
                <th className="px-3 py-2.5 font-medium">Quality</th>
                <th className="px-3 py-2.5 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {rows.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-muted-foreground">
                    No rows for this filter.
                  </td>
                </tr>
              )}
              {rows.map((row) => {
                const isEditing = editing?.id === row.id;
                return (
                  <tr key={row.id} className={isEditing ? "bg-muted/50" : undefined}>
                    <td className="px-3 py-2 font-medium">{row.size_label}</td>
                    <td className="px-3 py-2 text-muted-foreground">{row.fit_label}</td>
                    {(["chest_cm", "waist_cm", "shoulder_cm", "garment_length_cm"] as const).map(
                      (key) => (
                        <td key={key} className="px-3 py-2 tabular-nums">
                          {isEditing ? (
                            <Input
                              className="h-8 w-20 px-2 py-0 text-[12px]"
                              value={editing?.values[key] ?? ""}
                              onChange={(event) =>
                                setEditing((current) =>
                                  current
                                    ? {
                                        ...current,
                                        values: { ...current.values, [key]: event.target.value },
                                      }
                                    : current,
                                )
                              }
                            />
                          ) : (
                            row[key] ?? "—"
                          )}
                        </td>
                      ),
                    )}
                    <td className="px-3 py-2">
                      {isEditing ? (
                        <Select
                          className="h-8 w-40 px-2 py-0 text-[12px]"
                          value={editing?.values.data_quality ?? row.data_quality}
                          onChange={(event) =>
                            setEditing((current) =>
                              current
                                ? {
                                    ...current,
                                    values: { ...current.values, data_quality: event.target.value },
                                  }
                                : current,
                            )
                          }
                        >
                          {QUALITIES.map((option) => (
                            <option key={option} value={option}>
                              {option.replace("_", " ")}
                            </option>
                          ))}
                        </Select>
                      ) : (
                        <DataQualityBadge quality={row.data_quality} />
                      )}
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1">
                        {isEditing ? (
                          <>
                            <Button
                              variant="ghost"
                              size="icon"
                              aria-label="Save row"
                              onClick={saveEdit}
                              disabled={busy === `edit-${row.id}`}
                            >
                              {busy === `edit-${row.id}` ? (
                                <Spinner />
                              ) : (
                                <Check className="h-4 w-4" />
                              )}
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              aria-label="Cancel edit"
                              onClick={() => setEditing(null)}
                            >
                              <X className="h-4 w-4" />
                            </Button>
                          </>
                        ) : (
                          <>
                            <Button
                              variant="ghost"
                              size="icon"
                              aria-label={`Edit ${row.size_label}`}
                              onClick={() =>
                                setEditing({
                                  id: row.id,
                                  values: {
                                    chest_cm: row.chest_cm?.toString() ?? "",
                                    waist_cm: row.waist_cm?.toString() ?? "",
                                    shoulder_cm: row.shoulder_cm?.toString() ?? "",
                                    garment_length_cm: row.garment_length_cm?.toString() ?? "",
                                    data_quality: row.data_quality,
                                    source_url: row.source_url ?? "",
                                    verified_at: row.verified_at ?? "",
                                  },
                                })
                              }
                            >
                              <Pencil className="h-3.5 w-3.5 text-muted-foreground" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              aria-label={`Delete ${row.size_label}`}
                              onClick={() => deleteRow(row.id)}
                            >
                              <Trash2 className="h-3.5 w-3.5 text-muted-foreground" />
                            </Button>
                          </>
                        )}
                      </div>
                      {isEditing && (
                        <div className="mt-2 space-y-1.5">
                          <Input
                            className="h-8 w-48 px-2 py-0 text-[11px]"
                            placeholder="Source URL"
                            value={editing?.values.source_url ?? ""}
                            onChange={(event) =>
                              setEditing((current) =>
                                current
                                  ? {
                                      ...current,
                                      values: { ...current.values, source_url: event.target.value },
                                    }
                                  : current,
                              )
                            }
                          />
                          <Input
                            className="h-8 w-48 px-2 py-0 text-[11px]"
                            type="date"
                            value={editing?.values.verified_at ?? ""}
                            onChange={(event) =>
                              setEditing((current) =>
                                current
                                  ? {
                                      ...current,
                                      values: { ...current.values, verified_at: event.target.value },
                                    }
                                  : current,
                              )
                            }
                          />
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <form onSubmit={createRow} className="grid gap-3 border-t border-border pt-4 sm:grid-cols-3">
          <Field label="Size label" htmlFor="new-size">
            <Input
              id="new-size"
              value={draft.size_label}
              onChange={(event) => setDraft({ ...draft, size_label: event.target.value })}
              placeholder="XXXL"
              required
            />
          </Field>
          <Field label="Fit" htmlFor="new-fit">
            <Select
              id="new-fit"
              value={draft.fit_type}
              onChange={(event) => setDraft({ ...draft, fit_type: event.target.value })}
            >
              {FITS.map((fit) => (
                <option key={fit} value={fit}>
                  {fit}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Data quality" htmlFor="new-quality">
            <Select
              id="new-quality"
              value={draft.data_quality}
              onChange={(event) => setDraft({ ...draft, data_quality: event.target.value })}
            >
              {QUALITIES.map((option) => (
                <option key={option} value={option}>
                  {option.replace("_", " ")}
                </option>
              ))}
            </Select>
          </Field>
          {(
            [
              ["chest_cm", "Chest (cm)"],
              ["waist_cm", "Waist (cm)"],
              ["shoulder_cm", "Shoulder (cm)"],
              ["garment_length_cm", "Length (cm)"],
            ] as const
          ).map(([key, label]) => (
            <Field key={key} label={label} htmlFor={`new-${key}`}>
              <Input
                id={`new-${key}`}
                type="number"
                step="0.1"
                value={draft[key]}
                onChange={(event) => setDraft({ ...draft, [key]: event.target.value })}
              />
            </Field>
          ))}
          <Field label="Source URL" htmlFor="new-source" optional>
            <Input
              id="new-source"
              value={draft.source_url}
              onChange={(event) => setDraft({ ...draft, source_url: event.target.value })}
              placeholder="https://brand.com/size-guide"
            />
          </Field>
          <Field label="Verified on" htmlFor="new-verified" optional>
            <Input
              id="new-verified"
              type="date"
              value={draft.verified_at}
              onChange={(event) => setDraft({ ...draft, verified_at: event.target.value })}
            />
          </Field>
          <div className="sm:col-span-3 flex items-center justify-between gap-3">
            <p className="text-[11px] text-muted-foreground">
              Rows are matched on brand + category + fit + size label.
            </p>
            <Button type="submit" size="sm" disabled={busy === "create" || !categoryId}>
              {busy === "create" ? <Spinner /> : <Plus className="h-3.5 w-3.5" />}
              Add size row
            </Button>
          </div>
        </form>
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="space-y-4 rounded-2xl border border-border bg-card p-6">
          <div>
            <h2 className="text-[15px] font-semibold">Add a brand</h2>
            <p className="text-[12px] text-muted-foreground">
              New brands start with no measurements — add rows above before they can recommend.
            </p>
          </div>
          <form onSubmit={createBrand} className="space-y-3">
            <Field label="Name" htmlFor="brand-name">
              <Input
                id="brand-name"
                value={newBrand.name}
                onChange={(event) => setNewBrand({ ...newBrand, name: event.target.value })}
                required
              />
            </Field>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Country" htmlFor="brand-country" optional>
                <Input
                  id="brand-country"
                  value={newBrand.country}
                  onChange={(event) => setNewBrand({ ...newBrand, country: event.target.value })}
                />
              </Field>
              <Field label="Website" htmlFor="brand-website" optional>
                <Input
                  id="brand-website"
                  value={newBrand.website}
                  onChange={(event) => setNewBrand({ ...newBrand, website: event.target.value })}
                  placeholder="https://"
                />
              </Field>
            </div>
            <div className="flex justify-end">
              <Button type="submit" size="sm" disabled={busy === "brand"}>
                {busy === "brand" ? <Spinner /> : <Plus className="h-3.5 w-3.5" />}
                Create brand
              </Button>
            </div>
          </form>
        </section>

        <section className="space-y-3 rounded-2xl border border-border bg-card p-6">
          <div>
            <h2 className="text-[15px] font-semibold">Coverage by brand</h2>
            <p className="text-[12px] text-muted-foreground">
              Verified rows are the only ones safe to present as official measurements.
            </p>
          </div>
          <ul className="divide-y divide-border">
            {(quality?.brands ?? []).map((entry) => (
              <li key={entry.brand} className="flex items-center justify-between gap-3 py-2">
                <span className="text-[13px] font-medium">{entry.brand}</span>
                <span className="flex items-center gap-2 text-[12px] text-muted-foreground">
                  {entry.rows} rows
                  {entry.verified_rows > 0 ? (
                    <Badge variant="success">{entry.verified_rows} verified</Badge>
                  ) : (
                    <Badge variant="warning">sample</Badge>
                  )}
                </span>
              </li>
            ))}
          </ul>
          {quality && <p className="text-[11px] leading-relaxed text-muted-foreground">{quality.note}</p>}
        </section>
      </div>
    </div>
  );
}
