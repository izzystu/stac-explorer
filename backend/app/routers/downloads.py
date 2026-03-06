from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.models.schemas import DownloadJob, DownloadRequest
from app.services import download_service

router = APIRouter(prefix="/api/downloads", tags=["downloads"])


@router.get("", response_model=list[DownloadJob])
def list_downloads():
    return download_service.list_jobs()


@router.post("", response_model=DownloadJob, status_code=201)
async def create_download(request: DownloadRequest):
    return download_service.create_job(request)


@router.get("/{job_id}", response_model=DownloadJob)
def get_download(job_id: str):
    job = download_service.get_job(job_id)
    if not job:
        raise HTTPException(404, "Download job not found")
    return job


@router.get("/{job_id}/zip")
def download_zip(job_id: str):
    job = download_service.get_job(job_id)
    if not job:
        raise HTTPException(404, "Download job not found")
    if job.status != "completed":
        raise HTTPException(400, "Download not yet complete")
    zip_path = download_service.get_job_zip(job_id)
    if not zip_path or not zip_path.exists():
        raise HTTPException(404, "Zip file not found")
    return FileResponse(
        path=zip_path,
        media_type="application/zip",
        filename=f"stac-download-{job_id}.zip",
    )


@router.delete("/{job_id}", status_code=204)
def cancel_download(job_id: str):
    if not download_service.cancel_job(job_id):
        raise HTTPException(404, "Job not found or already finished")
