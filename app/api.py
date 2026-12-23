"""FastAPI entry point for the local booking-score demonstration."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.scoring_service import ADRScore, BookingInput, CancellationScore, REJECTED, load_available_models, predict
from src.booking_scoring import MODEL_DIR, SCOPE


def create_app(model_directory=MODEL_DIR):
    @asynccontextmanager
    async def lifespan(application):
        application.state.models, application.state.statuses = load_available_models(model_directory)
        yield

    application = FastAPI(
        title="Hotel Booking Demand", version="1.0.0", lifespan=lifespan,
        description="Local retrospective cancellation risk and historical ADR estimates.",
    )

    @application.exception_handler(RequestValidationError)
    async def validation_error(_request, exception):
        detail = [
            {field: error[field] for field in ("loc", "type", "msg")}
            for error in exception.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @application.get("/health")
    def health():
        return {
            "status": "ok", "scope": SCOPE,
            "ready": len(application.state.models) == 2, "models": application.state.statuses,
        }

    def score(track, booking):
        model = application.state.models.get(track)
        if model is None:
            raise HTTPException(status_code=503, detail=application.state.statuses[track])
        try:
            return predict(track, model, booking)
        except Exception:
            raise HTTPException(
                status_code=500, detail={"status": "scoring_error", "model": track},
            ) from None

    @application.post("/predict/cancellation", response_model=CancellationScore)
    @application.post("/predict", response_model=CancellationScore, include_in_schema=False)
    def cancellation(booking: BookingInput):
        return score("cancellation", booking)

    @application.post("/predict/adr", response_model=ADRScore)
    def adr(booking: BookingInput):
        return score("adr", booking)

    @application.post("/predict/forecast")
    def forecast():
        raise HTTPException(status_code=503, detail=REJECTED["forecast"])

    @application.post("/predict/segmentation")
    def segmentation():
        raise HTTPException(status_code=503, detail=REJECTED["segmentation"])

    return application


app = create_app()
