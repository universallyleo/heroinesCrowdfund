<script>
	// @ts-nocheck
	import { base } from '$app/paths';
	import { applyEventFilters, filterAgencyRows } from './agencyState.js';
	import ProjectDataTable from './ProjectDataTable.svelte';
	import ProjectSelector from './ProjectSelector.svelte';

	let { view, agencyId, settings = $bindable(), darkMode = $bindable(false) } = $props();
	let filterOpen = $state(false);
	let tableRows = $derived(
		filterAgencyRows(view.processedData, { ...settings.applied, year: '', type: '' })
	);
	const files = {
		AdamLilith: 'adamth',
		アキシブproject: 'akishibu',
		'CAL&RES': 'calres',
		chuLa: 'chula',
		ドレスコード: 'dresscode',
		フルコース: 'fullcourse',
		ガガピエロ: 'gagapi',
		'GILTY×GILTY': 'giltygilty',
		ハルカエコー: 'harukaecho',
		'i-COL': 'icol',
		'iLiFE!': 'ilife',
		Ill: 'ill',
		'iON!': 'ion',
		LADYBABY: 'ladybaby',
		ラストシーン: 'lastscene',
		MEGAFON: 'megafon',
		ナナコロビヤオキ: 'nanakoro',
		'のんふぃく！': 'nonfic',
		パラディーク: 'paradeeq',
		パラレルサイダー: 'parasai',
		'Pastel Closet': 'pasclo',
		ポンコツコンポ: 'ponkotu',
		テンシンランマン: 'tenran',
		TENRIN: 'tenrin',
		夜光性アミューズ: 'yoruami',
		ZUTTOMOTTO: 'zuttomotto'
	};
	const logos = Object.fromEntries(
		Object.entries(files).map(([name, file]) => [name, base + '/gpLogo/' + file + '.jpg'])
	);
</script>

<div class="agency-projects">
	<div class:open={filterOpen} class="filters">
		<button
			class="filter-toggle"
			aria-expanded={filterOpen}
			onclick={() => (filterOpen = !filterOpen)}>絞り込み {filterOpen ? '⌃' : '⌄'}</button
		>
		<div class="filter-content">
			<ProjectSelector {view} bind:settings onApplied={() => (filterOpen = false)} />
		</div>
	</div>
	<ProjectDataTable
		rows={tableRows}
		eventRows={view.processedData}
		{agencyId}
		{logos}
		bind:darkMode
		bind:tableState={settings}
		onEventApply={(year, type) => applyEventFilters(settings, year, type)}
	/>
</div>

<style>
	.agency-projects {
		display: grid;
		grid-template-columns: max(15%, 12em) minmax(0, 1fr);
		gap: 12px;
		min-width: 0;
		align-items: start;
	}
	.filter-toggle {
		display: none;
	}
	@media (max-width: 999px) {
		.agency-projects {
			grid-template-columns: minmax(0, 1fr);
		}
		.filter-toggle {
			display: block;
			width: 100%;
			min-height: 44px;
			text-align: left;
			padding: 8px 12px;
			border: 1px solid var(--border);
			border-radius: 6px;
			background: var(--panel);
			font: inherit;
			color: var(--text);
		}
		.filter-content {
			display: none;
		}
		.filters.open .filter-content {
			display: block;
		}
	}
</style>
