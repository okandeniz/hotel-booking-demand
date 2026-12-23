import numpy as np
import pandas as pd

def get_forecast_history(
    series: pd.Series,
    origin: pd.Timestamp,
    min_history: int = 52
) -> pd.Series:

    origin = pd.Timestamp(origin)

    if origin.day_of_week != 0 or origin != origin.normalize():
        raise ValueError("Forecast origin must be a Monday.")

    if not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError("Series must have a DatetimeIndex.")

    history = series.loc[series.index < origin].sort_index()

    if history.empty:
        raise ValueError("No historical observations available.")

    expected_index = pd.date_range(
        start=history.index.min(),
        end=origin - pd.Timedelta(weeks=1),
        freq="W-MON"
    )

    if not history.index.equals(expected_index):
        raise ValueError("Historical series has missing or irregular weeks.")

    if len(history) < min_history:
        raise ValueError("Insufficient forecast history.")

    values = history.to_numpy(dtype=float)

    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Historical targets must be finite and nonnegative.")

    return history

def baseline_forecasts(
    history: pd.Series,
    origin: pd.Timestamp
) -> pd.DataFrame:

    target_weeks = pd.date_range(
        start=origin,
        periods=4,
        freq="W-MON"
    )

    seasonal_weeks = target_weeks - pd.Timedelta(weeks=52)

    return pd.DataFrame(
        {
            "NAIVE": np.repeat(history.iloc[-1], 4),
            "MA_4": np.repeat(history.iloc[-4:].mean(), 4),
            "SNAIVE_52": history.loc[seasonal_weeks].to_numpy()
        },
        index=target_weeks
    ).rename_axis("target_week")

def make_direct_features(
    series: pd.Series,
    origin: pd.Timestamp,
    hotel: str
) -> pd.DataFrame:

    origin = pd.Timestamp(origin)

    history = get_forecast_history(
        series,
        origin,
        min_history=8
    )

    target_weeks = pd.date_range(
        origin,
        periods=4,
        freq="W-MON"
    )

    calendar_phase = (
        2 * np.pi
        * (target_weeks.day_of_year - 1)
        / 365.2425
    )

    return pd.DataFrame({
        "hotel": hotel,
        "origin": origin,
        "target_week": target_weeks,
        "horizon": [1, 2, 3, 4],
        "lag_1": history.iloc[-1],
        "lag_2": history.iloc[-2],
        "lag_4": history.iloc[-4],
        "lag_8": history.iloc[-8],
        "rolling_mean_4": history.iloc[-4:].mean(),
        "rolling_mean_8": history.iloc[-8:].mean(),
        "rolling_std_4": history.iloc[-4:].std(ddof=0),
        "calendar_sin": np.sin(calendar_phase),
        "calendar_cos": np.cos(calendar_phase)
    })

def build_direct_training_set(
    series: pd.Series,
    origin: pd.Timestamp,
    hotel: str
) -> pd.DataFrame:

    history = get_forecast_history(
        series,
        origin,
        min_history=52
    )

    training_frames = []

    for historical_origin in history.index[8:]:

        features = make_direct_features(
            history,
            historical_origin,
            hotel
        )

        eligible = features.loc[
            features["target_week"].lt(origin)
        ].copy()

        eligible["target"] = eligible["target_week"].map(history)

        training_frames.append(eligible)

    return pd.concat(
        training_frames,
        ignore_index=True
    )
