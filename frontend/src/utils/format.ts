import type { BudgetBand, Restaurant } from "../types/api";

export function formatCost(restaurant: Restaurant): string {
  if (restaurant.estimated_cost != null) {
    return `₹${Math.round(restaurant.estimated_cost)} for two`;
  }
  return `Cost not available (${restaurant.budget_band} band)`;
}

export function formatCuisines(cuisines: string[]): string {
  return cuisines.length ? cuisines.join(" · ") : "Cuisine not listed";
}

export function formatBudgetLabel(band: BudgetBand): string {
  const labels: Record<BudgetBand, string> = {
    low: "Low",
    medium: "Medium",
    high: "High",
    unknown: "Unknown",
  };
  return labels[band];
}
