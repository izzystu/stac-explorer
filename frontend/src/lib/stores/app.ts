import { writable } from 'svelte/store';
import type { CatalogConfig, CollectionSummary, ItemSummary } from '$lib/services/api';

export const catalogs = writable<CatalogConfig[]>([]);
export const selectedCatalogId = writable<string | null>(null);

export const collections = writable<CollectionSummary[]>([]);
export const selectedCollectionIds = writable<string[]>([]);

export const drawnBbox = writable<number[] | null>(null);
export const drawRequested = writable<number>(0);
export const dateRange = writable<{ start: string; end: string }>({ start: '', end: '' });
export const maxCloudCover = writable<number>(20);

export const searchResults = writable<ItemSummary[]>([]);
export const searchTotal = writable<number | null>(null);
export const isSearching = writable<boolean>(false);

export const selectedItem = writable<ItemSummary | null>(null);

export interface PreviewLayer {
	catalogId: string;
	collectionId: string;
	itemId: string;
	assetKey: string;
	bbox: number[];
}
export const previewLayer = writable<PreviewLayer | null>(null);

export type SidebarTab = 'search' | 'results' | 'detail' | 'downloads';
export const activeTab = writable<SidebarTab>('search');
