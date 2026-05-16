from pydantic import BaseModel, Field


class DataFrameQueryFileResponse(BaseModel):
    model: str
    source_type: str
    source_name: str
    question: str
    answer: str
    dataframe_rows: int
    dataframe_columns: int
    columns: list[str]
    preview_rows: list[dict]
    intermediate_steps: list[dict]
    generated_python_steps: list[str]


class DataFrameSheetQueryRequest(BaseModel):
    sheet_url: str = Field(..., min_length=5, max_length=4000)
    question: str = Field(..., min_length=1, max_length=4000)
    worksheet: str | None = Field(default=None, max_length=200)
    cell_range: str | None = Field(default=None, max_length=100)
    max_preview_rows: int = Field(default=20, ge=1, le=200)
