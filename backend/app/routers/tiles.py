from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from rio_tiler.io import Reader
from rio_tiler.errors import TileOutsideBounds

from app.services import stac_service

router = APIRouter(prefix="/api/tiles", tags=["tiles"])


@router.get("/{catalog_id}/{collection_id}/{item_id}/{asset_key}/{z}/{x}/{y}.png")
def get_tile(
    catalog_id: str,
    collection_id: str,
    item_id: str,
    asset_key: str,
    z: int,
    x: int,
    y: int,
):
    try:
        detail = stac_service.get_item_detail(catalog_id, collection_id, item_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    asset = next((a for a in detail.assets if a.key == asset_key), None)
    if not asset:
        raise HTTPException(404, f"Asset not found: {asset_key}")

    try:
        with Reader(asset.href) as reader:
            img = reader.tile(x, y, z, tilesize=512, resampling_method="bilinear")
            content = img.render(img_format="PNG")
            return Response(content=content, media_type="image/png")
    except TileOutsideBounds:
        return Response(content=b"", status_code=204)
    except Exception as e:
        raise HTTPException(502, f"Tile render error: {e}")


@router.get("/{catalog_id}/{collection_id}/{item_id}/preview.png")
def get_preview(
    catalog_id: str,
    collection_id: str,
    item_id: str,
    asset_key: str = Query(default="visual"),
    max_size: int = Query(default=512, le=2048),
):
    try:
        detail = stac_service.get_item_detail(catalog_id, collection_id, item_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    asset = next((a for a in detail.assets if a.key == asset_key), None)
    if not asset:
        raise HTTPException(404, f"Asset not found: {asset_key}")

    try:
        with Reader(asset.href) as reader:
            img = reader.preview(max_size=max_size)
            content = img.render(img_format="PNG")
            return Response(content=content, media_type="image/png")
    except Exception as e:
        raise HTTPException(502, f"Preview render error: {e}")


@router.get("/{catalog_id}/{collection_id}/{item_id}/bounds")
def get_bounds(
    catalog_id: str,
    collection_id: str,
    item_id: str,
    asset_key: str = Query(default="visual"),
):
    try:
        detail = stac_service.get_item_detail(catalog_id, collection_id, item_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    asset = next((a for a in detail.assets if a.key == asset_key), None)
    if not asset:
        raise HTTPException(404, f"Asset not found: {asset_key}")

    try:
        with Reader(asset.href) as reader:
            info = reader.info()
            return {"bounds": info.bounds}
    except Exception as e:
        raise HTTPException(502, f"Bounds read error: {e}")
