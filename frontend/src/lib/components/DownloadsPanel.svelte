<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { api } from '$lib/services/api';
	import type { DownloadJob } from '$lib/services/api';

	let jobs: DownloadJob[] = [];
	let interval: ReturnType<typeof setInterval>;

	onMount(() => {
		loadJobs();
		interval = setInterval(loadJobs, 3000);
	});

	onDestroy(() => {
		clearInterval(interval);
	});

	async function loadJobs() {
		try {
			jobs = await api.getDownloads();
		} catch (e) {
			console.error('Failed to load downloads', e);
		}
	}

	async function cancelJob(id: string) {
		try {
			await api.cancelDownload(id);
			await loadJobs();
		} catch (e) {
			console.error('Failed to cancel download', e);
		}
	}

	function statusColor(status: string): string {
		switch (status) {
			case 'completed':
				return '#10b981';
			case 'in_progress':
				return '#3b82f6';
			case 'failed':
				return '#ef4444';
			case 'cancelled':
				return '#9ca3af';
			default:
				return '#f59e0b';
		}
	}

	function saveZip(jobId: string) {
		const url = `http://localhost:8000/api/downloads/${jobId}/zip`;
		const a = document.createElement('a');
		a.href = url;
		a.download = `stac-download-${jobId}.zip`;
		document.body.appendChild(a);
		a.click();
		document.body.removeChild(a);
	}

	function formatTime(dt: string): string {
		return new Date(dt).toLocaleTimeString();
	}
</script>

<div class="downloads-panel">
	<h2>Downloads</h2>

	{#if jobs.length === 0}
		<p class="muted">No downloads yet</p>
	{/if}

	<div class="job-list">
		{#each jobs as job}
			<div class="job-card">
				<div class="job-header">
					<span class="job-id">Job {job.id}</span>
					<span class="job-status" style="color: {statusColor(job.status)}">{job.status}</span>
				</div>

				{#if job.status === 'in_progress'}
					<div class="progress-bar">
						<div class="progress-fill" style="width: {job.progress}%"></div>
					</div>
					<span class="progress-text">
						{job.files_completed}/{job.files_total} files ({job.progress.toFixed(0)}%)
					</span>
				{:else if job.status === 'completed'}
					<span class="progress-text">{job.files_total} files ready</span>
					<button class="btn-save" on:click={() => saveZip(job.id)}>
						Save to Computer
					</button>
				{/if}

				{#if job.error}
					<p class="error">{job.error}</p>
				{/if}

				<div class="job-footer">
					<span class="job-time">{formatTime(job.created_at)}</span>
					{#if job.status === 'pending' || job.status === 'in_progress'}
						<button class="btn-small" on:click={() => cancelJob(job.id)}>Cancel</button>
					{/if}
				</div>
			</div>
		{/each}
	</div>
</div>

<style>
	.downloads-panel {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}
	h2 {
		margin: 0;
		font-size: 1.25rem;
	}
	.job-list {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}
	.job-card {
		padding: 0.75rem;
		border: 1px solid #e5e7eb;
		border-radius: 4px;
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}
	.job-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.job-id {
		font-weight: 500;
		font-size: 0.85rem;
	}
	.job-status {
		font-size: 0.75rem;
		font-weight: 600;
		text-transform: uppercase;
	}
	.progress-bar {
		height: 6px;
		background: #e5e7eb;
		border-radius: 3px;
		overflow: hidden;
	}
	.progress-fill {
		height: 100%;
		background: #3b82f6;
		transition: width 0.3s;
	}
	.progress-text {
		font-size: 0.75rem;
		color: #6b7280;
	}
	.error {
		font-size: 0.75rem;
		color: #ef4444;
		margin: 0;
	}
	.job-footer {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.job-time {
		font-size: 0.7rem;
		color: #9ca3af;
	}
	.btn-save {
		width: 100%;
		padding: 0.5rem;
		background: #10b981;
		color: white;
		border: none;
		border-radius: 4px;
		font-size: 0.85rem;
		font-weight: 500;
		cursor: pointer;
	}
	.btn-save:hover {
		background: #059669;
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
