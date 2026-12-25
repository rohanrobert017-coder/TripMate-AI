"""
TripMate AI - Dataset Loading Utilities

Loads the sample CSV datasets from data/ using pandas so every agent can work
with clean, consistent DataFrames.
"""

from pathlib import Path

import pandas as pd


class TravelDataStore:
    """Loads and provides read-only access to TripMate AI CSV datasets."""

    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self._destinations: pd.DataFrame | None = None
        self._attractions: pd.DataFrame | None = None
        self._hotels: pd.DataFrame | None = None

    def _read_csv(self, filename: str) -> pd.DataFrame:
        file_path = self.data_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Required dataset not found: {file_path}")
        return pd.read_csv(file_path)

    @property
    def destinations(self) -> pd.DataFrame:
        if self._destinations is None:
            df = self._read_csv("destinations.csv")
            df["name"] = df["name"].astype(str).str.strip()
            df["tags"] = df["tags"].fillna("").astype(str)
            df["description"] = df["description"].fillna("").astype(str)
            self._destinations = df
        return self._destinations

    @property
    def attractions(self) -> pd.DataFrame:
        if self._attractions is None:
            df = self._read_csv("attractions.csv")
            df["destination"] = df["destination"].astype(str).str.strip()
            df["tags"] = df["tags"].fillna("").astype(str)
            df["description"] = df["description"].fillna("").astype(str)
            df["estimated_cost_usd"] = pd.to_numeric(
                df["estimated_cost_usd"], errors="coerce"
            ).fillna(0.0)
            df["duration_hours"] = pd.to_numeric(
                df["duration_hours"], errors="coerce"
            ).fillna(2.0)
            df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(4.0)
            self._attractions = df
        return self._attractions

    @property
    def hotels(self) -> pd.DataFrame:
        if self._hotels is None:
            df = self._read_csv("hotels.csv")
            df["destination"] = df["destination"].astype(str).str.strip()
            df["tags"] = df["tags"].fillna("").astype(str)
            df["description"] = df["description"].fillna("").astype(str)
            df["nightly_rate_usd"] = pd.to_numeric(
                df["nightly_rate_usd"], errors="coerce"
            ).fillna(0.0)
            df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(4.0)
            self._hotels = df
        return self._hotels

    def list_destination_names(self) -> list[str]:
        """Return available destination names sorted alphabetically."""
        return sorted(self.destinations["name"].tolist())

    def get_destination_row(self, destination: str) -> dict | None:
        """Look up a destination case-insensitively."""
        target = destination.strip().lower()
        matches = self.destinations[self.destinations["name"].str.lower() == target]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()
