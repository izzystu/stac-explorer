<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '$lib/services/api';
	import type { CatalogConfig, CollectionSummary } from '$lib/services/api';
	import {
		catalogs,
		selectedCatalogId,
		collections,
		selectedCollectionIds,
		drawnBbox,
		drawRequested,
		dateRange,
		maxCloudCover,
		searchResults,
		searchTotal,
		isSearching,
		activeTab
	} from '$lib/stores/app';

	let catalogList: CatalogConfig[] = [];
	let collectionList: CollectionSummary[] = [];
	let currentCatalogId: string | null = null;
	let currentBbox: number[] | null = null;
	let currentDateRange = { start: '', end: '' };
	let currentCloudCover = 20;
	let selectedColIds: string[] = [];
	let loadingCollections = false;
	let searching = false;
	let collectionFilter = '';

	$: filteredCollections = collectionFilter
		? collectionList.filter(
				(col) =>
					(col.title || col.id).toLowerCase().includes(collectionFilter.toLowerCase()) ||
					col.id.toLowerCase().includes(collectionFilter.toLowerCase())
			)
		: collectionList;

	catalogs.subscribe((v) => (catalogList = v));
	selectedCatalogId.subscribe((v) => (currentCatalogId = v));
	collections.subscribe((v) => (collectionList = v));
	selectedCollectionIds.subscribe((v) => (selectedColIds = v));
	drawnBbox.subscribe((v) => (currentBbox = v));
	dateRange.subscribe((v) => (currentDateRange = v));
	maxCloudCover.subscribe((v) => (currentCloudCover = v));
	isSearching.subscribe((v) => (searching = v));

	onMount(async () => {
		const cats = await api.getCatalogs();
		catalogs.set(cats);
		if (cats.length > 0 && !currentCatalogId) {
			await selectCatalog(cats[0].id);
		}
	});

	async function selectCatalog(id: string) {
		selectedCatalogId.set(id);
		selectedCollectionIds.set([]);
		collectionFilter = '';
		loadingCollections = true;
		try {
			const cols = await api.getCollections(id);
			collections.set(cols);
		} catch (e) {
			console.error('Failed to load collections', e);
			collections.set([]);
		}
		loadingCollections = false;
	}

	function toggleCollection(id: string) {
		const current = [...selectedColIds];
		const idx = current.indexOf(id);
		if (idx >= 0) {
			current.splice(idx, 1);
		} else {
			current.push(id);
		}
		selectedCollectionIds.set(current);
	}

	async function doSearch() {
		if (!currentCatalogId || selectedColIds.length === 0) return;
		isSearching.set(true);
		try {
			let datetime: string | undefined;
			if (currentDateRange.start && currentDateRange.end) {
				datetime = `${currentDateRange.start}/${currentDateRange.end}`;
			} else if (currentDateRange.start) {
				datetime = `${currentDateRange.start}/..`;
			} else if (currentDateRange.end) {
				datetime = `../${currentDateRange.end}`;
			}

			const res = await api.search({
				catalog_id: currentCatalogId,
				collections: selectedColIds,
				bbox: currentBbox ?? undefined,
				datetime,
				max_cloud_cover: currentCloudCover,
				limit: 50
			});
			// Stamp catalog_id onto each item so DetailPanel knows which catalog to query
			for (const item of res.items) {
				item.properties = { ...item.properties, catalog_id: currentCatalogId };
			}
			searchResults.set(res.items);
			searchTotal.set(res.total);
			activeTab.set('results');
		} catch (e) {
			console.error('Search failed', e);
		}
		isSearching.set(false);
	}
</script>

