from fastapi import APIRouter, HTTPException

from app.models.schemas import ItemDetail, SearchRequest, SearchResponse
from app.services import stac_service

router = APIRouter(prefix="/api", tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    try:
        return stac_service.search_items(request)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"STAC API error: {e}")


@router.get(
    "/catalogs/{catalog_id}/collections/{collection_id}/items/{item_id}",
    response_model=ItemDetail,
)
def get_item(catalog_id: str, collection_id: str, item_id: str):
    try:
        return stac_service.get_item_detail(catalog_id, collection_id, item_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
