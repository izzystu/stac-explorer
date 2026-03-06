const BASE_URL = 'http://localhost:8000';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
	const res = await fetch(`${BASE_URL}${path}`, {
		headers: { 'Content-Type': 'application/json' },
		...options
	});
	if (!res.ok) {
		const body = await res.text();
		throw new Error(`API error ${res.status}: ${body}`);
	}
	if (res.status === 204) return undefined as T;
	return res.json();
}

export interface CatalogConfig {
	id: string;
	name: string;
	url: string;
	description: string;
}

export interface CollectionSummary {
	id: string;
	title: string | null;
	description: string | null;
	keywords: string[];
	spatial_extent: number[] | null;
	temporal_extent: (string | null)[] | null;
}

export interface CollectionDetail extends CollectionSummary {
	license: string | null;
	providers: Record<string, unknown>[];
	item_assets: Record<string, unknown>;
	summaries: Record<string, unknown>;
}

export interface SearchRequest {
	catalog_id: string;
	collections: string[];
	bbox?: number[];
	geometry?: GeoJSON.Geometry;
	datetime?: string;
	max_cloud_cover?: number;
	limit?: number;
}

export interface ItemSummary {
	id: string;
	collection: string;
	datetime: string | null;
	bbox: number[] | null;
	geometry: GeoJSON.Geometry | null;
	cloud_cover: number | null;
	thumbnail_url: string | null;
	properties: Record<string, unknown>;
}

export interface SearchResponse {
	items: ItemSummary[];
	total: number | null;
	next_token: string | null;
}

export interface AssetInfo {
	key: string;
	title: string | null;
	media_type: string | null;
	href: string;
	roles: string[];
}

export interface ItemDetail extends ItemSummary {
	assets: AssetInfo[];
	stac_extensions: string[];
}

export interface DownloadRequest {
	items: { catalog_id: string; collection_id: string; item_id: string; assets: string[] }[];
	output_dir?: string;
}

export interface DownloadJob {
	id: string;
	status: string;
	progress: number;
	files_completed: number;
	files_total: number;
	error: string | null;
	created_at: string;
}

export const api = {
	getCatalogs: () => request<CatalogConfig[]>('/api/catalogs'),

	getCollections: (catalogId: string) =>
		request<CollectionSummary[]>(`/api/catalogs/${catalogId}/collections`),

	getCollection: (catalogId: string, collectionId: string) =>
		request<CollectionDetail>(`/api/catalogs/${catalogId}/collections/${collectionId}`),

	search: (params: SearchRequest) =>
		request<SearchResponse>('/api/search', {
			method: 'POST',
			body: JSON.stringify(params)
		}),

	getItem: (catalogId: string, collectionId: string, itemId: string) =>
		request<ItemDetail>(
			`/api/catalogs/${catalogId}/collections/${collectionId}/items/${itemId}`
		),

	createDownload: (params: DownloadRequest) =>
		request<DownloadJob>('/api/downloads', {
			method: 'POST',
			body: JSON.stringify(params)
		}),

	getDownloads: () => request<DownloadJob[]>('/api/downloads'),

	getDownload: (jobId: string) => request<DownloadJob>(`/api/downloads/${jobId}`),

	cancelDownload: (jobId: string) =>
		request<void>(`/api/downloads/${jobId}`, { method: 'DELETE' })
};
