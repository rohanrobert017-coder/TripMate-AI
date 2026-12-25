"""
TripMate AI - ML-Based Recommendation Agent

Uses scikit-learn (TF-IDF vectorization + cosine similarity) on the local
travel CSV datasets to rank attractions and hotels matching the user's
preference profile. Fitted models are saved with joblib in models/.
"""

from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from utils.data_loader import TravelDataStore


class RecommendationAgent:
    """Ranks attractions and hotels using TF-IDF + cosine similarity."""

    name = "Recommendation Agent"

    def __init__(self, data_store: TravelDataStore, models_dir: Path | str):
        self.data_store = data_store
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._attractions_artifact_path = self.models_dir / "attractions_tfidf.joblib"
        self._hotels_artifact_path = self.models_dir / "hotels_tfidf.joblib"

        self._attr_vectorizer: TfidfVectorizer | None = None
        self._attr_matrix = None
        self._hotel_vectorizer: TfidfVectorizer | None = None
        self._hotel_matrix = None

    @staticmethod
    def _build_corpus(df, columns: list[str]) -> list[str]:
        return (
            df[columns]
            .fillna("")
            .astype(str)
            .agg(" ".join, axis=1)
            .str.lower()
            .tolist()
        )

    def _load_or_train(
        self,
        artifact_path: Path,
        corpus: list[str],
    ) -> tuple[TfidfVectorizer, Any, bool]:
        """
        Load a cached TF-IDF vectorizer & matrix from disk if it matches the
        current dataset size; otherwise train a fresh model and save it.
        """
        if artifact_path.exists():
            try:
                saved = joblib.load(artifact_path)
                if saved.get("row_count") == len(corpus):
                    return saved["vectorizer"], saved["matrix"], True
            except Exception:
                # If the cached artifact is incompatible, rebuild it cleanly.
                pass

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(corpus)
        joblib.dump(
            {"row_count": len(corpus), "vectorizer": vectorizer, "matrix": matrix},
            artifact_path,
        )
        return vectorizer, matrix, False

    def ensure_models_ready(self) -> dict[str, bool]:
        """Ensure both TF-IDF models are loaded or trained and persisted."""
        attr_corpus = self._build_corpus(
            self.data_store.attractions, ["name", "category", "description", "tags"]
        )
        (
            self._attr_vectorizer,
            self._attr_matrix,
            attr_loaded,
        ) = self._load_or_train(self._attractions_artifact_path, attr_corpus)

        hotel_corpus = self._build_corpus(
            self.data_store.hotels, ["name", "tier", "description", "tags"]
        )
        (
            self._hotel_vectorizer,
            self._hotel_matrix,
            hotel_loaded,
        ) = self._load_or_train(self._hotels_artifact_path, hotel_corpus)

        return {
            "attractions_model_cached": attr_loaded,
            "hotels_model_cached": hotel_loaded,
        }

    def recommend(
        self,
        preference_profile: dict[str, Any],
        max_attractions: int = 10,
    ) -> dict[str, Any]:
        """Rank destination attractions and hotels for the given preference profile."""
        model_cache_status = self.ensure_models_ready()

        destination = preference_profile["destination"].strip().lower()
        query_text = preference_profile.get("search_query", "culture sightseeing")
        hotel_query_text = preference_profile.get("hotel_search_query", "mid")

        # --- Rank Attractions ---
        attr_df = self.data_store.attractions
        attr_mask = attr_df["destination"].str.lower() == destination
        attr_indices = np.flatnonzero(attr_mask.to_numpy())

        ranked_attractions: list[dict[str, Any]] = []
        if len(attr_indices) > 0:
            query_vec = self._attr_vectorizer.transform([query_text])
            sims = cosine_similarity(query_vec, self._attr_matrix[attr_indices]).flatten()

            dest_attr = attr_df.iloc[attr_indices].copy()
            dest_attr["similarity_score"] = sims
            # Gentle combined score: 75% content similarity + 25% normalized rating
            dest_attr["rank_score"] = (
                0.75 * dest_attr["similarity_score"] + 0.25 * (dest_attr["rating"] / 5.0)
            )
            dest_attr = dest_attr.sort_values(
                by=["rank_score", "rating"], ascending=[False, False]
            ).head(max_attractions)

            for _, row in dest_attr.iterrows():
                ranked_attractions.append(
                    {
                        "attraction_id": row["attraction_id"],
                        "name": row["name"],
                        "category": row["category"],
                        "description": row["description"],
                        "tags": row["tags"].split(),
                        "estimated_cost_usd": float(row["estimated_cost_usd"]),
                        "duration_hours": float(row["duration_hours"]),
                        "rating": float(row["rating"]),
                        "best_time": row["best_time"],
                        "similarity_score": round(float(row["similarity_score"]), 4),
                        "rank_score": round(float(row["rank_score"]), 4),
                    }
                )

        # --- Rank Hotels ---
        hotel_df = self.data_store.hotels
        hotel_mask = hotel_df["destination"].str.lower() == destination
        hotel_indices = np.flatnonzero(hotel_mask.to_numpy())

        ranked_hotels: list[dict[str, Any]] = []
        if len(hotel_indices) > 0:
            hotel_vec = self._hotel_vectorizer.transform([hotel_query_text])
            h_sims = cosine_similarity(
                hotel_vec, self._hotel_matrix[hotel_indices]
            ).flatten()

            dest_hotels = hotel_df.iloc[hotel_indices].copy()
            dest_hotels["similarity_score"] = h_sims
            dest_hotels["rank_score"] = (
                0.70 * dest_hotels["similarity_score"]
                + 0.30 * (dest_hotels["rating"] / 5.0)
            )
            dest_hotels = dest_hotels.sort_values(
                by=["rank_score", "rating"], ascending=[False, False]
            )

            for _, row in dest_hotels.iterrows():
                ranked_hotels.append(
                    {
                        "hotel_id": row["hotel_id"],
                        "name": row["name"],
                        "tier": row["tier"],
                        "nightly_rate_usd": float(row["nightly_rate_usd"]),
                        "rating": float(row["rating"]),
                        "tags": row["tags"].split(),
                        "description": row["description"],
                        "similarity_score": round(float(row["similarity_score"]), 4),
                        "rank_score": round(float(row["rank_score"]), 4),
                    }
                )

        return {
            "agent": self.name,
            "destination": preference_profile["destination"],
            "model_info": {
                "algorithm": "TF-IDF + Cosine Similarity (scikit-learn)",
                "models_dir": str(self.models_dir),
                **model_cache_status,
            },
            "data_source": "local_sample_dataset",
            "attractions": ranked_attractions,
            "hotels": ranked_hotels,
        }
