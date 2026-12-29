<script>
	import { groupName } from './groupNames.js';
	let { groups = [], member = $bindable(''), excluded = $bindable([]), part = 'both' } = $props();

	function selectMember(event) {
		member = event.currentTarget.value;
		if (member) excluded = excluded.filter((name) => name !== member);
	}

	function excludeMember(event) {
		const name = event.currentTarget.value;
		if (!name) return;
		excluded = [...new Set([...excluded, name])];
		if (member === name) member = '';
		event.currentTarget.value = '';
	}

	function removeExclusion(name) {
		excluded = excluded.filter((value) => value !== name);
	}
</script>

<div class="member-filter">
	{#if part !== 'exclude'}
	<label class="member-picker"
		>表示するメンバー<select value={member} onchange={selectMember}>
			<option value="">全員</option>
			{#each groups as group}
				<optgroup label={'── ' + groupName(group.group) + ' ──'}>
					{#each group.members as name}<option value={name}>{name}</option>{/each}
				</optgroup>
			{/each}
		</select></label
	>
	{/if}
	{#if part === 'both'}<hr />{/if}
	{#if part !== 'only'}
	<label class="member-picker"
		>除外するメンバー<select value="" onchange={excludeMember}>
			<option value="">選択して除外</option>
			{#each groups as group}
				{@const available = group.members.filter((name) => !excluded.includes(name))}
				{#if available.length}
					<optgroup label={'── ' + groupName(group.group) + ' ──'}>
						{#each available as name}<option value={name}>{name}</option>{/each}
					</optgroup>
				{/if}
			{/each}
		</select></label
	>
	{#if excluded.length}
		<div class="excluded-members">
			<strong>除外したメンバー</strong>
			<div class="excluded-list">
				{#each excluded as name (name)}
					<button
						type="button"
						aria-label={name + 'を除外リストから削除'}
						onclick={() => removeExclusion(name)}>{name}<span aria-hidden="true">×</span></button
					>
				{/each}
			</div>
		</div>
	{/if}
	{/if}
</div>

<style>
	.member-filter {
		display: grid;
		gap: 5px;
	}
	.member-filter hr {
		width: 100%;
		margin: 3px 0;
		border: 0;
		border-top: 1px solid var(--line);
	}
	.member-picker {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		min-height: 34px;
	}
	.member-picker select {
		width: 70%;
		min-width: 0;
		padding: 4px 6px;
		border: 1px solid var(--line);
		border-radius: 5px;
		background: var(--surface);
		color: var(--ink);
		font: inherit;
	}
	.excluded-members {
		display: grid;
		gap: 5px;
		padding-top: 3px;
	}
	.excluded-members strong {
		font-size: 12px;
		font-weight: 600;
	}
	.excluded-list {
		display: flex;
		flex-wrap: wrap;
		gap: 5px;
	}
	.excluded-list button {
		display: inline-flex;
		align-items: center;
		gap: 7px;
		border: 1px solid var(--line);
		border-radius: 5px;
		background: var(--head);
		color: var(--ink);
		padding: 2px 7px;
		font: inherit;
		cursor: pointer;
	}
	.excluded-list button:hover {
		border-color: var(--accent);
	}
	.excluded-list button span {
		color: var(--accent);
		font-size: 16px;
		line-height: 1;
	}
	@media (max-width: 960px) {
		.member-picker {
			min-height: 44px;
		}
		.member-picker select {
			width: 62%;
			min-height: 44px;
			font-size: 16px;
		}
		.excluded-list button {
			min-height: 30px;
		}
	}
</style>
