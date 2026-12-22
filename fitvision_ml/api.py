from contextlib import asynccontextmanager
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from fitvision_ml.config import get_token
from fitvision_ml.schemas import AnalysisRequest
from fitvision_ml.storage import TaskConflictError, init_db, save_task


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.token = get_token()
    init_db()
    yield


app = FastAPI(title="FitVision ML", lifespan=lifespan)


def check_token(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
):
    expected = request.app.state.token.get_secret_value()
    if credentials is None or not compare_digest(
        credentials.credentials.encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing token",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/internal/analyses", status_code=202, dependencies=[Depends(check_token)])
def create_analysis(task: AnalysisRequest):
    try:
        save_task(task)
    except TaskConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    return {"analysisId": task.analysisId, "status": "ACCEPTED"}
