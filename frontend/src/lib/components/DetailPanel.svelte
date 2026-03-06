<script lang="ts">
	import { selectedItem, activeTab, previewLayer } from '$lib/stores/app';
	import { api } from '$lib/services/api';
	import type { ItemSummary, ItemDetail, AssetInfo } from '$lib/services/api';

	let item: ItemSummary | null = null;
	let detail: ItemDetail | null = null;
	let loading = false;
	let selectedAssets: Set<string> = new Set();

	selectedItem.subscribe(async (v) => {
		item = v;
		detail = null;
		selectedAssets = new Set();
		if (!v) return;
		loading = true;
		try {
			// We need catalog_id — for now we read it from the search context
			// The item properties should contain the collection
			const catalogId =
				(v.properties?.['catalog_id'] as string) || 'planetary-computer';
			detail = await api.getItem(catalogId, v.collection, v.id);
		} catch (e) {
			console.error('Failed to load item detail', e);
		}
		loading = false;
	});

	function toggleAsset(key: string) {
		const next = new Set(selectedAssets);
		if (next.has(key)) {
			next.delete(key);
		} else {
			next.add(key);
		}
		selectedAssets = next;
	}

	function selectAllAssets() {
		if (!detail) return;
		selectedAssets = new Set(detail.assets.map((a) => a.key));
	}

	async function downloadSelected() {
		if (!detail || !item || selectedAssets.size === 0) return;
		const catalogId =
			(item.properties?.['catalog_id'] as string) || 'planetary-computer';
		try {
			await api.createDownload({
				items: [
					{
						catalog_id: catalogId,
						collection_id: item.collection,
						item_id: item.id,
						assets: [...selectedAssets]
					}
				]
			});
			activeTab.set('downloads');
		} catch (e) {
			console.error('Failed to start download', e);
		}
	}

	let previewing = false;

	previewLayer.subscribe((v) => {
		previewing = v !== null;
	});

	function togglePreview() {
		if (!item || !detail) return;
		if (previewing) {
			previewLayer.set(null);
			return;
		}
		// Find the best visual asset — prefer "visual", then "rendered_preview", then first tiff
		const visualKey =
			detail.assets.find((a) => a.key === 'visual')?.key ??
			detail.assets.find((a) => a.key === 'rendered_preview')?.key ??
			detail.assets.find((a) => a.media_type?.includes('tiff'))?.key;

		if (!visualKey || !item.bbox) return;

		const catalogId =
			(item.properties?.['catalog_id'] as string) || 'planetary-computer';
		previewLayer.set({
			catalogId,
			collectionId: item.collection,
			itemId: item.id,
			assetKey: visualKey,
			bbox: item.bbox
		});
	}

	function formatDate(dt: string | null): string {
		if (!dt) return 'N/A';
		return new Date(dt).toLocaleString();
	}

	function mediaIcon(mediaType: string | null): string {
		if (!mediaType) return '';
		if (mediaType.includes('tiff')) return 'TIFF';
		if (mediaType.includes('png')) return 'PNG';
		if (mediaType.includes('jpeg') || mediaType.includes('jpg')) return 'JPG';
		if (mediaType.includes('json')) return 'JSON';
		if (mediaType.includes('xml')) return 'XML';
		return mediaType.split('/').pop() ?? '';
	}
</script>

