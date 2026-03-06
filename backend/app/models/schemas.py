from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class CatalogConfig(BaseModel):
    id: str
    name: str
    url: str
    description: str = ""


class CollectionSummary(BaseModel):
    id: str
    title: str | None = None
    description: str | None = None
    keywords: list[str] = []
    spatial_extent: list[float] | None = None
    temporal_extent: list[str | None] | None = None


class CollectionDetail(CollectionSummary):
    license: str | None = None
    providers: list[dict] = []
    item_assets: dict = {}
    summaries: dict = {}


class SearchRequest(BaseModel):
    catalog_id: str
    collections: list[str]
    bbox: list[float] | None = None
    geometry: dict | None = None
    datetime: str | None = None
    max_cloud_cover: float | None = None
    limit: int = Field(default=50, le=500)
    page_token: str | None = None


class ItemSummary(BaseModel):
    id: str
    collection: str
    datetime: str | None = None
    bbox: list[float] | None = None
    geometry: dict | None = None
    cloud_cover: float | None = None
    thumbnail_url: str | None = None
    properties: dict = {}


class SearchResponse(BaseModel):
    items: list[ItemSummary]
    total: int | None = None
    next_token: str | None = None


class AssetInfo(BaseModel):
    key: str
    title: str | None = None
    media_type: str | None = None
    href: str
    roles: list[str] = []


class ItemDetail(ItemSummary):
    assets: list[AssetInfo] = []
    stac_extensions: list[str] = []
    links: list[dict] = []


class DownloadStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class DownloadItemRequest(BaseModel):
    catalog_id: str
    collection_id: str
    item_id: str
    assets: list[str] = []


class DownloadRequest(BaseModel):
    items: list[DownloadItemRequest]
    output_dir: str | None = None


class DownloadJob(BaseModel):
    id: str
    status: DownloadStatus
    items: list[DownloadItemRequest]
    output_dir: str
    progress: float = 0.0
    files_completed: int = 0
    files_total: int = 0
    error: str | None = None
    created_at: datetime
