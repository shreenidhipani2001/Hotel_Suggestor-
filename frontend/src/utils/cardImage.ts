/** Placeholder restaurant photos when the dataset has no image URL. */

const PLACEHOLDER_IMAGES = [
  "/images/restaurants/placeholder-1.png",
  "/images/restaurants/placeholder-2.png",
  "/images/restaurants/placeholder-3.png",
  "/images/restaurants/placeholder-4.png",
  "/images/restaurants/placeholder-5.png",
  "/images/restaurants/placeholder-6.png",
] as const;

function hashString(value: string): number {
  let hash = 0;
  for (let i = 0; i < value.length; i += 1) {
    hash = (hash << 5) - hash + value.charCodeAt(i);
    hash |= 0;
  }
  return Math.abs(hash);
}

/**
 * Stable image per restaurant so the same venue keeps the same photo.
 * Falls back to rank-based index when id is missing.
 */
export function getRestaurantImageUrl(
  restaurantId: string,
  rank: number,
): string {
  const index =
    restaurantId.length > 0
      ? hashString(restaurantId) % PLACEHOLDER_IMAGES.length
      : (rank - 1) % PLACEHOLDER_IMAGES.length;
  return PLACEHOLDER_IMAGES[index];
}