<div class="detail-panel">
	<div class="detail-header">
		<h2>Item Detail</h2>
		<button class="btn-small" on:click={() => activeTab.set('results')}>Back</button>
	</div>

	{#if loading}
		<p>Loading...</p>
	{:else if item}
		{#if item.thumbnail_url}
			<img src={item.thumbnail_url} alt="preview" class="preview" />
		{/if}

		<table class="meta-table"><tbody>
			<tr><td>ID</td><td class="mono">{item.id}</td></tr>
			<tr><td>Collection</td><td>{item.collection}</td></tr>
			<tr><td>Date</td><td>{formatDate(item.datetime)}</td></tr>
			{#if item.cloud_cover !== null}
				<tr><td>Cloud Cover</td><td>{item.cloud_cover.toFixed(1)}%</td></tr>
			{/if}
			{#if item.bbox}
				<tr><td>Bbox</td><td class="mono">{item.bbox.map((v) => v.toFixed(4)).join(', ')}</td></tr>
			{/if}
		</tbody></table>

		{#if item.bbox}
			<button class="btn-preview" class:active={previewing} on:click={togglePreview}>
				{previewing ? 'Remove Preview' : 'Preview on Map'}
			</button>
		{/if}

		{#if detail}
			<div class="assets-section">
				<div class="assets-header">
					<h3>Assets ({detail.assets.length})</h3>
					<button class="btn-small" on:click={selectAllAssets}>Select All</button>
				</div>
				<div class="asset-list">
					{#each detail.assets as asset}
						<label class="asset-item">
							<input
								type="checkbox"
								checked={selectedAssets.has(asset.key)}
								on:change={() => toggleAsset(asset.key)}
							/>
							<div class="asset-info">
								<span class="asset-key">{asset.title || asset.key}</span>
								<span class="asset-type">{mediaIcon(asset.media_type)}</span>
							</div>
						</label>
					{/each}
				</div>
				<button
					class="btn-primary"
					disabled={selectedAssets.size === 0}
					on:click={downloadSelected}
				>
					Download {selectedAssets.size} asset{selectedAssets.size !== 1 ? 's' : ''}
				</button>
			</div>
		{/if}
	{:else}
		<p class="muted">No item selected</p>
	{/if}
</div>

<style>
	.detail-panel {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}
	.detail-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	h2 {
		margin: 0;
		font-size: 1.25rem;
	}
	h3 {
		margin: 0;
		font-size: 1rem;
	}
	.preview {
		width: 100%;
		max-height: 200px;
		object-fit: cover;
		border-radius: 4px;
	}
	.meta-table {
		width: 100%;
		font-size: 0.8rem;
		border-collapse: collapse;
	}
	.meta-table td {
		padding: 0.25rem 0.5rem;
		border-bottom: 1px solid #f3f4f6;
	}
	.meta-table td:first-child {
		font-weight: 500;
		white-space: nowrap;
		width: 100px;
	}
	.mono {
		font-family: monospace;
		font-size: 0.7rem;
		word-break: break-all;
	}
	.assets-section {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}
	.assets-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.asset-list {
		max-height: 250px;
		overflow-y: auto;
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}
	.asset-item {
		display: flex;
		flex-direction: row;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.8rem;
		cursor: pointer;
		padding: 0.25rem;
		border-radius: 4px;
	}
	.asset-item:hover {
		background: #f9fafb;
	}
	.asset-info {
		display: flex;
		justify-content: space-between;
		flex: 1;
		min-width: 0;
	}
	.asset-key {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.asset-type {
		color: #9ca3af;
		font-size: 0.7rem;
		flex-shrink: 0;
	}
	.btn-preview {
		width: 100%;
		padding: 0.5rem;
		background: #ecfdf5;
		color: #059669;
		border: 2px solid #059669;
		border-radius: 4px;
		font-size: 0.85rem;
		font-weight: 500;
		cursor: pointer;
	}
	.btn-preview:hover {
		background: #d1fae5;
	}
	.btn-preview.active {
		background: #059669;
		color: white;
	}
	.btn-small {
		font-size: 0.75rem;
		padding: 0.2rem 0.5rem;
		cursor: pointer;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		background: white;
	}
	.btn-primary {
		background: #3b82f6;
		color: white;
		border: none;
		padding: 0.5rem;
		border-radius: 4px;
		font-size: 0.85rem;
		cursor: pointer;
	}
	.btn-primary:hover:not(:disabled) {
		background: #2563eb;
	}
	.btn-primary:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}
	.muted {
		color: #9ca3af;
	}
</style>
