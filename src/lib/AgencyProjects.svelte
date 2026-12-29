<script>
	// @ts-nocheck
	import { base } from '$app/paths';
	import { applyEventFilters, filterAgencyRows } from './agencyState.js';
	import ProjectDataTable from './ProjectDataTable.svelte';
	import heroinesProjectNotes from './data/project-notes/heroines.json';
	import { loadMilestones } from './milestoneSession.js';

	let { view, agencyId, settings = $bindable(), darkMode = $bindable(false), swapDifferenceColors = $bindable(false), mobileLayout = $bindable('ranking'), lastMobileLayout = $bindable('ranking') } = $props();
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
	<ProjectDataTable
		rows={tableRows}
		eventRows={view.processedData}
		filterView={view}
		{agencyId}
		{logos}
		{loadMilestones}
		projectNotes={agencyId === 'heroines' ? heroinesProjectNotes : {}}
		bind:darkMode
		bind:swapDifferenceColors
		bind:mobileLayout
		bind:lastMobileLayout
		bind:tableState={settings}
		onEventApply={(year, type) => applyEventFilters(settings, year, type)}
	/>
</div>

<style>
	.agency-projects {
		min-width: 0;
	}
</style>
