from typing import Literal
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel


class AnalysisRequest(BaseModel):
    analysisId: UUID
    exercise: Literal["SQUAT"]
    view: Literal["SIDE"]
    trackedSide: Literal["LEFT", "RIGHT"]
    videoUrl: AnyHttpUrl
