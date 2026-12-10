export interface User {
  id: number;
  name: string;
  email: string;
  age: number | null;
  gender: string;
  country: string | null;
  preferred_unit: "in" | "cm";
  is_admin: boolean;
  created_at?: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Measurements {
  unit: "in" | "cm";
  values: Record<string, number | null>;
  values_cm: Record<string, number | null>;
  completeness: number;
  missing: string[];
  updated_at: string | null;
}

export interface FitPreference {
  preferred_fit: string;
  preferred_fit_label: string;
  preferred_ease_cm: number | null;
  updated_at?: string | null;
}

export interface Brand {
  id: number;
  name: string;
  slug: string;
  country: string | null;
  website: string | null;
  notes: string | null;
  categories_supported?: number;
  sizes_covered?: number;
  verified_rows?: number;
  sample_rows?: number;
  data_quality?: string;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  measurement_note: string | null;
}

export interface SizeChartRow {
  id: number;
  size_label: string;
  size_order: number;
  fit_type: string;
  fit_label: string;
  chest_cm: number | null;
  waist_cm: number | null;
  shoulder_cm: number | null;
  sleeve_cm: number | null;
  garment_length_cm: number | null;
  measurement_type: string;
  data_quality: string;
  source_url: string | null;
  notes: string | null;
  verified_at: string | null;
}

export interface SizeChartResponse {
  brand: { id: number; name: string; slug: string; country: string | null };
  category: { id: number; name: string; slug: string };
  data_available: boolean;
  message: string | null;
  groups: { fit_type: string; fit_label: string; rows: SizeChartRow[] }[];
  data_quality: string;
}

export interface FitDimension {
  key: string;
  label: string;
  score: number;
  configured_weight: number;
  applied_weight?: number;
  difference_cm?: number;
  band_cm?: { lo: number; ideal: number; hi: number };
  declared_fit?: string;
  preferred_fit?: string;
}

export interface FitComponent extends FitDimension {}

export interface Alternative {
  size: string;
  fit: string;
  fit_label: string;
  direction: "tighter" | "looser";
  label: string;
  score: number;
  score_percent: number;
  confidence: number;
  confidence_label: string;
  chest_ease_cm: number | null;
  estimated_fit_label: string;
  data_quality: string;
  chart_row_id: number | null;
}

export interface SizeLadderEntry {
  size: string;
  fit: string;
  fit_label: string;
  score: number;
  score_percent: number;
  confidence: number;
  confidence_label: string;
  recommended: boolean;
  chest_cm: number | null;
  chest_ease_cm: number | null;
  garment_length_cm: number | null;
}

export interface RecommendationResult {
  data_available: boolean;
  message?: string;
  recommended_size?: string;
  recommended_fit?: string;
  recommended_fit_label?: string;
  estimated_fit?: string;
  estimated_fit_label?: string;
  compatibility_score?: number;
  score_percent?: number;
  confidence?: number;
  confidence_label?: string;
  confidence_note?: string;
  data_quality?: string;
  source_url?: string | null;
  verified_at?: string | null;
  chart_row_id?: number | null;
  measurements?: Record<
    string,
    {
      body_cm: number;
      garment_cm: number;
      difference_cm: number;
      band_cm: { lo: number; ideal: number; hi: number };
    }
  >;
  components?: FitComponent[];
  explanation?: string;
  explanation_lines?: string[];
  alternatives?: Alternative[];
  second_best?: Alternative | null;
  size_ladder?: SizeLadderEntry[];
  missing_measurements?: string[];
  weights?: Record<string, number>;
  body?: {
    chest_cm: number | null;
    shoulder_cm: number | null;
    waist_cm: number | null;
    height_cm: number | null;
    estimated: boolean;
  };
  disclaimer?: string;
  brand?: { id: number; name: string; slug: string };
  category?: { id: number; name: string; slug: string };
  preferred_fit?: string;
  preferred_fit_label?: string;
  recommendation_id?: number | null;
}

export interface QuickFitFamily {
  fit: string;
  fit_label: string;
  size: string;
  recommended: boolean;
  matched: boolean;
  score_percent: number;
  confidence: number;
  confidence_label: string;
  chest_cm: number | null;
  waist_cm: number | null;
  garment_chest: string;
  chest_ease_cm: number | null;
  room: string | null;
  waist_ease_cm: number | null;
  within_band: boolean;
  minimum_room: string;
  size_order: number;
  chart_row_id: number | null;
  data_quality: string;
  source_url: string | null;
  reason: string;
  note?: string;
}

export interface QuickFitResponse {
  matched: boolean;
  headline: string | null;
  message: string | null;
  brand: { id: number; name: string; slug: string };
  category: { id: number; name: string; slug: string };
  signup_required: boolean;
  request: {
    chest: number | null;
    waist: number | null;
    unit: "in" | "cm";
    chest_cm: number | null;
    waist_cm: number | null;
  };
  best?: QuickFitFamily;
  nearest?: QuickFitFamily;
  reason?: string;
  reasons?: string[];
  close_call: { chest_size: string; waist_size: string; note: string } | null;
  inputs_note: string;
  other_fits: QuickFitFamily[];
  basis: {
    rows_compared: number;
    fits_compared: number;
    chart_row_id?: number | null;
    chart_row_size?: string;
    chart_row_fit?: string;
    data_quality: string;
    source_url?: string | null;
    note: string;
    [key: string]: unknown;
  };
  disclaimer: string;
}

export interface RecommendationResponse {
  brand: { id: number; name: string; slug: string };
  category: { id: number; name: string; slug: string };
  preferred_fit: string;
  preferred_fit_label: string;
  recommendation_id: number | null;
  result: RecommendationResult;
}

export interface StoredRecommendation {
  id: number;
  created_at: string | null;
  brand_id: number;
  brand_name: string;
  category_id: number;
  category_name: string;
  recommended_size: string;
  recommended_fit: string;
  recommended_fit_label: string;
  compatibility_score: number;
  confidence: number;
  confidence_label: string;
  data_quality: string;
  explanation: string;
  saved: boolean;
  feedback: string | null;
  result: RecommendationResult;
}

export interface CompareEntry {
  brand_id: number;
  brand_name: string;
  brand_slug: string;
  data_available: boolean;
  message?: string;
  recommended_size?: string;
  recommended_fit?: string;
  recommended_fit_label?: string;
  compatibility_score?: number;
  score_percent?: number;
  confidence?: number;
  confidence_label?: string;
  data_quality?: string;
  chest_ease_cm?: number | null;
  garment_chest_cm?: number | null;
  explanation?: string;
  reason_short?: string;
}

export interface CompareResponse {
  category: { id: number; name: string; slug: string };
  preferred_fit: string;
  preferred_fit_label: string;
  body_source: string;
  measurements_estimated: boolean;
  body: {
    chest_cm: number | null;
    shoulder_cm: number | null;
    waist_cm: number | null;
    height_cm: number | null;
  };
  current: {
    brand_id: number;
    brand_name: string;
    size: string | null;
    fit_experience: string | null;
  } | null;
  results: CompareEntry[];
  best_match_brand_id: number | null;
  best_match_brand_name: string | null;
  data_available: boolean;
  message: string | null;
  disclaimer: string;
}

export interface SavedBrand {
  id: number;
  brand_id: number;
  brand_name: string;
  category_id: number | null;
  category_name: string | null;
  current_size: string | null;
  fit_experience: string | null;
}

export interface DashboardData {
  user: User;
  measurements: Measurements;
  fit_preference: FitPreference;
  saved_brands: SavedBrand[];
  recent_recommendations: {
    id: number;
    created_at: string | null;
    brand_name: string;
    category_name: string;
    recommended_size: string;
    recommended_fit: string;
    compatibility_score: number;
    confidence: number;
    confidence_label: string;
    data_quality: string;
  }[];
  stats: { recommendations: number; saved_brands: number; feedback: number };
  profile_completion: {
    percent: number;
    steps: { key: string; label: string; done: boolean; detail: string }[];
  };
}

export interface FitGuideEntry {
  key: string;
  name: string;
  tagline: string;
  description: string;
  sits_on_body: string;
  chest: string;
  waist: string;
  shoulder: string;
  use_cases: string[];
  differs_from: string;
  silhouette: string;
}

export interface FitGuideResponse {
  fits: FitGuideEntry[];
  note: string;
  disclaimer: string;
}

export interface AdminSummary {
  brands: number;
  categories: number;
  chart_rows: number;
  products: number;
  users: number;
  recommendations: number;
  rows_by_quality: Record<string, number>;
  rows_missing_measurements: number;
  brands_without_charts: string[];
  verified_share: number;
}

export interface AdminChartRow {
  id: number;
  brand_id: number;
  brand_name: string;
  category_id: number;
  category_name: string;
  size_label: string;
  size_order: number;
  fit_type: string;
  fit_label: string;
  gender: string;
  chest_cm: number | null;
  waist_cm: number | null;
  shoulder_cm: number | null;
  sleeve_cm: number | null;
  garment_length_cm: number | null;
  measurement_type: string;
  data_quality: string;
  source_url: string | null;
  notes: string | null;
  verified_at: string | null;
}
