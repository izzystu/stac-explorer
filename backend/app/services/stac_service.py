import planetary_computer
import pystac_client
from pystac import Item

from app.models.schemas import (
    AssetInfo,
    CatalogConfig,
    CollectionDetail,
    CollectionSummary,
    ItemDetail,
    ItemSummary,
    SearchRequest,
    SearchResponse,
)

DEFAULT_CATALOGS: list[CatalogConfig] = [
    CatalogConfig(
        id="planetary-computer",
        name="Microsoft Planetary Computer",
        url="https://planetarycomputer.microsoft.com/api/stac/v1",
        description="Global environmental data including Sentinel-2, Landsat, and more",
    ),
    CatalogConfig(
        id="earth-search",
        name="Element84 Earth Search",
        url="https://earth-search.aws.element84.com/v1",
        description="Sentinel-2, Sentinel-1, Landsat, and NAIP on AWS",
    ),
]

_custom_catalogs: list[CatalogConfig] = []


def get_all_catalogs() -> list[CatalogConfig]:
    return DEFAULT_CATALOGS + _custom_catalogs


def add_custom_catalog(catalog: CatalogConfig) -> CatalogConfig:
    _custom_catalogs.append(catalog)
    return catalog


def remove_custom_catalog(catalog_id: str) -> bool:
    for i, c in enumerate(_custom_catalogs):
        if c.id == catalog_id:
            _custom_catalogs.pop(i)
            return True
    return False


def _get_catalog_config(catalog_id: str) -> CatalogConfig:
    for c in get_all_catalogs():
        if c.id == catalog_id:
            return c
    raise ValueError(f"Catalog not found: {catalog_id}")


def _open_catalog(catalog_id: str) -> pystac_client.Client:
    config = _get_catalog_config(catalog_id)
    modifier = None
    if catalog_id == "planetary-computer":
        modifier = planetary_computer.sign_inplace
    return pystac_client.Client.open(config.url, modifier=modifier)


def get_collections(catalog_id: str) -> list[CollectionSummary]:
    client = _open_catalog(catalog_id)
    results = []
    for collection in client.get_collections():
        spatial = None
        temporal = None
        if collection.extent and collection.extent.spatial:
            bboxes = collection.extent.spatial.bboxes
            if bboxes:
                spatial = list(bboxes[0])
        if collection.extent and collection.extent.temporal:
            intervals = collection.extent.temporal.intervals
            if intervals and intervals[0]:
                temporal = [
                    dt.isoformat() if dt else None for dt in intervals[0]
                ]
        results.append(
            CollectionSummary(
                id=collection.id,
                title=collection.title,
                description=collection.description,
                keywords=collection.keywords or [],
                spatial_extent=spatial,
                temporal_extent=temporal,
            )
        )
    return results


def get_collection_detail(catalog_id: str, collection_id: str) -> CollectionDetail:
    client = _open_catalog(catalog_id)
    collection = client.get_collection(collection_id)
    spatial = None
    temporal = None
    if collection.extent and collection.extent.spatial:
        bboxes = collection.extent.spatial.bboxes
        if bboxes:
            spatial = list(bboxes[0])
    if collection.extent and collection.extent.temporal:
        intervals = collection.extent.temporal.intervals
        if intervals and intervals[0]:
            temporal = [dt.isoformat() if dt else None for dt in intervals[0]]

    item_assets = {}
    if hasattr(collection, "extra_fields"):
        item_assets = collection.extra_fields.get("item_assets", {})

    return CollectionDetail(
        id=collection.id,
        title=collection.title,
        description=collection.description,
        keywords=collection.keywords or [],
        spatial_extent=spatial,
        temporal_extent=temporal,
        license=collection.license,
        providers=[
            {"name": p.name, "roles": p.roles, "url": p.url}
            for p in (collection.providers or [])
        ],
        item_assets=item_assets,
        summaries=collection.summaries.to_dict() if collection.summaries else {},
    )


def _item_to_summary(item: Item) -> ItemSummary:
    props = item.properties or {}
    dt = props.get("datetime")
    cloud_cover = props.get("eo:cloud_cover")
    thumbnail_url = None
    if "thumbnail" in item.assets:
        thumbnail_url = item.assets["thumbnail"].href
    elif "rendered_preview" in item.assets:
        thumbnail_url = item.assets["rendered_preview"].href
    return ItemSummary(
        id=item.id,
        collection=item.collection_id or "",
        datetime=dt,
        bbox=list(item.bbox) if item.bbox else None,
        geometry=item.geometry,
        cloud_cover=cloud_cover,
        thumbnail_url=thumbnail_url,
        properties=props,
    )


def search_items(request: SearchRequest) -> SearchResponse:
    client = _open_catalog(request.catalog_id)

    query_params: dict = {
        "collections": request.collections,
        "limit": request.limit,
    }
    if request.bbox:
        query_params["bbox"] = request.bbox
    if request.geometry:
        query_params["intersects"] = request.geometry
    if request.datetime:
        query_params["datetime"] = request.datetime

    query_filter = None
    if request.max_cloud_cover is not None:
        query_filter = {
            "op": "<=",
            "args": [{"property": "eo:cloud_cover"}, request.max_cloud_cover],
        }

    if query_filter:
        query_params["filter"] = query_filter
        query_params["filter_lang"] = "cql2-json"

    search = client.search(**query_params)

    items = [_item_to_summary(item) for item in search.items()]

    return SearchResponse(
        items=items,
        total=search.matched(),
        next_token=None,
    )


def get_item_detail(
    catalog_id: str, collection_id: str, item_id: str
) -> ItemDetail:
    client = _open_catalog(catalog_id)

    # Try direct collection item lookup first, fall back to search by ID
    item = None
    try:
        collection = client.get_collection(collection_id)
        item = collection.get_item(item_id)
    except Exception:
        pass

    if item is None:
        results = client.search(
            collections=[collection_id],
            ids=[item_id],
            limit=1,
        )
        items = list(results.items())
        if not items:
            raise ValueError(f"Item not found: {item_id}")
        item = items[0]

    summary = _item_to_summary(item)
    assets = [
        AssetInfo(
            key=key,
            title=asset.title,
            media_type=asset.media_type,
            href=asset.href,
            roles=asset.roles or [],
        )
        for key, asset in item.assets.items()
    ]

    return ItemDetail(
        **summary.model_dump(),
        assets=assets,
        stac_extensions=item.stac_extensions or [],
        links=[{"rel": link.rel, "href": link.href} for link in item.links],
    )
