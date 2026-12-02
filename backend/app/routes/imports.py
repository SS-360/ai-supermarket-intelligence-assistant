"""Admin CSV data import routes (strictly tagged as real supermarket data)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..config import get_settings
from ..database import get_db
from ..models import ImportLog, User
from ..schemas import ImportReportResponse
from ..services.audit_service import log_audit_event
from ..services.csv_import_service import import_products_csv, import_sales_csv

router = APIRouter(prefix="/api/imports", tags=["CSV Data Import"])
settings = get_settings()


def _validate_csv_upload(file: UploadFile, content: bytes) -> None:
    name = (file.filename or "").lower()
    if not name.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds 5 MB limit.")


@router.post("/products", response_model=ImportReportResponse)
async def upload_products_csv(
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content = await file.read()
    _validate_csv_upload(file, content)
    try:
        report = import_products_csv(
            db,
            csv_bytes=content,
            filename=file.filename or "products.csv",
            uploaded_by=admin.id,
            data_source="real",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    log_audit_event(
        db,
        action="CSV_IMPORT_PRODUCTS",
        entity_type="import",
        entity_id=report.import_id,
        user_id=admin.id,
        details=f"{report.filename}: inserted={report.inserted_rows}, dup={report.skipped_duplicates}, invalid={report.invalid_rows}",
    )
    db.commit()
    return report


@router.post("/sales", response_model=ImportReportResponse)
async def upload_sales_csv(
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content = await file.read()
    _validate_csv_upload(file, content)
    try:
        report = import_sales_csv(
            db,
            csv_bytes=content,
            filename=file.filename or "sales.csv",
            uploaded_by=admin.id,
            data_source="real",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    log_audit_event(
        db,
        action="CSV_IMPORT_SALES",
        entity_type="import",
        entity_id=report.import_id,
        user_id=admin.id,
        details=f"{report.filename}: inserted={report.inserted_rows}, dup={report.skipped_duplicates}, invalid={report.invalid_rows}",
    )
    db.commit()
    return report


@router.get("/logs")
def list_import_logs(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = db.query(ImportLog).order_by(desc(ImportLog.created_at), desc(ImportLog.id)).limit(30).all()
    return [
        {
            "id": l.id,
            "import_type": l.import_type,
            "filename": l.filename,
            "total_rows": l.total_rows,
            "inserted_rows": l.inserted_rows,
            "skipped_duplicates": l.skipped_duplicates,
            "invalid_rows": l.invalid_rows,
            "error_summary": l.error_summary,
            "data_source": l.data_source,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
