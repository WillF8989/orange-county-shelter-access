"""Checks the committed shelter coordinate dataset for completeness and basic validity."""
from pathlib import Path
import unittest
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
class ShelterSourceDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df=pd.read_csv(ROOT/"data/processed/shelters_geocoded.csv")
    def test_roster_counts_and_eligibility(self):
        self.assertEqual(len(self.df),14)
        self.assertEqual(int(self.df.general_public_eligible.sum()),11)
        self.assertEqual(int((~self.df.general_public_eligible).sum()),3)
    def test_coordinates_complete_and_in_county_bbox(self):
        self.assertFalse(self.df[["geocoded_lat","geocoded_lon"]].isna().any().any())
        self.assertTrue(self.df.geocoded_lat.between(28.2,28.8).all())
        self.assertTrue(self.df.geocoded_lon.between(-81.7,-80.9).all())
    def test_manual_coordinate_provenance_is_marked(self):
        row=self.df.loc[self.df.shelter_id=="OC-10"].iloc[0]
        self.assertEqual(row.match_type,"Manual coordinate")
        self.assertIn("manual",row.coordinate_note.lower())
if __name__=="__main__": unittest.main()
