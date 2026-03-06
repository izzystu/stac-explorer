import asyncio
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.models.schemas import (
    DownloadJob,
    DownloadRequest,
    DownloadStatus,
)
from app.services.stac_service import get_item_detail

_jobs: dict[str, DownloadJob] = {}
_tasks: dict[str, asyncio.Task] = {}
_job_dirs: dict[str, Path] = {}
_job_zips: dict[str, Path] = {}


def list_jobs() -> list[DownloadJob]:
    return list(_jobs.values())


def get_job(job_id: str) -> DownloadJob | None:
    return _jobs.get(job_id)


def get_job_zip(job_id: str) -> Path | None:
    return _job_zips.get(job_id)


def cancel_job(job_id: str) -> bool:
    job = _jobs.get(job_id)
    if not job:
        return False
    if job.status in (DownloadStatus.completed, DownloadStatus.failed):
        return False
    task = _tasks.get(job_id)
    if task:
        task.cancel()
    job.status = DownloadStatus.cancelled
    return True


def create_job(request: DownloadRequest) -> DownloadJob:
    job_id = str(uuid.uuid4())[:8]
    job_dir = Path(tempfile.mkdtemp(prefix=f"stac-{job_id}-"))
    _job_dirs[job_id] = job_dir

    job = DownloadJob(
        id=job_id,
        status=DownloadStatus.pending,
        items=request.items,
        output_dir=str(job_dir),
        created_at=datetime.now(timezone.utc),
    )
    _jobs[job_id] = job
    task = asyncio.create_task(_run_download(job))
    _tasks[job_id] = task
    return job


async def _run_download(job: DownloadJob) -> None:
    job.status = DownloadStatus.in_progress
    job_dir = _job_dirs[job.id]

    total_files = 0
    download_plan: list[tuple[str, str]] = []

    for item_req in job.items:
        try:
            detail = get_item_detail(
                item_req.catalog_id, item_req.collection_id, item_req.item_id
            )
        except Exception as e:
            job.status = DownloadStatus.failed
            job.error = f"Failed to get item {item_req.item_id}: {e}"
            return

        requested_keys = set(item_req.assets) if item_req.assets else None
        for asset in detail.assets:
            if requested_keys and asset.key not in requested_keys:
                continue
            if not asset.media_type or "tiff" not in asset.media_type.lower():
                if requested_keys is None:
                    continue
            ext = _guess_extension(asset.media_type)
            filename = f"{item_req.item_id}_{asset.key}{ext}"
            download_plan.append((asset.href, filename))
            total_files += 1

    job.files_total = total_files

    async with httpx.AsyncClient(timeout=300, follow_redirects=True) as client:
        for href, filename in download_plan:
            if job.status == DownloadStatus.cancelled:
                return
            dest = job_dir / filename
            try:
                await _download_file(client, href, dest)
                job.files_completed += 1
                job.progress = (
                    job.files_completed / job.files_total * 100
                    if job.files_total
                    else 100
                )
            except asyncio.CancelledError:
                job.status = DownloadStatus.cancelled
                return
            except Exception as e:
                job.status = DownloadStatus.failed
                job.error = f"Failed to download {filename}: {e}"
                return

    # Create zip file
    zip_path = job_dir.parent / f"stac-download-{job.id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as zf:
        for _, filename in download_plan:
            file_path = job_dir / filename
            if file_path.exists():
                zf.write(file_path, filename)

    _job_zips[job.id] = zip_path
    job.status = DownloadStatus.completed
    job.progress = 100.0


async def _download_file(
    client: httpx.AsyncClient, url: str, dest: Path
) -> None:
    async with client.stream("GET", url) as response:
        response.raise_for_status()
        with open(dest, "wb") as f:
            async for chunk in response.aiter_bytes(chunk_size=1024 * 256):
                f.write(chunk)


def _guess_extension(media_type: str | None) -> str:
    if not media_type:
        return ""
    mt = media_type.lower()
    if "tiff" in mt or "geotiff" in mt:
        return ".tif"
    if "png" in mt:
        return ".png"
    if "jpeg" in mt or "jpg" in mt:
        return ".jpg"
    if "json" in mt:
        return ".json"
    if "xml" in mt:
        return ".xml"
    return ""