<div class="search-panel">
	<h2>Search</h2>

	<label>
		Catalog
		<select
			value={currentCatalogId ?? ''}
			on:change={(e) => selectCatalog(e.currentTarget.value)}
		>
			{#each catalogList as cat}
				<option value={cat.id}>{cat.name}</option>
			{/each}
		</select>
	</label>

	<fieldset>
		<legend>Collections {loadingCollections ? '(loading...)' : `(${collectionList.length})`}</legend>
		{#if collectionList.length > 10}
			<input
				type="text"
				class="collection-filter"
				placeholder="Filter collections..."
				bind:value={collectionFilter}
			/>
		{/if}
		<div class="collection-list">
			{#each filteredCollections as col}
				<label class="collection-item">
					<input
						type="checkbox"
						checked={selectedColIds.includes(col.id)}
						on:change={() => toggleCollection(col.id)}
					/>
					<span class="col-title">{col.title || col.id}</span>
				</label>
			{/each}
			{#if collectionList.length === 0 && !loadingCollections}
				<p class="muted">Select a catalog to see collections</p>
			{:else if filteredCollections.length === 0 && collectionFilter}
				<p class="muted">No collections match "{collectionFilter}"</p>
			{/if}
		</div>
	</fieldset>

	<fieldset>
		<legend>Area of Interest</legend>
		{#if currentBbox}
			<p class="bbox-display">
				{currentBbox.map((v) => v.toFixed(4)).join(', ')}
			</p>
			<div class="aoi-buttons">
				<button class="btn-small" on:click={() => drawRequested.update((n) => n + 1)}>Redraw</button>
				<button class="btn-small" on:click={() => drawnBbox.set(null)}>Clear</button>
			</div>
		{:else}
			<button class="btn-draw" on:click={() => drawRequested.update((n) => n + 1)}>
				Draw AOI on Map
			</button>
			<p class="muted">Click and drag on the map to draw a rectangle</p>
		{/if}
	</fieldset>

	<fieldset>
		<legend>Date Range</legend>
		<div class="date-row">
			<label>
				Start
				<input
					type="date"
					value={currentDateRange.start}
					on:input={(e) => dateRange.update((d) => ({ ...d, start: e.currentTarget.value }))}
				/>
			</label>
			<label>
				End
				<input
					type="date"
					value={currentDateRange.end}
					on:input={(e) => dateRange.update((d) => ({ ...d, end: e.currentTarget.value }))}
				/>
			</label>
		</div>
	</fieldset>

	<label>
		Max Cloud Cover: {currentCloudCover}%
		<input
			type="range"
			min="0"
			max="100"
			value={currentCloudCover}
			on:input={(e) => maxCloudCover.set(parseInt(e.currentTarget.value))}
		/>
	</label>

	<button class="btn-primary" on:click={doSearch} disabled={searching || selectedColIds.length === 0}>
		{searching ? 'Searching...' : 'Search'}
	</button>
</div>

<style>
	.search-panel {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}
	h2 {
		margin: 0 0 0.25rem 0;
		font-size: 1.25rem;
	}
	label {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		font-size: 0.875rem;
		font-weight: 500;
	}
	select,
	input[type='date'] {
		padding: 0.4rem;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		font-size: 0.875rem;
	}
	fieldset {
		border: 1px solid #e5e7eb;
		border-radius: 4px;
		padding: 0.5rem;
		margin: 0;
	}
	legend {
		font-size: 0.875rem;
		font-weight: 500;
		padding: 0 0.25rem;
	}
	.collection-filter {
		width: 100%;
		padding: 0.35rem 0.5rem;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		font-size: 0.8rem;
		margin-bottom: 0.35rem;
	}
	.collection-list {
		max-height: 200px;
		overflow-y: auto;
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}
	.collection-item {
		flex-direction: row;
		align-items: center;
		cursor: pointer;
		font-weight: normal;
	}
	.col-title {
		font-size: 0.8rem;
	}
	.date-row {
		display: flex;
		gap: 0.5rem;
	}
	.date-row label {
		flex: 1;
	}
	.bbox-display {
		font-family: monospace;
		font-size: 0.75rem;
		margin: 0;
		word-break: break-all;
	}
	.muted {
		color: #9ca3af;
		font-size: 0.8rem;
		margin: 0;
	}
	.aoi-buttons {
		display: flex;
		gap: 0.5rem;
	}
	.btn-small {
		font-size: 0.75rem;
		padding: 0.2rem 0.5rem;
		cursor: pointer;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		background: white;
	}
	.btn-draw {
		width: 100%;
		padding: 0.5rem;
		background: #f0f7ff;
		color: #3b82f6;
		border: 2px dashed #3b82f6;
		border-radius: 4px;
		font-size: 0.85rem;
		font-weight: 500;
		cursor: pointer;
	}
	.btn-draw:hover {
		background: #dbeafe;
	}
	.btn-primary {
		background: #3b82f6;
		color: white;
		border: none;
		padding: 0.6rem;
		border-radius: 4px;
		font-size: 0.9rem;
		cursor: pointer;
	}
	.btn-primary:hover:not(:disabled) {
		background: #2563eb;
	}
	.btn-primary:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}
	input[type='range'] {
		width: 100%;
	}
</style>
