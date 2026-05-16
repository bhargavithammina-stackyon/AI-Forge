from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.core.security import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.dataframe_agent import DataFrameQueryFileResponse, DataFrameSheetQueryRequest
from app.services.dataframe_agent_service import dataframe_agent_service

router = APIRouter()


@router.get("/api/dataframe/config")
async def get_dataframe_config(
    user: AuthUser = Depends(get_current_user),
) -> dict:
    _ = user
    email = dataframe_agent_service._service_account_email()
    return {"service_account_email": email}


@router.post("/api/dataframe/query/file", response_model=DataFrameQueryFileResponse)
async def query_dataframe_from_file(
    question: str = Form(...),
    file: UploadFile = File(...),
    max_preview_rows: int = Form(default=20),
    user: AuthUser = Depends(get_current_user),
) -> DataFrameQueryFileResponse:
    _ = user
    try:
        if max_preview_rows < 1 or max_preview_rows > 200:
            raise ValueError("max_preview_rows must be between 1 and 200")

        filename = file.filename or "upload.csv"
        file_bytes = await file.read()
        result = await dataframe_agent_service.ask_from_uploaded_file(
            filename=filename,
            file_bytes=file_bytes,
            question=question,
            max_preview_rows=max_preview_rows,
        )
        return DataFrameQueryFileResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DataFrame file query failed: {exc}") from exc


@router.post("/api/dataframe/query/sheet", response_model=DataFrameQueryFileResponse)
async def query_dataframe_from_google_sheet(
    payload: DataFrameSheetQueryRequest,
    user: AuthUser = Depends(get_current_user),
) -> DataFrameQueryFileResponse:
    _ = user
    try:
        result = await dataframe_agent_service.ask_from_google_sheet(
            sheet_url_or_id=payload.sheet_url,
            question=payload.question,
            worksheet=payload.worksheet,
            cell_range=payload.cell_range,
            max_preview_rows=payload.max_preview_rows,
        )
        return DataFrameQueryFileResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Google Sheet query failed: {exc}") from exc
