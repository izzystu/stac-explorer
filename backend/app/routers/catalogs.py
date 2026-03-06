from fastapi import APIRouter, HTTPException

from app.models.schemas import CatalogConfig, CollectionDetail, CollectionSummary
from app.services import stac_service

router = APIRouter(prefix="/api/catalogs", tags=["catalogs"])


@router.get("", response_model=list[CatalogConfig])
def list_catalogs():
    return stac_service.get_all_catalogs()


@router.post("", response_model=CatalogConfig, status_code=201)
def add_catalog(catalog: CatalogConfig):
    return stac_service.add_custom_catalog(catalog)


@router.delete("/{catalog_id}", status_code=204)
def remove_catalog(catalog_id: str):
    if not stac_service.remove_custom_catalog(catalog_id):
        raise HTTPException(404, "Catalog not found or is a default catalog")


@router.get(
    "/{catalog_id}/collections", response_model=list[CollectionSummary]
)
def list_collections(catalog_id: str):
    try:
        return stac_service.get_collections(catalog_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get(
    "/{catalog_id}/collections/{collection_id}",
    response_model=CollectionDetail,
)
def get_collection(catalog_id: str, collection_id: str):
    try:
        return stac_service.get_collection_detail(catalog_id, collection_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
