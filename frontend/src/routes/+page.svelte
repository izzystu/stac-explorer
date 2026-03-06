<script lang="ts">
	import MapView from '$lib/components/MapView.svelte';
	import SearchPanel from '$lib/components/SearchPanel.svelte';
	import ResultsPanel from '$lib/components/ResultsPanel.svelte';
	import DetailPanel from '$lib/components/DetailPanel.svelte';
	import DownloadsPanel from '$lib/components/DownloadsPanel.svelte';
	import { activeTab, previewLayer } from '$lib/stores/app';
	import type { SidebarTab } from '$lib/stores/app';

	let currentTab: SidebarTab = 'search';
	activeTab.subscribe((v) => {
		if (v !== 'detail') previewLayer.set(null);
		currentTab = v;
	});

	const tabs: { id: SidebarTab; label: string }[] = [
		{ id: 'search', label: 'Search' },
		{ id: 'results', label: 'Results' },
		{ id: 'detail', label: 'Detail' },
		{ id: 'downloads', label: 'Downloads' }
	];
</script>

<svelte:head>
	<title>STAC Explorer</title>
</svelte:head>

<div class="layout">
	<aside class="sidebar">
		<div class="sidebar-header">
			<h1>STAC Explorer</h1>
		</div>
		<nav class="tab-bar">
			{#each tabs as tab}
				<button
					class="tab"
					class:active={currentTab === tab.id}
					on:click={() => activeTab.set(tab.id)}
				>
					{tab.label}
				</button>
			{/each}
		</nav>
		<div class="sidebar-content">
			{#if currentTab === 'search'}
				<SearchPanel />
			{:else if currentTab === 'results'}
				<ResultsPanel />
			{:else if currentTab === 'detail'}
				<DetailPanel />
			{:else if currentTab === 'downloads'}
				<DownloadsPanel />
			{/if}
		</div>
	</aside>
	<main class="map-area">
		<MapView />
	</main>
</div>

<style>
	:global(*) {
		box-sizing: border-box;
	}
	:global(body) {
		margin: 0;
		font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
	}
	.layout {
		display: flex;
		height: 100vh;
		width: 100vw;
	}
	.sidebar {
		width: 380px;
		flex-shrink: 0;
		display: flex;
		flex-direction: column;
		border-right: 1px solid #e5e7eb;
		background: white;
	}
	.sidebar-header {
		padding: 0.75rem 1rem;
		border-bottom: 1px solid #e5e7eb;
	}
	.sidebar-header h1 {
		margin: 0;
		font-size: 1.1rem;
	}
	.tab-bar {
		display: flex;
		border-bottom: 1px solid #e5e7eb;
	}
	.tab {
		flex: 1;
		padding: 0.5rem;
		border: none;
		background: none;
		font-size: 0.8rem;
		cursor: pointer;
		color: #6b7280;
		border-bottom: 2px solid transparent;
	}
	.tab.active {
		color: #3b82f6;
		border-bottom-color: #3b82f6;
		font-weight: 600;
	}
	.tab:hover:not(.active) {
		color: #374151;
	}
	.sidebar-content {
		flex: 1;
		overflow-y: auto;
		padding: 1rem;
	}
	.map-area {
		flex: 1;
	}
</style>
