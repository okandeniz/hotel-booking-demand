"""Streamlit entry point for the local booking review workspace."""

from datetime import date

import streamlit as st
from pydantic import ValidationError

from app.demo_inputs import INPUT_FIELDS, load_random_pool, random_booking
from app.scoring_service import BookingInput, load_available_models, predict
from src.booking_scoring import value_proxies
from src.frozen_snapshot import PREPARED_CSV


DEFAULTS = dict.fromkeys(INPUT_FIELDS)
DEFAULTS.update(
    hotel="", meal="", reserved_room_type="", market_segment="", distribution_channel="",
)
LABELS = {
    "arrival_date": "Arrival date", "lead_time": "Lead time (days)",
    "stays_in_weekend_nights": "Weekend nights", "stays_in_week_nights": "Weekday nights",
    "adults": "Adults", "children": "Children (optional)", "babies": "Babies",
    "hotel": "Hotel", "meal": "Meal plan", "reserved_room_type": "Reserved room type",
    "market_segment": "Market segment", "distribution_channel": "Distribution channel",
}


@st.cache_resource
def local_models():
    return load_available_models()


@st.cache_data(show_spinner=False)
def local_pool(path, revision):
    # The path and file revision invalidate the in-process cache on replacement.
    return load_random_pool(path)


def update_inputs(values):
    st.session_state.update(values)
    st.session_state.pop("last_score", None)


def fill_inputs(pool):
    update_inputs(random_booking(pool).model_dump())


def input_controls():
    with st.container(border=True):
        st.subheader("Booking inputs")
        st.date_input(
            LABELS["arrival_date"], value=None, key="arrival_date",
            min_value=date(1900, 1, 1), max_value=date(2100, 12, 31),
        )
        left, right = st.columns(2)
        with left:
            for field in ("lead_time", "stays_in_weekend_nights", "adults"):
                st.number_input(LABELS[field], value=None, min_value=0, step=1, key=field)
        with right:
            for field in ("stays_in_week_nights", "children", "babies"):
                st.number_input(LABELS[field], value=None, min_value=0, step=1, key=field)
        left, right = st.columns(2)
        with left:
            for field in ("hotel", "reserved_room_type", "distribution_channel"):
                st.text_input(LABELS[field], max_chars=64, key=field)
        with right:
            for field in ("meal", "market_segment"):
                st.text_input(LABELS[field], max_chars=64, key=field)


def render_results(results, booking):
    cancellation, adr = results.get("cancellation"), results.get("adr")
    if cancellation:
        st.metric("Cancellation probability", f"{cancellation.p_cancel:.1%}")
        verdict = "Flagged for review" if cancellation.risk_flag else "Below review threshold"
        st.caption(f"{verdict} · Frozen threshold {cancellation.threshold:.0%}")
    if adr:
        st.metric("Estimated historical ADR", f"{adr.predicted_adr:,.2f}")
        st.caption("Daily rate · currency unconfirmed")
    if cancellation and adr:
        nights = booking.stays_in_week_nights + booking.stays_in_weekend_nights
        booked, exposure, expected = value_proxies(cancellation.p_cancel, adr.predicted_adr, nights)
        st.markdown("#### Estimated booking values")
        st.caption(f"Based on {nights} booked nights and estimated historical ADR.")
        st.metric("Booked value proxy", f"{booked:,.2f}")
        st.metric("Cancellation exposure proxy", f"{exposure:,.2f}")
        st.metric("Expected booking value proxy", f"{expected:,.2f}")
        st.caption("These proxies use separate risk and rate estimates. Realized revenue and intervention effects are unobserved.")


def main():
    st.set_page_config(page_title="Hotel Booking Demand", layout="wide", initial_sidebar_state="auto")
    st.markdown(
        """<style>
        div[data-testid="stMetric"] {
            background: #F2F0F3;
            border-radius: .65rem;
            padding: .65rem .85rem;
            margin-bottom: .25rem;
        }
        </style>""",
        unsafe_allow_html=True,
    )
    st.title("Booking review")
    st.caption("Hotel Booking Demand · Retrospective demonstration · 2015–2017 snapshot")
    models, statuses = local_models()
    with st.sidebar:
        st.header("Model availability")
        for track, label in (("cancellation", "Cancellation risk"), ("adr", "Historical ADR")):
            status = statuses[track]
            ready = status["status"] == "ready"
            st.markdown(f"**{label}** · {'Ready' if ready else 'Unavailable'}")
            st.caption(f"{status['model_id']} · v{status['model_version']}")
            if ready:
                st.caption(
                    "Raw probability with unverified calibration." if track == "cancellation"
                    else "Underprediction observed on the final cohort."
                )
            else:
                st.caption(status["reason"])
        st.divider()
        for track, label in (("forecast", "Weekly demand"), ("segmentation", "Booking profiles")):
            st.markdown(f"**{label}** · Research NO-GO")
            st.caption(statuses[track]["reason"])
        st.divider()
        st.caption("Point-in-time feature availability was unverified. Live use has no approval.")

    for field, value in DEFAULTS.items():
        st.session_state.setdefault(field, value)
    try:
        file = PREPARED_CSV.stat()
        pool = local_pool(PREPARED_CSV, (file.st_size, file.st_mtime_ns, file.st_ctime_ns))
    except (OSError, ValueError):
        pool = None

    left, right = st.columns([3, 2], gap="large")
    with left:
        random_action, reset_action, predict_action = st.columns(3)
        with random_action:
            st.button("Random Fill", on_click=fill_inputs, args=(pool,), disabled=pool is None)
        with reset_action:
            st.button("Reset", on_click=update_inputs, args=(DEFAULTS,))
        with predict_action:
            submit = st.button("Predict", type="primary", disabled=not models)
        if pool is None:
            st.caption("Random Fill unavailable. Place the matching prepared CSV in data/processed/ and reload.")
        input_controls()

    current = {field: st.session_state[field] for field in INPUT_FIELDS}
    with right, st.container(border=True):
        st.subheader("Results")
        if submit:
            st.session_state.pop("last_score", None)
            try:
                booking = BookingInput.model_validate(current)
            except ValidationError as exc:
                fields = [LABELS[error["loc"][0]] for error in exc.errors()]
                st.error(f"Check these booking inputs: {', '.join(fields)}.")
            else:
                try:
                    with st.spinner("Scoring booking…"):
                        results = {track: predict(track, model, booking) for track, model in models.items()}
                except Exception:
                    st.error("Scoring failed. Check the local model packages and restart the demo.")
                else:
                    st.session_state.last_score = (current, booking, results)
        last = st.session_state.get("last_score")
        if last and last[0] == current:
            render_results(last[2], last[1])
        elif not models:
            st.info("Build the local model packages to enable scoring.")
        elif not submit:
            st.caption("Enter booking details or use Random Fill, then select Predict.")


main()
