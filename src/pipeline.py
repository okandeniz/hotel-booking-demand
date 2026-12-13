import pandas as pd

from src.data_cleaning import clean_bookings
from src.feature_engineering import engineer_features


def prepare_bookings(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare raw bookings for analytical use."""

    cleaned = clean_bookings(df)

    featured = engineer_features(cleaned)

    return featured
