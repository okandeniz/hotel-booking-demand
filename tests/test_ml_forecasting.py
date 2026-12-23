import numpy as np
import pandas as pd
import pytest

from src.ml_forecasting import (
    get_forecast_history,
    baseline_forecasts,
    make_direct_features,
    build_direct_training_set
)

@pytest.fixture
def weekly_series():
    return pd.Series(
        np.arange(1, 57, dtype=float),
        index=pd.date_range(
            "2015-07-06",
            periods=56,
            freq="W-MON"
        )
    )

def test_forecast_history_excludes_future(weekly_series):
    origin = weekly_series.index[52]

    history = get_forecast_history(weekly_series, origin)

    assert len(history) == 52
    assert history.index.max() < origin
    assert history.iloc[-1] == 52

def test_missing_week_is_rejected(weekly_series):
    origin = weekly_series.index[52]
    incomplete = weekly_series.drop(weekly_series.index[10])

    with pytest.raises(ValueError, match="missing or irregular"):
        get_forecast_history(incomplete, origin)

def test_baseline_forecast_values_and_horizons(weekly_series):
    origin = weekly_series.index[52]

    history = get_forecast_history(weekly_series, origin)
    forecasts = baseline_forecasts(history, origin)

    assert forecasts.index[0] == origin
    assert forecasts.index[-1] == origin + pd.Timedelta(weeks=3)

    np.testing.assert_array_equal(
        forecasts["NAIVE"],
        [52, 52, 52, 52]
    )

    np.testing.assert_array_equal(
        forecasts["MA_4"],
        [50.5, 50.5, 50.5, 50.5]
    )

    np.testing.assert_array_equal(
        forecasts["SNAIVE_52"],
        [1, 2, 3, 4]
    )

def test_direct_features_ignore_future_values(weekly_series):

    origin = weekly_series.index[52]

    original = make_direct_features(
        weekly_series,
        origin,
        "City Hotel"
    )

    modified = weekly_series.copy()
    modified.loc[modified.index >= origin] = 99999

    updated = make_direct_features(
        modified,
        origin,
        "City Hotel"
    )

    pd.testing.assert_frame_equal(original, updated)

    assert original["lag_1"].eq(52).all()
    assert original["lag_2"].eq(51).all()
    assert original["rolling_mean_4"].eq(50.5).all()


def test_direct_training_targets_are_available(weekly_series):

    origin = weekly_series.index[52]

    train = build_direct_training_set(
        weekly_series,
        origin,
        "City Hotel"
    )

    assert len(train) == 170
    assert train["target_week"].lt(origin).all()
    assert train["origin"].le(train["target_week"]).all()

    expected_targets = train["target_week"].map(weekly_series)

    np.testing.assert_array_equal(
        train["target"],
        expected_targets
    )
