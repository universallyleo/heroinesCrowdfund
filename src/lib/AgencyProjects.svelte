<script>
	// @ts-nocheck
	import { base } from '$app/paths';
	import { applyEventFilters, filterAgencyRows } from './agencyState.js';
	import ProjectDataTable from './ProjectDataTable.svelte';
	import heroinesProjectNotes from './data/project-notes/heroines.json';

	let { view, agencyId, settings = $bindable(), darkMode = $bindable(false) } = $props();
	let sampleGoals = $state({});
	$effect(() => {
		let active = true;
		const loaders = {
			heroines: () => import('./data/goal-samples/heroines.json'),
			madsink: () => import('./data/goal-samples/madsink.json')
		};
		sampleGoals = {};
		loaders[agencyId]?.().then(({ default: goals }) => {
			if (active) sampleGoals = goals;
		});
		return () => {
			active = false;
		};
	});
	let sampleRows = $derived(
		view.processedData.map((row) => {
			const id = row.url.match(/\/projects\/(\d+)/)?.[1];
			return row.finalGoalYen == null && id && sampleGoals[id] != null
				? { ...row, finalGoalYen: sampleGoals[id] }
				: row;
		})
	);
	let tableRows = $derived(
		filterAgencyRows(sampleRows, { ...settings.applied, year: '', type: '' })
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
	{#if Object.keys(sampleGoals).length}<p class="sample-note">
			最終目標額は抽出候補のサンプルです（確認中）。
		</p>{/if}
	<ProjectDataTable
		rows={tableRows}
		eventRows={view.processedData}
		filterView={view}
		{agencyId}
		{logos}
		projectNotes={agencyId === 'heroines' ? heroinesProjectNotes : {}}
		bind:darkMode
		bind:tableState={settings}
		onEventApply={(year, type) => applyEventFilters(settings, year, type)}
	/>
</div>

<style>
	.agency-projects {
		min-width: 0;
	}
	.sample-note {
		margin: 0 0 6px;
		color: var(--muted);
		font-size: 12px;
	}
</style>
