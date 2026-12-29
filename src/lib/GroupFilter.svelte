<script>
	import { tick } from 'svelte';
	import { groupName } from './groupNames.js';
	import { sharedGroupMembers, collaborationKey } from './agencyState.js';
	let { gps, gpMap, rows = [], selected = $bindable(), excluded = $bindable([]), showLabel = true } = $props();
	let expanded = $state([]);
	let listElement;
	let shared = $derived(sharedGroupMembers(rows));
	let sharedGroups = $derived(gps.filter((group) => shared.has(group)));
	let allSharedExpanded = $derived(
		sharedGroups.length > 0 && sharedGroups.every((group) => expanded.includes(group))
	);

	async function toggleGroup(group) {
		if (selected.includes(group)) {
			selected = selected.filter((name) => name !== group);
			expanded = expanded.filter((name) => name !== group);
			return;
		}
		selected = [...selected, group];
		if (!shared.has(group)) return;
		expanded = [...new Set([...expanded, group])];
		await tick();
		const row = [...listElement.querySelectorAll('.group-row')].find(
			(element) => element.dataset.group === group
		);
		if (row)
			listElement.scrollTop +=
				row.getBoundingClientRect().top - listElement.getBoundingClientRect().top;
	}
	function toggleShared(key, group) {
		if (!selected.includes(group)) selected = [...selected, group];
		excluded = excluded.includes(key)
			? excluded.filter((value) => value !== key)
			: [...excluded, key];
	}
	function toggleExpanded(group) {
		expanded = expanded.includes(group)
			? expanded.filter((name) => name !== group)
			: [...expanded, group];
	}
	function toggleAllShared() {
		expanded = allSharedExpanded ? [] : [...sharedGroups];
	}
	const sharedCount = (group) =>
		rows.filter((row) => row.group.length > 1 && row.group.includes(group)).length;
	const visibleCount = (group) =>
		rows.filter(
			(row) =>
				row.group.includes(group) &&
				(row.group.length < 2 ||
					!row.member
						.split(',')
						.some((member) => excluded.includes(collaborationKey(row, member.trim()))))
		).length;
</script>

<div class="label-inline" class:no-label={!showLabel}>
	{#if showLabel}<span>グループ</span>{/if}
	<button
		type="button"
		class="reset-gp"
		disabled={!sharedGroups.length}
		aria-expanded={allSharedExpanded}
		onclick={toggleAllShared}>{allSharedExpanded ? '兼任を閉じる' : '兼任を開く'}</button
	>
	<button
		type="button"
		class="reset-gp"
		disabled={selected.length === gps.length && !excluded.length}
		onclick={() => {
			selected = [...gps];
			excluded = [];
		}}>すべて選択</button
	>
	<button
		type="button"
		class="reset-gp"
		disabled={!selected.length}
		onclick={() => {
			selected = [];
			excluded = [];
			expanded = [];
		}}>選択解除</button
	>
</div>

<div class="group-filter" bind:this={listElement}>
	{#each gps as gp}
		{@const entries = shared.get(gp)}
		<div class="group-row" data-group={gp} class:active={selected.includes(gp)}>
			<label class="group-item">
				<input type="checkbox" checked={selected.includes(gp)} onchange={() => toggleGroup(gp)} />
				<span class="name" title={groupName(gp)}>{groupName(gp)}</span>
			</label>
			{#if entries?.size}
				<button
					type="button"
					class="details"
					aria-expanded={expanded.includes(gp)}
					aria-label={groupName(gp) + 'の兼任メンバー'}
					onclick={() => toggleExpanded(gp)}
					>兼任 {sharedCount(gp)}件
					<span aria-hidden="true">{expanded.includes(gp) ? '⌃' : '⌄'}</span></button
				>
			{/if}
			<span class="count">{visibleCount(gp)}件</span>
		</div>
		{#if entries?.size && expanded.includes(gp)}
			<div class="shared-list">
				{#each [...entries.values()] as entry (entry.key)}
					<label class="shared-item">
						<input
							type="checkbox"
							checked={!excluded.includes(entry.key)}
							onchange={() => toggleShared(entry.key, gp)}
						/>
						<span
							>{entry.member}<small
								>{entry.otherGroups.map((group) => groupName(group)).join(' / ')} と兼任</small
							></span
						>
						<span class="count">{entry.count}件</span>
					</label>
				{/each}
			</div>
		{/if}
	{/each}
</div>

<style>
	.label-inline {
		display: flex;
		align-items: center;
		gap: 12px;
		color: var(--ink, var(--text));
		white-space: nowrap;
	}
	.label-inline.no-label { justify-content: space-between; }
	.label-inline span {
		flex: 1;
	}
	.reset-gp {
		flex: none;
		border: 0;
		background: none;
		color: var(--accent);
		font: inherit;
		cursor: pointer;
		padding: 2px 0;
	}
	.reset-gp:disabled {
		color: var(--muted);
		cursor: default;
	}
	@media (max-width: 420px) {
		.label-inline { gap: 10px; }
	}
	.group-filter {
		display: flex;
		flex-direction: column;
		max-height: 15em;
		overflow-y: auto;
		border: 1px solid var(--line, var(--border));
		border-radius: 6px;
		background: var(--surface, var(--panel));
	}
	.group-row {
		display: flex;
		align-items: center;
		min-height: 34px;
		padding: 0 6px;
		gap: 4px;
		border-bottom: 1px solid var(--line, var(--border));
	}
	.group-row:hover {
		background: var(--highlight, var(--bg-emph));
	}
	.group-row.active {
		background: var(--head, var(--bg-emph2));
	}
	.group-item {
		display: flex;
		align-items: center;
		gap: 6px;
		min-width: 0;
		flex: 1;
		cursor: pointer;
		user-select: none;
	}
	.group-item input,
	.shared-item input {
		width: 16px !important;
		height: 16px;
		flex: none;
		margin: 0;
		cursor: pointer;
		accent-color: var(--accent);
	}
	.name {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		font-size: 13px;
	}
	.details {
		flex: none;
		border: 0;
		background: none;
		font: inherit;
		font-size: 12px;
		color: var(--muted);
		cursor: pointer;
		white-space: nowrap;
		padding: 4px 1px;
	}
	.details:hover,
	.details[aria-expanded='true'] {
		color: var(--accent);
	}
	.count {
		flex: none;
		min-width: 2.5em;
		text-align: right;
		color: var(--muted);
		font-size: 12px;
		font-variant-numeric: tabular-nums;
	}
	.shared-item {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 6px 7px 6px 26px;
		min-height: 34px;
		border-bottom: 1px solid var(--line, var(--border));
		cursor: pointer;
		font-size: 13px;
	}
	.shared-item:hover {
		background: var(--highlight, var(--bg-emph));
	}
	.shared-item > span:nth-child(2) {
		min-width: 0;
		flex: 1;
	}
	.shared-item small {
		display: block;
		color: var(--muted);
		font-size: 11px;
	}
	@media (pointer: coarse) {
		.group-row,
		.shared-item {
			min-height: 44px;
		}
		.details {
			min-height: 44px;
		}
	}
</style>
