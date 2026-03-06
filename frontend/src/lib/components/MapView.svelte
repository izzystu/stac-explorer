<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import maplibregl from 'maplibre-gl';
	import { drawnBbox, drawRequested, searchResults, selectedItem, previewLayer } from '$lib/stores/app';
	import type { PreviewLayer } from '$lib/stores/app';
	import type { ItemSummary } from '$lib/services/api';

	let mapContainer: HTMLDivElement;
	let map: maplibregl.Map;

	const FOOTPRINT_SOURCE = 'search-footprints';
	const FOOTPRINT_FILL = 'search-footprints-fill';
	const FOOTPRINT_OUTLINE = 'search-footprints-outline';
	const AOI_SOURCE = 'aoi-source';
	const AOI_FILL = 'aoi-fill';
	const AOI_OUTLINE = 'aoi-outline';

	let isDrawing = false;
	let drawStart: maplibregl.LngLat | null = null;

	onMount(() => {
		map = new maplibregl.Map({
			container: mapContainer,
			style: 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json',
			center: [0, 20],
			zoom: 2
		});

		map.addControl(new maplibregl.NavigationControl(), 'top-right');

		map.on('load', () => {
			// AOI rectangle layer
			map.addSource(AOI_SOURCE, {
				type: 'geojson',
				data: { type: 'FeatureCollection', features: [] }
			});
			map.addLayer({
				id: AOI_FILL,
				type: 'fill',
				source: AOI_SOURCE,
				paint: {
					'fill-color': '#f59e0b',
					'fill-opacity': 0.15
				}
			});
			map.addLayer({
				id: AOI_OUTLINE,
				type: 'line',
				source: AOI_SOURCE,
				paint: {
					'line-color': '#f59e0b',
					'line-width': 2,
					'line-dasharray': [4, 2]
				}
			});

			// Search result footprints layer
			map.addSource(FOOTPRINT_SOURCE, {
				type: 'geojson',
				data: { type: 'FeatureCollection', features: [] }
			});
			map.addLayer({
				id: FOOTPRINT_FILL,
				type: 'fill',
				source: FOOTPRINT_SOURCE,
				paint: {
					'fill-color': '#3b82f6',
					'fill-opacity': 0.1
				}
			});
			map.addLayer({
				id: FOOTPRINT_OUTLINE,
				type: 'line',
				source: FOOTPRINT_SOURCE,
				paint: {
					'line-color': '#3b82f6',
					'line-width': 2
				}
			});

			map.on('click', FOOTPRINT_FILL, (e) => {
				if (isDrawing) return;
				if (e.features && e.features.length > 0) {
					const props = e.features[0].properties;
					if (props?.itemIndex !== undefined) {
						const items = currentResults;
						if (items[props.itemIndex]) {
							selectedItem.set(items[props.itemIndex]);
						}
					}
				}
			});

			map.on('mouseenter', FOOTPRINT_FILL, () => {
				if (!isDrawing) map.getCanvas().style.cursor = 'pointer';
			});
			map.on('mouseleave', FOOTPRINT_FILL, () => {
				if (!isDrawing) map.getCanvas().style.cursor = '';
			});
		});

		map.on('mousedown', onDrawMouseDown);
		map.on('mousemove', onDrawMouseMove);
		map.on('mouseup', onDrawMouseUp);
	});

	onDestroy(() => {
		map?.remove();
	});

	function enterDrawMode() {
		if (!map) return;
		isDrawing = true;
		drawStart = null;
		map.getCanvas().style.cursor = 'crosshair';
		// Disable map drag so clicks become drawing actions
		map.dragPan.disable();
	}

	function exitDrawMode() {
		isDrawing = false;
		drawStart = null;
		if (!map) return;
		map.getCanvas().style.cursor = '';
		map.dragPan.enable();
	}

	function onDrawMouseDown(e: maplibregl.MapMouseEvent) {
		if (!isDrawing) return;
		e.preventDefault();
		drawStart = e.lngLat;
	}

	function onDrawMouseMove(e: maplibregl.MapMouseEvent) {
		if (!isDrawing || !drawStart) return;
		updateAoiRectangle(drawStart, e.lngLat);
	}

	function onDrawMouseUp(e: maplibregl.MapMouseEvent) {
		if (!isDrawing || !drawStart) return;
		const end = e.lngLat;

		const minLng = Math.min(drawStart.lng, end.lng);
		const minLat = Math.min(drawStart.lat, end.lat);
		const maxLng = Math.max(drawStart.lng, end.lng);
		const maxLat = Math.max(drawStart.lat, end.lat);

		// Ignore tiny rectangles (accidental clicks)
		if (Math.abs(maxLng - minLng) < 0.001 && Math.abs(maxLat - minLat) < 0.001) {
			exitDrawMode();
			return;
		}

		drawnBbox.set([minLng, minLat, maxLng, maxLat]);
		exitDrawMode();
	}

	function updateAoiRectangle(start: maplibregl.LngLat, end: maplibregl.LngLat) {
		const minLng = Math.min(start.lng, end.lng);
		const minLat = Math.min(start.lat, end.lat);
		const maxLng = Math.max(start.lng, end.lng);
		const maxLat = Math.max(start.lat, end.lat);
		setAoiSource(minLng, minLat, maxLng, maxLat);
	}

	function setAoiSource(minLng: number, minLat: number, maxLng: number, maxLat: number) {
		if (!map || !map.getSource(AOI_SOURCE)) return;
		(map.getSource(AOI_SOURCE) as maplibregl.GeoJSONSource).setData({
			type: 'FeatureCollection',
			features: [
				{
					type: 'Feature',
					geometry: {
						type: 'Polygon',
						coordinates: [
							[
								[minLng, minLat],
								[maxLng, minLat],
								[maxLng, maxLat],
								[minLng, maxLat],
								[minLng, minLat]
							]
						]
					},
					properties: {}
				}
			]
		});
	}

	function clearAoiSource() {
		if (!map || !map.getSource(AOI_SOURCE)) return;
		(map.getSource(AOI_SOURCE) as maplibregl.GeoJSONSource).setData({
			type: 'FeatureCollection',
			features: []
		});
	}

	let currentResults: ItemSummary[] = [];
	let lastDrawRequest = 0;

	drawRequested.subscribe((n) => {
		if (n === 0 || n === lastDrawRequest) return;
		lastDrawRequest = n;
		clearAoiSource();
		enterDrawMode();
	});

	drawnBbox.subscribe((bbox) => {
		if (bbox === null) {
			clearAoiSource();
		} else {
			setAoiSource(bbox[0], bbox[1], bbox[2], bbox[3]);
		}
	});

	const PREVIEW_SOURCE = 'cog-preview';
	const PREVIEW_LAYER = 'cog-preview-layer';

	previewLayer.subscribe((preview) => {
		if (!map) return;

		// Always try to remove existing preview layer
		try {
			if (map.getLayer(PREVIEW_LAYER)) map.removeLayer(PREVIEW_LAYER);
			if (map.getSource(PREVIEW_SOURCE)) map.removeSource(PREVIEW_SOURCE);
		} catch {
			// Layer/source may not exist yet
		}

		if (!preview) {
			// Show footprints again
			if (map.getLayer(FOOTPRINT_FILL)) map.setLayoutProperty(FOOTPRINT_FILL, 'visibility', 'visible');
			if (map.getLayer(FOOTPRINT_OUTLINE)) map.setLayoutProperty(FOOTPRINT_OUTLINE, 'visibility', 'visible');
			// Restore AOI fill and normal outline style
			if (map.getLayer(AOI_FILL)) map.setLayoutProperty(AOI_FILL, 'visibility', 'visible');
			if (map.getLayer(AOI_OUTLINE)) {
				map.setPaintProperty(AOI_OUTLINE, 'line-color', '#f59e0b');
				map.setPaintProperty(AOI_OUTLINE, 'line-width', 2);
			}
			return;
		}

		if (!map.isStyleLoaded()) return;

		// Hide footprints while previewing
		if (map.getLayer(FOOTPRINT_FILL)) map.setLayoutProperty(FOOTPRINT_FILL, 'visibility', 'none');
		if (map.getLayer(FOOTPRINT_OUTLINE)) map.setLayoutProperty(FOOTPRINT_OUTLINE, 'visibility', 'none');
		// Hide AOI fill but keep outline visible and make it pop against imagery
		if (map.getLayer(AOI_FILL)) map.setLayoutProperty(AOI_FILL, 'visibility', 'none');
		if (map.getLayer(AOI_OUTLINE)) {
			map.setPaintProperty(AOI_OUTLINE, 'line-color', '#ff00ff');
			map.setPaintProperty(AOI_OUTLINE, 'line-width', 3);
		}

		const tileUrl =
			`http://localhost:8000/api/tiles/${preview.catalogId}/${preview.collectionId}/${preview.itemId}/${preview.assetKey}/{z}/{x}/{y}.png`;

		map.addSource(PREVIEW_SOURCE, {
			type: 'raster',
			tiles: [tileUrl],
			tileSize: 512,
			bounds: preview.bbox as [number, number, number, number]
		});

		// Insert below AOI layers so the AOI outline renders on top
		map.addLayer(
			{
				id: PREVIEW_LAYER,
				type: 'raster',
				source: PREVIEW_SOURCE,
				paint: {
					'raster-opacity': 0.85
				}
			},
			AOI_FILL
		);

		// Zoom to the preview bounds
		map.fitBounds(preview.bbox as [number, number, number, number], { padding: 50 });
	});

	searchResults.subscribe((items) => {
		currentResults = items;
		if (!map || !map.getSource(FOOTPRINT_SOURCE)) return;

		const features = items
			.map((item, i) => {
				if (!item.geometry) return null;
				return {
					type: 'Feature' as const,
					geometry: item.geometry,
					properties: {
						itemIndex: i,
						id: item.id,
						datetime: item.datetime,
						cloud_cover: item.cloud_cover
					}
				};
			})
			.filter(Boolean);

		(map.getSource(FOOTPRINT_SOURCE) as maplibregl.GeoJSONSource).setData({
			type: 'FeatureCollection',
			features: features as GeoJSON.Feature[]
		});

		if (items.length > 0) {
			const bounds = new maplibregl.LngLatBounds();
			for (const item of items) {
				if (item.bbox) {
					bounds.extend([item.bbox[0], item.bbox[1]]);
					bounds.extend([item.bbox[2], item.bbox[3]]);
				}
			}
			if (!bounds.isEmpty()) {
				map.fitBounds(bounds, { padding: 50 });
			}
		}
	});
</script>

<div bind:this={mapContainer} class="map-container">
	{#if isDrawing}
		<div class="draw-hint">Click and drag to draw a rectangle</div>
	{/if}
</div>

<style>
	@import 'maplibre-gl/dist/maplibre-gl.css';

	.map-container {
		width: 100%;
		height: 100%;
		position: relative;
	}

	.draw-hint {
		position: absolute;
		top: 12px;
		left: 50%;
		transform: translateX(-50%);
		background: rgba(0, 0, 0, 0.75);
		color: white;
		padding: 8px 16px;
		border-radius: 4px;
		font-size: 0.85rem;
		z-index: 10;
		pointer-events: none;
	}
</style>
