import type { Recommendation } from "../types/api";
import { RecommendationCard } from "./RecommendationCard";
import styles from "./RecommendationList.module.css";

interface RecommendationListProps {
  items: Recommendation[];
  totalCount?: number;
}

export function RecommendationList({ items, totalCount }: RecommendationListProps) {
  const sorted = [...items].sort((a, b) => a.rank - b.rank);
  const hidden = totalCount != null && totalCount > sorted.length ? totalCount - sorted.length : 0;

  return (
    <div className={styles.wrap}>
      <div className={styles.scrollOuter}>
      <div className={styles.scroll}>
        {sorted.map((item) => (
          <RecommendationCard key={item.restaurant.id} item={item} />
        ))}
        {hidden > 0 && (
          <div className={styles.moreCard}>
            <span className={styles.moreDots}>•••</span>
            <p>View {hidden} more restaurant{hidden === 1 ? "" : "s"} matching your preferences</p>
            <button type="button" className={styles.moreBtn} disabled title="Increase # Results in search">
              See Full List
            </button>
          </div>
        )}
      </div>
      </div>
    </div>
  );
}
