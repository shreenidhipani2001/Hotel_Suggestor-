/** Mirrors backend Pydantic models (src/app/models/domain.py). */

export type UserBudget = "low" | "medium" | "high";

export type BudgetBand = "low" | "medium" | "high" | "unknown";

export interface UserPreferences {
  location: string;
  budget: UserBudget;
  cuisine: string;
  min_rating: number;
  additional_preferences?: string | null;
  top_k?: number;
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  area?: string | null;
  address?: string | null;
  cuisines: string[];
  rating: number;
  estimated_cost?: number | null;
  budget_band: BudgetBand;
  votes?: number | null;
  restaurant_type?: string | null;
  metadata?: Record<string, unknown>;
}

export interface Recommendation {
  restaurant: Restaurant;
  rank: number;
  explanation: string;
}

export interface RecommendationResponse {
  summary?: string | null;
  recommendations: Recommendation[];
  meta: Record<string, unknown>;
}

export interface HealthResponse {
  status: string;
  loaded: boolean;
  count: number;
}

export interface ApiErrorBody {
  detail?: string | { msg: string; type: string; loc: (string | number)[] }[];
}
