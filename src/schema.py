RAW_COLUMNS = [
    "hotel",
    "is_canceled",
    "lead_time",
    "arrival_date_year",
    "arrival_date_month",
    "arrival_date_week_number",
    "arrival_date_day_of_month",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
    "meal",
    "country",
    "market_segment",
    "distribution_channel",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "reserved_room_type",
    "assigned_room_type",
    "booking_changes",
    "deposit_type",
    "agent",
    "company",
    "days_in_waiting_list",
    "customer_type",
    "adr",
    "required_car_parking_spaces",
    "total_of_special_requests",
    "reservation_status",
    "reservation_status_date"
]


CLEANING_COLUMNS = [
    "company_missing",
    "agent_missing",
    "children_missing",
    "country_missing",
    "negative_adr_flag",
    "extreme_adr_flag",
    "adr_for_analysis",
    "zero_guests_flag",
    "zero_adults_flag",
    "zero_nights_flag",
    "source_row_id"
]


FEATURE_COLUMNS = [
    "arrival_date",
    "booking_date",
    "arrival_iso_year",
    "arrival_iso_week",
    "total_guests",
    "total_nights",
    "expected_checkout_date",
    "checkout_date_mismatch_flag",
    "lead_time_group",
    "booked_value_proxy",
    "canceled_value_proxy",
    "stayed_value_proxy"
]


PREPARED_COLUMNS = (
    RAW_COLUMNS
    + CLEANING_COLUMNS
    + FEATURE_COLUMNS
)

ORIGINAL_INTEGER_COLUMNS = [
    "is_canceled",
    "lead_time",
    "arrival_date_year",
    "arrival_date_week_number",
    "arrival_date_day_of_month",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "babies",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "booking_changes",
    "days_in_waiting_list",
    "required_car_parking_spaces",
    "total_of_special_requests"
]


ORIGINAL_STRING_COLUMNS = [
    "hotel",
    "arrival_date_month",
    "meal",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "assigned_room_type",
    "deposit_type",
    "customer_type",
    "reservation_status",
    "reservation_status_date"
]


FLAG_COLUMNS = [
    "company_missing",
    "agent_missing",
    "children_missing",
    "country_missing",
    "negative_adr_flag",
    "extreme_adr_flag",
    "zero_guests_flag",
    "zero_adults_flag",
    "zero_nights_flag",
    "checkout_date_mismatch_flag"
]


NULLABLE_INTEGER_COLUMNS = [
    "company",
    "agent",
    "children",
    "total_guests",
    "total_nights"
]


NULLABLE_FLOAT_COLUMNS = [
    "adr_for_analysis",
    "booked_value_proxy",
    "canceled_value_proxy",
    "stayed_value_proxy"
]


DATETIME_COLUMNS = [
    "arrival_date",
    "booking_date",
    "expected_checkout_date"
]


EXACT_DTYPES = {
    "country": "string",
    "adr": "float64",
    "source_row_id": "int64",
    "arrival_iso_year": "UInt32",
    "arrival_iso_week": "UInt32",
    "lead_time_group": "category",
    **{
        column: "int8"
        for column in FLAG_COLUMNS
    },
    **{
        column: "Int64"
        for column in NULLABLE_INTEGER_COLUMNS
    },
    **{
        column: "Float64"
        for column in NULLABLE_FLOAT_COLUMNS
    }
}

NULLABLE_COLUMNS = [
    "company",
    "agent",
    "children",
    "adr_for_analysis",
    "total_guests",
    "booked_value_proxy",
    "canceled_value_proxy",
    "stayed_value_proxy"
]

NON_NULLABLE_COLUMNS = [
    column
    for column in PREPARED_COLUMNS
    if column not in NULLABLE_COLUMNS
]

EXPECTED_LEAD_TIME_CATEGORIES = [
    "0-7",
    "8-30",
    "31-90",
    "91-180",
    "181+"
]
