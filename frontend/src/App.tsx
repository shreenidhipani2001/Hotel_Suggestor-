import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiClientError,
  fetchCuisines,
  fetchHealth,
  fetchLocations,
  postRecommendations,
} from "./api/client";
import type { RecommendationResponse, UserPreferences } from "./types/api";
import { EmptyState } from "./components/EmptyState";
import { ErrorBanner } from "./components/ErrorBanner";
import { FallbackBanner } from "./components/FallbackBanner";
import { FeatureSection } from "./components/FeatureSection";
import { Footer } from "./components/Footer";
import { Header } from "./components/layout/Header";
import { MetaPanel } from "./components/MetaPanel";
import { PreferenceForm } from "./components/PreferenceForm";
import { QuickPrompts } from "./components/QuickPrompts";
import { RecommendationList } from "./components/RecommendationList";
import { SkeletonGrid } from "./components/SkeletonGrid";
import { SummaryPanel } from "./components/SummaryPanel";
import { IconClock } from "./components/icons";
import { logError, logInfo } from "./utils/log";
import "./App.css";

export default function App() {
  const [locations, setLocations] = useState<string[]>([]);
  const [cuisines, setCuisines] = useState<string[]>([]);
  const [metadataLoading, setMetadataLoading] = useState(true);
  const [metadataError, setMetadataError] = useState<string | null>(null);
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [restaurantCount, setRestaurantCount] = useState<number | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<RecommendationResponse | null>(null);
  const [vibeText, setVibeText] = useState("");
  const loadingSectionRef = useRef<HTMLElement>(null);

  const loadMetadata = useCallback(async () => {
    setMetadataLoading(true);
    setMetadataError(null);
    try {
      const health = await fetchHealth();
      setBackendHealthy(health.loaded);
      setRestaurantCount(health.count);

      if (!health.loaded) {
        setMetadataError(
          "Backend offline. Please start API or run: python scripts/ingest.py",
        );
        setLocations(["Bangalore"]);
        setCuisines(["Italian", "Chinese", "North Indian"]);
        return;
      }

      const [locList, cuisineList] = await Promise.all([
        fetchLocations(),
        fetchCuisines(),
      ]);
      setLocations(locList.length ? locList : ["Bangalore"]);
      setCuisines(
        cuisineList.length
          ? cuisineList
          : ["Italian", "Chinese", "North Indian"],
      );
    } catch (err) {
      logError("loadMetadata", err);
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Failed to load metadata from API";
      setMetadataError(message);
      setBackendHealthy(false);
      setLocations(["Bangalore"]);
      setCuisines(["Italian", "Chinese", "North Indian"]);
    } finally {
      setMetadataLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  useEffect(() => {
    if (loading && loadingSectionRef.current) {
      loadingSectionRef.current.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  }, [loading]);

  const handleSubmit = async (preferences: UserPreferences) => {
    setLoading(true);
    setError(null);
    setResponse(null);

    try {
      logInfo("submitRecommendations", preferences);
      const result = await postRecommendations(preferences);
      logInfo("recommendationsReceived", {
        count: result.recommendations.length,
        requestId: result.meta?.request_id,
      });
      setResponse(result);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      logError("submitRecommendations", err);
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to fetch recommendations",
      );
    } finally {
      setLoading(false);
    }
  };

  const showFallback =
    response?.meta?.llm_fallback === true ||
    response?.meta?.used_fallback === true;

  const showResults = response && !loading;
  const showLandingExtras = !showResults && !loading;

  return (
    <div className="app">
      <Header />

      <div className="bannerStack">
        {metadataError && (
          <ErrorBanner
            variant="warning"
            message={metadataError}
            onDismiss={() => setMetadataError(null)}
          />
        )}
        {error && !loading && (
          <ErrorBanner message={error} onDismiss={() => setError(null)} />
        )}
        {showResults && showFallback && <FallbackBanner />}
      </div>

      {!showResults && !loading && (
        <section className="hero">
          <h1 className="heroTitle">SavorAI</h1>
          <p className="heroSubtitle">
            Personalized restaurant picks, explained by AI.
          </p>
          <p className="heroMeta">
            <IconClock />
            {restaurantCount != null && backendHealthy
              ? `${restaurantCount.toLocaleString()}+ restaurants · AI Ranking via Groq`
              : "9k+ restaurants · AI Ranking via Groq"}
          </p>
        </section>
      )}

      {loading && (
        <section
          ref={loadingSectionRef}
          className="resultsSection loadingSection"
          aria-live="polite"
          aria-busy="true"
        >
          <SkeletonGrid />
        </section>
      )}

      {showResults && response.summary && (
        <section className="resultsTop">
          <SummaryPanel summary={response.summary} />
        </section>
      )}

      {!showResults && (
        <section
          className={loading ? "searchSection searchSectionLoading" : "searchSection"}
        >
          {metadataLoading ? (
            <p className="loadingMeta">Loading locations and cuisines…</p>
          ) : (
            <>
              <PreferenceForm
                locations={locations}
                cuisines={cuisines}
                loading={loading}
                onSubmit={(prefs) => void handleSubmit(prefs)}
                vibeText={vibeText}
              />
              {!loading && (
                <QuickPrompts
                  onSelect={setVibeText}
                  disabled={metadataLoading}
                />
              )}
            </>
          )}
        </section>
      )}

      {showResults && (
        <section className="resultsSection">
          {response.recommendations.length === 0 ? (
            <EmptyState
              message={
                typeof response.meta?.message === "string"
                  ? response.meta.message
                  : undefined
              }
            />
          ) : (
            <RecommendationList items={response.recommendations} />
          )}
          <MetaPanel meta={response.meta} />
          <div className="searchAgain">
            <button
              type="button"
              className="searchAgainBtn"
              onClick={() => setResponse(null)}
            >
              New search
            </button>
          </div>
        </section>
      )}

      {showLandingExtras && <FeatureSection />}

      <Footer />
    </div>
  );
}
