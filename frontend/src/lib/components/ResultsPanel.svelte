<script lang="ts">
	import { searchResults, searchTotal, selectedItem, activeTab } from '$lib/stores/app';
	import type { ItemSummary } from '$lib/services/api';

	let items: ItemSummary[] = [];
	let total: number | null = null;
	let sortBy: 'date' | 'cloud' = 'date';

	searchResults.subscribe((v) => (items = v));
	searchTotal.subscribe((v) => (total = v));

	$: sorted = [...items].sort((a, b) => {
		if (sortBy === 'cloud') {
			return (a.cloud_cover ?? 100) - (b.cloud_cover ?? 100);
		}
		return (b.datetime ?? '').localeCompare(a.datetime ?? '');
	});

	function selectItem(item: ItemSummary) {
		selectedItem.set(item);
		activeTab.set('detail');
	}

	function formatDate(dt: string | null): string {
		if (!dt) return 'N/A';
		return new Date(dt).toLocaleDateString();
	}
</script>

<div class="results-panel">
	<div class="results-header">
		<h2>Results</h2>
		<button class="btn-small" on:click={() => activeTab.set('search')}>Back</button>
	</div>

	{#if total !== null}
		<p class="summary">Found {total ?? items.length} items</p>
	{/if}

	<div class="sort-row">
		<span>Sort by:</span>
		<button class:active={sortBy === 'date'} on:click={() => (sortBy = 'date')}>Date</button>
		<button class:active={sortBy === 'cloud'} on:click={() => (sortBy = 'cloud')}>Cloud %</button>
	</div>

	<div class="item-list">
		{#each sorted as item}
			<button class="item-card" on:click={() => selectItem(item)}>
				{#if item.thumbnail_url}
					<img src={item.thumbnail_url} alt="thumbnail" class="thumbnail" />
				{:else}
					<div class="thumbnail placeholder">No preview</div>
				{/if}
				<div class="item-info">
					<span class="item-id">{item.id}</span>
					<span class="item-meta">{formatDate(item.datetime)}</span>
					{#if item.cloud_cover !== null}
						<span class="item-meta">Cloud: {item.cloud_cover.toFixed(1)}%</span>
					{/if}
				</div>
			</button>
		{/each}
	</div>

	{#if items.length === 0}
		<p class="muted">No results. Try adjusting your search.</p>
	{/if}
</div>

<style>
	.results-panel {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}
	.results-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	h2 {
		margin: 0;
		font-size: 1.25rem;
	}
	.summary {
		margin: 0;
		font-size: 0.85rem;
		color: #6b7280;
	}
	.sort-row {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.8rem;
	}
	.sort-row button {
		padding: 0.2rem 0.5rem;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		background: white;
		cursor: pointer;
		font-size: 0.75rem;
	}
	.sort-row button.active {
		background: #3b82f6;
		color: white;
		border-color: #3b82f6;
	}
	.item-list {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
		overflow-y: auto;
		max-height: calc(100vh - 300px);
	}
	.item-card {
		display: flex;
		gap: 0.5rem;
		padding: 0.5rem;
		border: 1px solid #e5e7eb;
		border-radius: 4px;
		cursor: pointer;
		background: white;
		text-align: left;
		width: 100%;
	}
	.item-card:hover {
		border-color: #3b82f6;
		background: #f0f7ff;
	}
	.thumbnail {
		width: 64px;
		height: 64px;
		object-fit: cover;
		border-radius: 4px;
		flex-shrink: 0;
	}
	.placeholder {
		display: flex;
		align-items: center;
		justify-content: center;
		background: #f3f4f6;
		color: #9ca3af;
		font-size: 0.65rem;
	}
	.item-info {
		display: flex;
		flex-direction: column;
		gap: 0.15rem;
		min-width: 0;
	}
	.item-id {
		font-size: 0.75rem;
		font-weight: 500;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.item-meta {
		font-size: 0.7rem;
		color: #6b7280;
	}
	.btn-small {
		font-size: 0.75rem;
		padding: 0.2rem 0.5rem;
		cursor: pointer;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		background: white;
	}
	.muted {
		color: #9ca3af;
		font-size: 0.85rem;
	}
</style>
