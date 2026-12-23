-- Apply inside the loader transaction in the HotelBookingDemand database.
IF OBJECT_ID(N'dbo.booking_model_scores', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.booking_model_scores (
        source_row_id bigint NOT NULL,
        total_nights int NOT NULL CHECK (total_nights >= 0),
        p_cancel float NOT NULL CHECK (p_cancel BETWEEN 0 AND 1),
        risk_flag bit NOT NULL,
        predicted_adr float NOT NULL CHECK (predicted_adr >= 0),
        recorded_booked_value float NULL,
        recorded_cancellation_exposure float NULL,
        recorded_expected_value float NULL,
        estimated_booked_value float NOT NULL,
        estimated_cancellation_exposure float NOT NULL,
        estimated_expected_value float NOT NULL,
        cancellation_model_id varchar(32) NOT NULL,
        adr_model_id varchar(32) NOT NULL,
        model_version varchar(24) NOT NULL,
        snapshot_sha256 char(64) NOT NULL,
        training_cutoff date NOT NULL,
        scored_at_utc datetimeoffset(0) NOT NULL,
        score_scope varchar(32) NOT NULL CHECK (score_scope = 'retrospective_demo'),
        CONSTRAINT PK_booking_model_scores PRIMARY KEY (snapshot_sha256, model_version, source_row_id),
        CONSTRAINT FK_booking_model_scores_source FOREIGN KEY (source_row_id)
            REFERENCES dbo.hotel_bookings (source_row_id),
        CONSTRAINT CK_booking_model_scores_risk_flag CHECK (
            (p_cancel >= 0.23 AND risk_flag = 1) OR (p_cancel < 0.23 AND risk_flag = 0)
        )
    );
END;
GO

CREATE OR ALTER VIEW dbo.vw_booking_model_scores
AS
SELECT
    s.source_row_id,
    b.hotel,
    b.market_segment,
    b.distribution_channel,
    b.arrival_date,
    b.booking_date,
    s.total_nights,
    s.p_cancel,
    CAST(s.risk_flag AS int) AS risk_flag,
    s.predicted_adr,
    s.recorded_booked_value,
    s.recorded_cancellation_exposure,
    s.recorded_expected_value,
    s.estimated_booked_value,
    s.estimated_cancellation_exposure,
    s.estimated_expected_value,
    s.cancellation_model_id,
    s.adr_model_id,
    s.model_version,
    s.snapshot_sha256,
    s.training_cutoff,
    s.scored_at_utc,
    s.score_scope
FROM dbo.booking_model_scores AS s
INNER JOIN dbo.hotel_bookings AS b ON b.source_row_id = s.source_row_id;
GO
