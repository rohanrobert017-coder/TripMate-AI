"""
Unit tests for TripMate AI data loading and input validation utilities.
"""

import unittest

from config import BaseConfig
from utils.data_loader import TravelDataStore
from utils.validators import validate_trip_request


class TestTravelDataStore(unittest.TestCase):
    def setUp(self):
        self.store = TravelDataStore(BaseConfig.DATA_DIR)

    def test_loads_all_datasets(self):
        self.assertGreaterEqual(len(self.store.destinations), 6)
        self.assertGreaterEqual(len(self.store.attractions), 30)
        self.assertGreaterEqual(len(self.store.hotels), 18)

    def test_destination_lookup_case_insensitive(self):
        names = self.store.list_destination_names()
        self.assertIn("Paris", names)
        row = self.store.get_destination_row("tokyo")
        self.assertIsNotNone(row)
        self.assertEqual(row["country"], "Japan")
        self.assertIsNone(self.store.get_destination_row("Atlantis"))


class TestValidators(unittest.TestCase):
    def setUp(self):
        self.destinations = ["Paris", "Tokyo", "Bali"]

    def test_valid_request(self):
        cleaned, errors = validate_trip_request(
            {
                "destination": "tokyo",
                "days": 4,
                "budget": 1200,
                "interests": "food, temples",
                "travelers": 2,
                "pace": "balanced",
                "group_type": "couple",
                "start_date": "2026-10-10",
            },
            available_destinations=self.destinations,
        )
        self.assertEqual(errors, [])
        self.assertEqual(cleaned["destination"], "Tokyo")
        self.assertEqual(cleaned["interests"], ["food", "temples"])
        self.assertEqual(cleaned["days"], 4)

    def test_invalid_request_collects_errors(self):
        cleaned, errors = validate_trip_request(
            {
                "destination": "Mars",
                "days": 0,
                "budget": -50,
                "pace": "warp",
                "start_date": "10-10-2026",
            },
            available_destinations=self.destinations,
        )
        self.assertIsNone(cleaned)
        self.assertEqual(len(errors), 5)


if __name__ == "__main__":
    unittest.main()
