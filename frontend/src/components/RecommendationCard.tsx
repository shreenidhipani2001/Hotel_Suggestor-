import type { Recommendation } from "../types/api";
import { getRestaurantImageUrl } from "../utils/cardImage";
import { formatCost, formatCuisines } from "../utils/format";
import { IconSparkles, IconStar } from "./icons";
import styles from "./RecommendationCard.module.css";

interface RecommendationCardProps {
  item: Recommendation;
}

export function RecommendationCard({ item }: RecommendationCardProps) {
  const { restaurant, rank, explanation } = item;
  const metaLine = [
    formatCuisines(restaurant.cuisines),
    restaurant.area ?? restaurant.city,
  ]
    .filter(Boolean)
    .join(" · ");
  const imageUrl = getRestaurantImageUrl(restaurant.id, rank);

  return (
    <article className={styles.card}>
      <div className={styles.imageWrap}>
        <img
          className={styles.image}
          src={imageUrl}
          alt=""
          loading="lazy"
          decoding="async"
        />
        <span className={styles.rankBadge}>#{rank}</span>
        <span className={styles.ratingPill}>
          <IconStar size={12} />
          {restaurant.rating.toFixed(1)}
        </span>
      </div>

      <div className={styles.body}>
        <h3 className={styles.name}>{restaurant.name}</h3>
        <p className={styles.meta}>{metaLine}</p>
        <p className={styles.cost}>{formatCost(restaurant)}</p>

        <div className={styles.insight}>
          <div className={styles.insightLabel}>
            <IconSparkles size={14} />
            AI Insight
          </div>
          <p className={styles.insightText}>{explanation}</p>
        </div>
      </div>
    </article>
  );
}
