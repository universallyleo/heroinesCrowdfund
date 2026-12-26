<script>
	// @ts-nocheck
	import {
		metricNames,
		money,
		percent,
		priceLabel,
		projectId,
		rewards,
		rewardTotal,
		rewardValue,
		sortProjects
	} from './projectTable.js';
	import GroupFilter from './GroupFilter.svelte';
	import { applyFundingFilters, applyMemberFilters, createAgencyState } from './agencyState.js';

	const defaults = () => ({
		page: 1,
		pageSize: 20,
		sort: null,
		secondary: [],
		metric: '人数',
		priceSortBasis: 'value',
		hidden: [],
		open: [],
		stripe: true,
		showLogo: true,
		bars: false,
		barLegend: true,
		year: '',
		type: ''
	});
	let internalState = $state(defaults());
	let {
		rows = [],
		agencyId = 'heroines',
		logos = {},
		projectNotes = {},
		loadMilestones = null,
		eventRows = rows,
		filterView = null,
		onEventApply = null,
		darkMode = $bindable(false),
		tableState = $bindable(internalState)
	} = $props();
	let settingsOpen = $state(false),
		sortOpen = $state(false),
		columnsOpen = $state(false),
		eventOpen = $state(false),
		infoOpen = $state(false);
	let eventYear = $state(''),
		eventType = $state(''),
		eventOrder = $state('');
	let secondaryDraft = $state([]);
	let details = $state({});
	let tableSection = $state(null);
	let showBackToTable = $state(false);
	let filterPanel = $state('');
	let filterAnchor = $state(null);
	let filterPosition = $state({ top: 0, left: 0 });
	let filterError = $state('');
	let memberSortPrimary = $state('');
	let memberSortSecondary = $state('');
	const memberSortKeys = ['group', 'member'];
	const sortChoice = (entry) =>
		entry && memberSortKeys.includes(entry.key) ? `${entry.key}:${entry.direction}` : '';
	const parseSortChoice = (value) => {
		const [key, direction] = value.split(':');
		return value ? { key, direction: Number(direction) } : null;
	};
	const collator = new Intl.Collator('ja');
	let groupsAvailable = $derived(
		filterView ? [...filterView.gpMap.keys()].sort(collator.compare) : []
	);
	let filterMembers = $derived(
		filterView && tableState.draft
			? [
					...new Set(
						tableState.draft.groups.flatMap((gp) => [...(filterView.gpMap.get(gp)?.mbs ?? [])])
					)
				].sort(collator.compare)
			: []
	);
	let fundBounds = $derived(filterView ? createAgencyState(filterView).draft : null);
	let memberFiltered = $derived(
		filterView &&
			tableState.applied &&
			(tableState.applied.groups.length !== groupsAvailable.length || tableState.applied.member)
	);
	let fundingFiltered = $derived(
		filterView &&
			tableState.applied &&
			fundBounds &&
			(tableState.applied.minFund !== fundBounds.minFund ||
				tableState.applied.maxFund !== fundBounds.maxFund)
	);
	$effect(() => {
		if (filterView && tableState.draft?.member && !filterMembers.includes(tableState.draft.member))
			tableState.draft.member = '';
	});
	function positionFilter() {
		if (!filterAnchor) return;
		const rect = filterAnchor.getBoundingClientRect();
		const width = Math.min(300, window.innerWidth - 16);
		filterPosition = {
			left: Math.max(8, Math.min(rect.left, window.innerWidth - width - 8)),
			top: Math.max(8, Math.min(rect.bottom + 6, window.innerHeight - 150))
		};
	}
	function openFilter(kind, event) {
		if (filterPanel === kind) {
			filterPanel = '';
			return;
		}
		filterAnchor = event.currentTarget;
		filterError = '';
		filterPanel = kind;
		eventOpen = false;
		if (kind === 'member') {
			memberSortPrimary = tableState.sort ? sortChoice(tableState.sort) : 'project';
			memberSortSecondary = tableState.sort
				? sortChoice(
						tableState.secondary.find(
							(entry) => memberSortKeys.includes(entry.key) && entry.key !== tableState.sort?.key
						)
					)
				: '';
		}
		positionFilter();
	}
	function applyColumnFilter(kind, clear = false) {
		filterError = '';
		if (kind === 'member') {
			if (clear) {
				tableState.draft.groups = [...groupsAvailable];
				tableState.draft.member = '';
				if (memberSortKeys.includes(tableState.sort?.key)) tableState.sort = null;
				tableState.secondary = tableState.secondary.filter(
					(entry) => !memberSortKeys.includes(entry.key)
				);
			} else if (memberSortPrimary === 'project') {
				tableState.sort = null;
			} else {
				const primary = parseSortChoice(memberSortPrimary) ?? tableState.sort;
				const secondary = parseSortChoice(memberSortSecondary);
				if (secondary && (!primary || primary.key === secondary.key)) {
					filterError = primary
						? '最初と次の並び順は異なる項目を選んでください。'
						: '最初の並び順を選んでください。';
					return;
				}
				if (memberSortPrimary) tableState.sort = primary;
				tableState.secondary = [
					...(secondary ? [secondary] : []),
					...tableState.secondary.filter((entry) => !memberSortKeys.includes(entry.key))
				];
			}
			applyMemberFilters(tableState);
		} else {
			if (clear) {
				tableState.draft.minFund = fundBounds.minFund;
				tableState.draft.maxFund = fundBounds.maxFund;
			}
			try {
				applyFundingFilters(tableState, filterView);
			} catch (error) {
				filterError = error.message;
				return;
			}
		}
		filterPanel = '';
	}
	const names = {
		member: 'メンバー',
		group: 'グループ',
		total: '総額',
		average: '平均',
		count: '人数',
		subtotal: 'リターン合計',
		difference: '差額',
		goal: '最終目標額',
		period: 'クラファ期間',
		year: '開催年'
	};
	const primaryGroup = (row) => groups(row)[0];
	const groups = (row) =>
		Array.isArray(row.group)
			? row.group
			: String(row.group ?? row.subject?.group ?? '')
					.split(/[/／]/)
					.map((x) => x.trim());
	const member = (row) => row.member ?? row.subject?.member ?? '';
	const eventTypeOf = (row) => row.type ?? row.subject?.type ?? '';
	const eventTone = (row) =>
		({
			卒業公演: 'graduation',
			生誕卒業公演: 'birthday-graduation',
			'生誕・卒業公演': 'birthday-graduation-alt',
			合同生誕祭: 'joint',
			爆誕祭: 'special'
		})[eventTypeOf(row).trim()] ?? '';
	const count = (row) => row.totalpatrons ?? row.rest ?? 0;
	const fundingTier = (total) =>
		total < 1_000_000
			? 'tier-one'
			: total < 4_000_000
				? 'tier-two'
				: total < 8_000_000
					? 'tier-three'
					: 'tier-four';
	const fmt = (v) => Number(v).toLocaleString('ja-JP');
	// Prices are sorted low to high; keep their colours stable when columns are hidden.
	const rewardPalette6 = ['#2166ac', '#67a9cf', '#a8cbdc', '#fddbc7', '#ef8a62', '#b2182b'];
	const goalPalette6 = ['#ffffb2', '#fed976', '#feb24c', '#fd8d3c', '#f03b20', '#bd0026'];
	const rewardPalette8 = [
		'#2166ac',
		'#4393c3',
		'#92c5de',
		'#d1e5f0',
		'#fddbc7',
		'#f4a582',
		'#d6604d',
		'#b2182b'
	];
	function rewardColor(index, count) {
		const palette = count === 6 ? rewardPalette6 : rewardPalette8;
		if (count === palette.length) return palette[index];
		const position = count === 1 ? 0 : (index * (palette.length - 1)) / (count - 1);
		const lower = Math.floor(position),
			upper = Math.ceil(position),
			fraction = position - lower;
		const channels = [1, 3, 5].map((offset) => {
			const a = parseInt(palette[lower].slice(offset, offset + 2), 16);
			const b = parseInt(palette[upper].slice(offset, offset + 2), 16);
			return Math.round(a + (b - a) * fraction)
				.toString(16)
				.padStart(2, '0');
		});
		return '#' + channels.join('');
	}
	function rewardTextColor(color) {
		const channels = [1, 3, 5].map((offset) => parseInt(color.slice(offset, offset + 2), 16));
		return channels[0] * 0.299 + channels[1] * 0.587 + channels[2] * 0.114 > 155
			? '#172235'
			: '#fff';
	}
	function goalPercentage(row) {
		const goal = row.finalGoalYen;
		return Number.isFinite(goal) && goal > 0 && Number.isFinite(row.total)
			? (row.total / goal) * 100
			: null;
	}
	function goalColor(percentage) {
		const index = [75, 110, 140, 190, 250].findIndex((limit, i) =>
			i === 4 ? percentage <= limit : percentage < limit
		);
		return goalPalette6[index < 0 ? 5 : index];
	}
	function updateScrollPosition() {
		positionFilter();
		if (!tableSection) return;
		const rect = tableSection.getBoundingClientRect();
		showBackToTable = rect.height > window.innerHeight && rect.top < -80;
	}
	function backToTable() {
		const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		tableSection?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
	}
	const metricLabel = (metric) => metric.replace('人数', '支援数');
	const label = (key) =>
		key.startsWith('price:')
			? priceLabel(Number(key.slice(6))) + '円の' + metricLabel(sortMetric)
			: (names[key] ?? key);
	const keyFor = (row) => agencyId + ':' + projectId(row);
	const current = (key) => (tableState.sort?.key === key ? tableState.sort.direction : 0);
	let filtered = $derived(
		rows.filter(
			(r) =>
				(!tableState.year || String(r.eventYear) === String(tableState.year)) &&
				(!tableState.type || eventTypeOf(r) === tableState.type)
		)
	);
	let years = $derived(
		[...new Set(eventRows.map((r) => r.eventYear).filter(Boolean))].sort((a, b) => b - a)
	);
	let types = $derived([...new Set(eventRows.map(eventTypeOf).filter(Boolean))].sort());
	let available = $derived(
		[...new Set(filtered.flatMap((r) => rewards(r).map(([p]) => p)))].sort((a, b) => a - b)
	);
	let visible = $derived(available.filter((p) => !tableState.hidden.includes(p)));
	let valueMetric = $derived(tableState.metric.startsWith('金額') ? '金額' : '人数');
	let ratioMetric = $derived(valueMetric === '金額' ? '金額比' : '人数比');
	let sortMetric = $derived(tableState.priceSortBasis === 'ratio' ? ratioMetric : valueMetric);
	let sorted = $derived(sortProjects(filtered, tableState.sort, tableState.secondary, sortMetric));
	let pageSize = $derived(
		tableState.pageSize === 'all' ? Math.max(1, sorted.length) : tableState.pageSize
	);
	let pageCount = $derived(Math.max(1, Math.ceil(sorted.length / pageSize)));
	let page = $derived(Math.min(Math.max(1, tableState.page), pageCount));
	let pageRows = $derived(sorted.slice((page - 1) * pageSize, page * pageSize));
	$effect(() => {
		pageRows.length;
		tableState.open.length;
		const frame = requestAnimationFrame(updateScrollPosition);
		return () => cancelAnimationFrame(frame);
	});
	let maximums = $derived(
		Object.fromEntries(
			visible.map((p) => [
				p,
				Math.max(1, ...filtered.map((r) => rewardValue(r, p, valueMetric) ?? 0))
			])
		)
	);
	let sortChoices = $derived([
		'member',
		'group',
		'total',
		'average',
		'count',
		'subtotal',
		'difference',
		'goal',
		'period',
		'year',
		...visible.map((p) => 'price:' + p)
	]);

	$effect(() => {
		if (tableState.metric.endsWith('比')) {
			tableState.priceSortBasis = 'ratio';
			tableState.metric = tableState.metric.startsWith('金額') ? '金額' : '人数';
		}
		if (available.length && !visible.length)
			tableState.hidden = tableState.hidden.filter((p) => !available.includes(p));
		if (
			tableState.sort?.key.startsWith('price:') &&
			!available.includes(Number(tableState.sort.key.slice(6)))
		) {
			tableState.sort = null;
			notice = '並べ替えを解除しました';
		}
	});
	let notice = $state('');
	function changeSort(key) {
		const dir = current(key);
		tableState.sort =
			dir === -1 ? { key, direction: 1 } : dir === 1 ? null : { key, direction: -1 };
		tableState.page = 1;
		sortOpen = false;
	}
	function togglePrice(price) {
		if (!tableState.hidden.includes(price) && visible.length === 1) return;
		tableState.hidden = tableState.hidden.includes(price)
			? tableState.hidden.filter((p) => p !== price)
			: [...tableState.hidden, price];
		if (tableState.sort?.key === 'price:' + price && tableState.hidden.includes(price)) {
			tableState.sort = null;
			notice = '並べ替えを解除しました';
		}
	}
	function openEvent() {
		filterPanel = '';
		eventYear = String(tableState.year);
		eventType = tableState.type;
		eventOrder = current('year') ? String(current('year')) : '';
		eventOpen = !eventOpen;
	}
	function applyEvent(clear = false) {
		tableState.year = clear ? '' : eventYear;
		tableState.type = clear ? '' : eventType;
		onEventApply?.(tableState.year, tableState.type);
		if (clear && tableState.sort?.key === 'year') tableState.sort = null;
		else if (!clear && eventOrder) tableState.sort = { key: 'year', direction: Number(eventOrder) };
		else if (!clear && tableState.sort?.key === 'year') tableState.sort = null;
		tableState.page = 1;
		eventOpen = false;
	}
	async function toggleDetail(row) {
		const id = projectId(row),
			key = keyFor(row);
		if (tableState.open.includes(id)) {
			tableState.open = tableState.open.filter((item) => item !== id);
			return;
		}
		tableState.open = [...tableState.open, id];
		if (!loadMilestones || details[key]) return;
		await fetchDetails(row);
	}
	async function fetchDetails(row) {
		const key = keyFor(row),
			agency = agencyId,
			id = projectId(row);
		details[key] = { status: 'loading' };
		try {
			const result = await loadMilestones({ agencyId: agency, projectId: id, row });
			if (
				result != null &&
				(!Array.isArray(result.milestones) ||
					result.agencyId !== agency ||
					String(result.projectId) !== id)
			)
				throw new Error('invalid milestones');
			details[key] = { status: 'ready', data: result };
		} catch {
			details[key] = { status: 'error' };
		}
	}
	function valueText(row, p) {
		const v = rewardValue(row, p, valueMetric);
		if (v == null) return '／';
		return fmt(valueMetric === '金額' ? v / 1000 : v);
	}
	function openSettings() {
		secondaryDraft = tableState.secondary.map((x) => ({ ...x }));
		settingsOpen = !settingsOpen;
	}
	function addSecondary(key) {
		if (!secondaryDraft.some((item) => item.key === key))
			secondaryDraft = [...secondaryDraft, { key, direction: -1 }];
	}
	function setSecondary(index, changes) {
		secondaryDraft = secondaryDraft.map((item, i) =>
			i === index ? { ...item, ...changes } : item
		);
	}
	function moveSecondary(index, step) {
		const next = [...secondaryDraft],
			other = index + step;
		if (other < 0 || other >= next.length) return;
		[next[index], next[other]] = [next[other], next[index]];
		secondaryDraft = next;
	}
</script>

{#snippet sortArrow(key)}
	<button
		class:active={current(key)}
		class="arrow"
		type="button"
		onclick={() => changeSort(key)}
		aria-label={label(key) +
			'の並べ替え' +
			(current(key) === -1 ? '、降順' : current(key) === 1 ? '、昇順' : '')}
	>
		<span class="sort-indicator" aria-hidden="true">
			<span class:chosen={current(key) === 1}>▴</span>
			<span class:chosen={current(key) === -1}>▾</span>
		</span>
	</button>
{/snippet}

{#snippet detail(row)}
	<div class="detail">
		<div class="summary">
			<strong>{member(row)} {row.eventYear}年 {eventTypeOf(row)}</strong>
			{#if projectNotes[projectId(row)]?.text}
				<p class="project-note">{projectNotes[projectId(row)].text}</p>
			{/if}
			<div><span>総支援額</span><b>{money(row.total)}</b></div>
			<div><span>リターン合計</span><b>{money(rewardTotal(row))}</b></div>
			<div><span>差額</span><b>{money(row.total - rewardTotal(row))}</b></div>
			<div><span>クラファ期間</span><b>{row.start} 〜 {row.end}</b></div>
		</div>
		<div class="detail-table">
			<table aria-label={member(row) + 'のリターン明細'}>
				<thead
					><tr><th>単価</th><th>支援数</th><th>小計</th><th>支援数比</th><th>金額比</th></tr></thead
				>
				<tbody
					>{#each rewards(row) as [p, n] (p)}
						<tr
							><td>{money(p)}</td><td>{fmt(n)}人</td><td>{money(p * n)}</td><td
								>{rewardValue(row, p, '人数比') == null
									? '算出不可'
									: percent(rewardValue(row, p, '人数比'))}</td
							><td
								>{rewardValue(row, p, '金額比') == null
									? '算出不可'
									: percent(rewardValue(row, p, '金額比'))}</td
							></tr
						>
					{/each}</tbody
				>
			</table>
		</div>
		{#if details[keyFor(row)]?.status === 'loading'}<div class="milestones" role="status">
				目標を読み込んでいます…
			</div>
		{:else if details[keyFor(row)]?.status === 'error'}<div class="milestones" role="status">
				目標を読み込めませんでした。 <button onclick={() => fetchDetails(row)}>再試行</button>
			</div>
		{:else if details[keyFor(row)]?.data?.milestones?.length}
			<div class="milestones">
				<strong>目標と達成内容</strong
				>{#each details[keyFor(row)].data.milestones as item, i (i)}<div>
						<b>{money(item.amountYen)}</b>
						{item.unlock}
					</div>{/each}
			</div>
		{/if}
	</div>
{/snippet}

{#snippet memberCell(row)}
	<div class="member-wrap">
		<a
			href={row.url}
			target="_blank"
			rel="noopener noreferrer"
			aria-label={member(row) + ' ' + row.eventYear + '年 ' + eventTypeOf(row) + 'をCAMPFIREで開く'}
		>
			{#if tableState.showLogo && logos[primaryGroup(row)]}<img
					src={logos[primaryGroup(row)]}
					alt=""
					loading="lazy"
				/>{/if}
			<span
				><b>{member(row)}</b><small>
					<svg class="external" viewBox="0 0 24 24" aria-hidden="true"
						><path
							d="M18 19H6c-.55 0-1-.45-1-1V6c0-.55.45-1 1-1h5c.55 0 1-.45 1-1s-.45-1-1-1H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-6c0-.55-.45-1-1-1s-1 .45-1 1v5c0 .55-.45 1-1 1M14 4c0 .55.45 1 1 1h2.59l-9.13 9.13a.996.996 0 1 0 1.41 1.41L19 6.41V9c0 .55.45 1 1 1s1-.45 1-1V4c0-.55-.45-1-1-1h-5c-.55 0-1 .45-1 1"
						/></svg
					><span>{groups(row).join(' / ')}</span></small
				></span
			>
		</a>
	</div>
{/snippet}

{#snippet distribution(row)}
	{@const parts = rewards(row)}
	{@const hiddenSum = parts
		.filter(([p]) => tableState.hidden.includes(p))
		.reduce((sum, [p]) => sum + (rewardValue(row, p, ratioMetric) ?? 0), 0)}
	{#if parts.every(([p]) => rewardValue(row, p, ratioMetric) == null)}
		<span class="muted">算出不可</span>
	{:else}
		<div class="distribution" aria-hidden="true">
			{#each parts.filter(([p]) => !tableState.hidden.includes(p)) as [p] (p)}
				{@const value = rewardValue(row, p, ratioMetric) ?? 0}
				{@const color = rewardColor(
					parts.findIndex(([price]) => price === p),
					parts.length
				)}
				<div
					class="segment"
					style:width={value * 100 + '%'}
					style:--segment-color={color}
					style:color={rewardTextColor(color)}
				>
					<span>{priceLabel(p)} {percent(value)}</span>
				</div>
			{/each}
			{#if hiddenSum}<div class="segment hidden-segment" style:width={hiddenSum * 100 + '%'}>
					<span>非表示分 {percent(hiddenSum)}</span>
				</div>{/if}
		</div>
		<div class="distribution-labels">
			{#each parts.filter(([p]) => !tableState.hidden.includes(p)) as [p] (p)}<span
					style:--segment-color={rewardColor(
						parts.findIndex(([price]) => price === p),
						parts.length
					)}>{priceLabel(p)} {percent(rewardValue(row, p, ratioMetric) ?? 0)}</span
				>{/each}{#if hiddenSum}<span class="hidden-label">非表示分 {percent(hiddenSum)}</span>{/if}
		</div>
	{/if}
{/snippet}

{#snippet rewardControls()}
	<div class="controls">
		<div class="reward-control">
			<strong>リターン単価別</strong>
			<div class="reward-actions">
				<label
					><span class="sr-only">表示する指標</span><select bind:value={tableState.metric}
						>{#each metricNames.slice(0, 2) as metric}<option value={metric}
								>{metricLabel(metric)}{metric === '人数'
									? ''
									: metric === '金額'
										? '（千円）'
										: '（%）'}</option
							>{/each}</select
					></label
				>
				<button
					class="info-toggle"
					aria-label="リターン表示の説明"
					aria-expanded={infoOpen}
					onclick={() => {
						infoOpen = !infoOpen;
						columnsOpen = false;
						sortOpen = false;
					}}><span aria-hidden="true">?</span></button
				>
				<button class="reward-sort" aria-expanded={sortOpen} onclick={() => (sortOpen = !sortOpen)}
					>↕ 並べ替え</button
				><button aria-expanded={columnsOpen} onclick={() => (columnsOpen = !columnsOpen)}
					>▥ 表示列</button
				>
			</div>
		</div>
		{#if infoOpen}<div class="popover reward-info">
				<strong>リターンの見方</strong>
				<p>各単価の支援数または金額を表示します。</p>
				<p>0 はその単価への支援がないこと、／ はその単価のリターンがないことを表します。</p>
				<p>支援数比は各リターンの支援数合計に占める割合、金額比はリターン合計に占める割合です。</p>
				{#if tableState.bars && tableState.barLegend}<p>
						比較バーの長さは、絞り込み後の各単価の最大値が基準です。
					</p>{/if}
				<button onclick={() => (infoOpen = false)}>閉じる</button>
			</div>{/if}
		{#if columnsOpen}<div class="popover columns">
				<strong>表示する単価</strong>
				<div class="checks">
					{#each available as p}<label
							><input
								type="checkbox"
								checked={!tableState.hidden.includes(p)}
								disabled={!tableState.hidden.includes(p) && visible.length === 1}
								onchange={() => togglePrice(p)}
							/>
							{money(p)}</label
						>{/each}
				</div>
				<button
					onclick={() => {
						tableState.hidden = [];
						columnsOpen = false;
					}}>すべて表示</button
				><button onclick={() => (columnsOpen = false)}>閉じる</button>
			</div>{/if}
		{#if sortOpen}<div class="popover price-sort">
				<label
					>並べ替え基準 <select
						value={tableState.priceSortBasis ?? 'value'}
						onchange={(e) => (tableState.priceSortBasis = e.currentTarget.value)}
					>
						<option value="value">{metricLabel(valueMetric)}</option>
						<option value="ratio">{metricLabel(ratioMetric)}</option>
					</select></label
				>
				<div class="mobile-price-sort">
					<strong>単価を選択</strong>{#each visible as p}<div>
							{priceLabel(p)}
							{@render sortArrow('price:' + p)}
						</div>{/each}
				</div>
			</div>{/if}
	</div>
{/snippet}

<svelte:window
	onresize={updateScrollPosition}
	onscroll={updateScrollPosition}
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			if (filterPanel) filterAnchor?.focus();
			filterPanel = '';
			eventOpen = false;
			columnsOpen = false;
			sortOpen = false;
			settingsOpen = false;
			infoOpen = false;
		}
	}}
/>
<section
	bind:this={tableSection}
	class="project-table"
	class:dark={darkMode}
	aria-label="プロジェクト一覧"
>
	<div class="toolbar">
		<span aria-live="polite">{notice} 対象プロジェクト {sorted.length}件</span>
		<div class="toolbar-actions">
			<button
				class="theme-toggle"
				aria-label={darkMode ? 'ライトテーマに切り替え' : 'ダークテーマに切り替え'}
				aria-pressed={darkMode}
				onclick={() => (darkMode = !darkMode)}>{darkMode ? '☀' : '☾'}</button
			>
			<button class="settings-toggle" aria-expanded={settingsOpen} onclick={openSettings}
				>⚙ 詳細設定</button
			>
		</div>
	</div>
	{#if settingsOpen}
		<div class="settings">
			<div class="options">
				<label><input type="checkbox" bind:checked={tableState.stripe} /> 交互の背景色</label><label
					><input type="checkbox" bind:checked={tableState.showLogo} /> グループロゴ</label
				><label><input type="checkbox" bind:checked={tableState.bars} /> 比較バー</label
				>{#if tableState.bars}<label
						><input type="checkbox" bind:checked={tableState.barLegend} /> 棒の説明を表示</label
					>{/if}<button onclick={() => (tableState.showLogo = false)}>文字のみ</button>
			</div>
			<div class="priority">
				<strong>優先順</strong><small>同じ値のプロジェクトを並べる順番</small>
				{#each secondaryDraft as item, i (i)}<div>
						{i + 1}. {label(item.key)}
						<button onclick={() => setSecondary(i, { direction: -item.direction })}
							>{item.direction === -1 ? '降順' : '昇順'}</button
						><button aria-label="優先順を上へ" onclick={() => moveSecondary(i, -1)}>↑</button
						><button aria-label="優先順を下へ" onclick={() => moveSecondary(i, 1)}>↓</button><button
							aria-label={label(item.key) + 'を削除'}
							onclick={() => (secondaryDraft = secondaryDraft.filter((_, n) => n !== i))}>×</button
						>
					</div>{/each}
				<label
					>追加 <select
						onchange={(e) => {
							if (e.currentTarget.value) addSecondary(e.currentTarget.value);
							e.currentTarget.value = '';
						}}
						><option value="">選択</option>{#each sortChoices as key}<option value={key}
								>{label(key)}</option
							>{/each}</select
					></label
				>
				<button
					onclick={() => {
						tableState.secondary = secondaryDraft.map((x) => ({ ...x }));
						tableState.page = 1;
						settingsOpen = false;
					}}>適用</button
				>
			</div>
		</div>
	{/if}
	<div class="mobile-reward-controls">{@render rewardControls()}</div>
	<div class="mobile-controls">
		<label
			>並び順 <select
				value={tableState.sort ? tableState.sort.key + ':' + tableState.sort.direction : ''}
				onchange={(e) => {
					const [key, direction] = e.currentTarget.value.split(':');
					tableState.sort = key ? { key, direction: Number(direction) } : null;
					tableState.page = 1;
				}}
				><option value="">掲載順</option>{#each sortChoices as key}<option value={key + ':-1'}
						>{label(key)} ↓</option
					><option value={key + ':1'}>{label(key)} ↑</option>{/each}</select
			></label
		>{#if filterView}<button
				aria-expanded={filterPanel === 'member'}
				onclick={(e) => openFilter('member', e)}>メンバー ☰{memberFiltered ? ' •' : ''}</button
			><button aria-expanded={filterPanel === 'fund'} onclick={(e) => openFilter('fund', e)}
				>総支援額 ☰{fundingFiltered ? ' •' : ''}</button
			>{/if}<button aria-expanded={eventOpen} onclick={openEvent}>イベント ☰</button>
	</div>
	<div class="table-wrap" onscroll={positionFilter}>
		<table class="main">
			<colgroup>
				<col class="col-position" /><col class="col-name" /><col class="col-fund" /><col
					class="col-period"
				/>
				{#each visible.length ? visible : [0] as p (p)}<col
						class="col-reward"
						style:width={Math.max(53, 400 / Math.max(1, visible.length)) + 'px'}
					/>{/each}
				<col class="col-amount" /><col class="col-event" /><col class="col-goal" /><col
					class="col-disclose"
				/>
			</colgroup>
			<thead
				><tr
					><th rowspan="2" class="position">#</th><th rowspan="2" class="namehead"
						>{#if filterView}<button
								class:filter-active={memberFiltered}
								class="column-filter"
								aria-expanded={filterPanel === 'member'}
								onclick={(e) => openFilter('member', e)}>メンバー ☰</button
							>{:else}メンバー{/if}
						{@render sortArrow('member')}{#if current('group')}<small class="member-sort-status"
								>グループ{current('group') === 1 ? '↑' : '↓'}</small
							>{/if}</th
					><th rowspan="2" class="fundhead"
						><div>
							{#if filterView}<button
									class:filter-active={fundingFiltered}
									class="column-filter"
									aria-expanded={filterPanel === 'fund'}
									onclick={(e) => openFilter('fund', e)}>総支援額 ☰</button
								>{:else}総支援額{/if}
							{@render sortArrow('total')}
						</div>
						<div>
							平均 {@render sortArrow('average')} <span class="fund-heading-slash">/</span> 人数 {@render sortArrow(
								'count'
							)}
						</div></th
					><th rowspan="2" class="periodhead">クラファ期間 {@render sortArrow('period')}</th><th
						colspan={Math.max(1, visible.length)}
						class="rewardhead">{@render rewardControls()}</th
					><th rowspan="2" class="amounthead"
						><div>リターン合計 {@render sortArrow('subtotal')}</div>
						<div>差額 {@render sortArrow('difference')}</div></th
					><th rowspan="2" class="eventhead"
						><button aria-expanded={eventOpen} onclick={openEvent}>イベント ☰</button
						>{#if tableState.year || tableState.type || current('year')}<small
								>{tableState.year}{tableState.year ? '年 ' : ''}{tableState.type}
								{current('year') === 1 ? '↑' : current('year') === -1 ? '↓' : ''}</small
							>{/if}</th
					><th
						rowspan="2"
						class="goalhead"
						title="達成率＝総支援額÷最終目標額。色の区分：75%未満、75–110%、110–140%、140–190%、190–250%、250%超"
						>最終目標額 {@render sortArrow('goal')}<small class="goal-rate-label">達成率</small></th
					><th rowspan="2" class="disclosehead">内訳</th></tr
				>
				<tr
					>{#if visible.length}{#each visible as p, priceIndex}<th
								class="pricehead"
								class:reward-first={priceIndex === 0}
								class:reward-last={priceIndex === visible.length - 1}
								><span class="price-sort-slot"
									>{#if sortOpen}{@render sortArrow(
											'price:' + p
										)}{:else if current('price:' + p)}<span class="active"
											>{current('price:' + p) === -1 ? '▾' : '▴'}</span
										>{/if}</span
								><span>{priceLabel(p)}</span></th
							>{/each}{:else}<th></th>{/if}</tr
				></thead
			>
			<tbody
				>{#each pageRows as row, i (keyFor(row))}
					<tr class:stripe={tableState.stripe && ((page - 1) * pageSize + i + 1) % 2 === 0}>
						<td class="position">{(page - 1) * pageSize + i + 1}</td><th
							scope="row"
							class="namecell">{@render memberCell(row)}</th
						>
						<td class="fund"
							><b class={fundingTier(row.total)}>{money(row.total)}</b><small class="fund-average"
								><span>平均</span><span>{count(row) ? money(row.total / count(row)) : '—'}</span
								><span class="fund-slash">/</span><span class="fund-count">{fmt(count(row))}人</span
								></small
							></td
						>
						<td class="period"
							>{row.start}<span class="date-separator"> 〜 </span><br />{row.end}<small
								>{row.period != null ? row.period + '日' : ''}</small
							></td
						>
						<td class="reward-stack" colspan={Math.max(1, visible.length)}>
							<div
								class="reward-values"
								style:grid-template-columns={'repeat(' +
									Math.max(1, visible.length) +
									', minmax(0, 1fr))'}
							>
								{#each visible as p}<div class="reward">
										<span class="sr-only">{priceLabel(p)}円 </span><span
											class="mobile-price"
											aria-hidden="true">{priceLabel(p)}</span
										><span
											aria-label={rewardValue(row, p, valueMetric) == null ? '設定なし' : undefined}
											>{valueText(row, p)}</span
										>{#if tableState.bars && rewardValue(row, p, valueMetric) != null}<span
												class="track"
												><span
													style:width={(rewardValue(row, p, valueMetric) / maximums[p]) * 100 + '%'}
												></span></span
											>{/if}
									</div>{/each}
							</div>
							<div class="reward-distribution">{@render distribution(row)}</div>
						</td>
						<td class="amount"
							><b>{money(rewardTotal(row))}</b><small class="amount-difference"
								><span>差</span><span>{money(row.total - rewardTotal(row))}</span></small
							></td
						><td class="event"
							>{row.eventYear}年<small
								class:event-tag={!!eventTone(row)}
								class={'event-type ' + eventTone(row)}>{eventTypeOf(row)}</small
							></td
						><td class="goal"
							>{money(
								row.finalGoalYen ?? null
							)}{#if goalPercentage(row) != null}{@const percentage =
									goalPercentage(row)}{@const color = goalColor(percentage)}<small
									class="goal-rate"
									style:background={color}
									style:color={rewardTextColor(color)}
									title="総支援額 ÷ 最終目標額"
									aria-label={'目標達成率 ' + percentage.toFixed(1) + '%'}
									>{percentage.toFixed(1)}%</small
								>{/if}</td
						><td class="detail-toggle"
							><button
								class="disclose"
								type="button"
								aria-expanded={tableState.open.includes(projectId(row))}
								aria-controls={'detail-' + agencyId + '-' + projectId(row)}
								aria-label={member(row) +
									'の内訳を' +
									(tableState.open.includes(projectId(row)) ? '閉じる' : '開く')}
								onclick={() => toggleDetail(row)}
								><span aria-hidden="true"
									>{tableState.open.includes(projectId(row)) ? '⌃' : '⌄'}</span
								></button
							></td
						>
					</tr>
					{#if tableState.open.includes(projectId(row))}<tr class="detail-row"
							><td colspan={Math.max(1, visible.length) + 8}
								><div id={'detail-' + agencyId + '-' + projectId(row)}>
									{@render detail(row)}
								</div></td
							></tr
						>{/if}
				{/each}</tbody
			>
		</table>
		{#if !sorted.length}<p class="empty" role="status">
				条件に一致するプロジェクトがありません。
			</p>{/if}
	</div>
	{#if filterPanel && filterView}
		<div
			class="popover column-popover"
			role="region"
			aria-label={filterPanel === 'member' ? 'メンバーの絞り込み' : '総支援額の絞り込み'}
			style:left={filterPosition.left + 'px'}
			style:top={filterPosition.top + 'px'}
			style:max-height={'calc(100dvh - ' + (filterPosition.top + 8) + 'px)'}
		>
			{#if filterPanel === 'member'}
				<strong>メンバー</strong>
				<label class="column-label"
					>並び順<select
						bind:value={memberSortPrimary}
						onchange={(e) => {
							if (e.currentTarget.value === 'project') memberSortSecondary = '';
						}}
					>
						<option value="">現在の並び順</option>
						<option value="project">掲載順（初期順）</option>
						<option value="group:1">グループ 昇順</option><option value="group:-1"
							>グループ 降順</option
						>
						<option value="member:1">メンバー 昇順</option><option value="member:-1"
							>メンバー 降順</option
						>
					</select></label
				>
				<label class="column-label"
					>次の並び順<select
						bind:value={memberSortSecondary}
						disabled={memberSortPrimary === 'project'}
					>
						<option value="">指定なし</option>
						<option value="group:1">グループ 昇順</option><option value="group:-1"
							>グループ 降順</option
						>
						<option value="member:1">メンバー 昇順</option><option value="member:-1"
							>メンバー 降順</option
						>
					</select></label
				>
				<GroupFilter
					gps={groupsAvailable}
					gpMap={filterView.gpMap}
					bind:selected={tableState.draft.groups}
				/>
				<label class="column-label"
					>メンバー<select bind:value={tableState.draft.member}>
						<option value="">全員</option>{#each filterMembers as mb}<option value={mb}>{mb}</option
							>{/each}
					</select></label
				>
			{:else}
				<strong>総支援額（千円）</strong>
				<label class="column-label"
					>最小<input
						type="number"
						min={fundBounds.minFund}
						max={fundBounds.maxFund}
						step="1"
						bind:value={tableState.draft.minFund}
					/></label
				>
				<input
					aria-label="総支援額の最小値（千円）"
					type="range"
					min={fundBounds.minFund}
					max={fundBounds.maxFund}
					step="1"
					bind:value={tableState.draft.minFund}
				/>
				<label class="column-label"
					>最大<input
						type="number"
						min={fundBounds.minFund}
						max={fundBounds.maxFund}
						step="1"
						bind:value={tableState.draft.maxFund}
					/></label
				>
				<input
					aria-label="総支援額の最大値（千円）"
					type="range"
					min={fundBounds.minFund}
					max={fundBounds.maxFund}
					step="1"
					bind:value={tableState.draft.maxFund}
				/>
			{/if}
			{#if filterError}<p class="filter-error" role="alert">{filterError}</p>{/if}
			<div class="column-actions">
				<button onclick={() => applyColumnFilter(filterPanel, true)}>条件をクリア</button><button
					onclick={() => applyColumnFilter(filterPanel)}>適用</button
				><button onclick={() => (filterPanel = '')}>閉じる</button>
			</div>
		</div>
	{/if}
	{#if eventOpen}<div class="event-popover popover">
			<strong>イベント</strong><label
				>並び順<select bind:value={eventOrder}
					><option value="">現在の並び順</option><option value="-1">開催年が新しい順</option><option
						value="1">開催年が古い順</option
					></select
				></label
			><label
				>開催年<select bind:value={eventYear}
					><option value="">すべて</option>{#each years as year}<option value={String(year)}
							>{year}年</option
						>{/each}</select
				></label
			><label
				>種類<select bind:value={eventType}
					><option value="">すべて</option>{#each types as type}<option value={type}>{type}</option
						>{/each}</select
				></label
			>
			<div>
				<button onclick={() => applyEvent(true)}>条件をクリア</button><button
					onclick={() => applyEvent()}>適用</button
				><button onclick={() => (eventOpen = false)}>閉じる</button>
			</div>
		</div>{/if}
	<div class="footer">
		<label
			>表示件数 <select bind:value={tableState.pageSize} onchange={() => (tableState.page = 1)}
				>{#each [5, 10, 20, 50, 100, 200, 300] as n}<option value={n}>{n}</option>{/each}<option
					value="all">全件（ALL）</option
				></select
			></label
		><span
			>{sorted.length ? (page - 1) * pageSize + 1 : 0}–{Math.min(page * pageSize, sorted.length)} / {sorted.length}</span
		><button disabled={page <= 1} onclick={() => (tableState.page = page - 1)}>‹ 前</button><span
			>{page} / {pageCount}</span
		><button disabled={page >= pageCount} onclick={() => (tableState.page = page + 1)}>次 ›</button>
		<span role="status"
			>{tableState.sort
				? [
						tableState.sort,
						...tableState.secondary.filter((entry) => entry.key !== tableState.sort.key)
					]
						.map((entry) => label(entry.key) + (entry.direction === -1 ? ' ↓' : ' ↑'))
						.join(' → ')
				: '掲載順'}</span
		>
	</div>
	{#if showBackToTable}<button
			class="back-to-table"
			onclick={backToTable}
			aria-label="表の先頭へ戻る">↑ 表の先頭</button
		>{/if}
</section>

<style>
	.project-table {
		--ink: #202d40;
		--muted: #58677b;
		--line: #dce3ec;
		--surface: #fff;
		--head: #edf2f8;
		--stripe: #f7f9fc;
		--accent: #245eae;
		--highlight: #eff5fd;
		position: relative;
		width: fit-content;
		max-width: 100%;
		margin-inline: auto;
		color: var(--ink);
		background: var(--surface);
		font:
			14px/1.45 Arial,
			'Yu Gothic UI',
			Meiryo,
			sans-serif;
		font-variant-numeric: tabular-nums;
		border: 1px solid var(--line);
		border-radius: 8px;
	}
	.project-table * {
		box-sizing: border-box;
	}
	button,
	select,
	input {
		font: inherit;
	}
	button {
		border: 0;
		background: none;
		color: var(--accent);
		cursor: pointer;
	}
	button:disabled {
		color: #9ca5af;
		cursor: default;
	}
	button:focus-visible,
	a:focus-visible,
	select:focus-visible,
	input:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	select {
		border: 1px solid #cbd5e2;
		border-radius: 5px;
		background: #fff;
		color: var(--ink);
		padding: 4px 6px;
	}
	input {
		accent-color: var(--accent);
	}
	.toolbar,
	.footer {
		padding: 10px 14px;
		border-bottom: 1px solid var(--line);
	}
	.project-table.dark {
		--ink: #edf3fb;
		--muted: #bdcbe0;
		--line: #43536a;
		--surface: #202b3b;
		--head: #2c3a4e;
		--stripe: #263345;
		--accent: #a4c8ff;
		--highlight: #34465d;
	}
	.dark select,
	.dark .popover,
	.dark .detail-table table {
		background: var(--surface);
		color: var(--ink);
	}
	.dark .detail-row > td {
		background: var(--head);
	}
	.dark .track,
	.dark .distribution {
		background: #43536a;
	}
	.dark .external {
		fill: #bdcbe0;
	}
	.toolbar,
	.footer,
	.reward-control,
	.options {
		display: flex;
		align-items: center;
		gap: 10px;
		flex-wrap: wrap;
	}
	.toolbar {
		justify-content: space-between;
		color: var(--muted);
		font-size: 12px;
	}
	.toolbar-actions {
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.theme-toggle {
		font-size: 18px;
		line-height: 1;
		min-width: 30px;
		min-height: 30px;
	}
	.settings-toggle {
		font-size: 13px;
	}
	.controls {
		position: relative;
		padding: 0;
		text-align: left;
	}
	.mobile-reward-controls {
		display: none;
	}
	.reward-control {
		gap: 4px;
	}
	.reward-actions {
		display: flex;
		align-items: center;
		justify-content: flex-end;
		flex-wrap: wrap;
		gap: 4px;
		margin-left: auto;
	}
	.reward-control select {
		border: 0;
		border-bottom: 1px solid var(--line);
		border-radius: 0;
		background: transparent;
		color: var(--ink);
		padding: 2px 3px;
		font-size: 13px;
	}
	.dark .reward-control select {
		background: transparent;
	}
	.info-toggle {
		width: 20px;
		min-height: 24px;
		padding: 0;
		display: inline-grid;
		place-items: center;
		color: var(--muted);
	}
	.info-toggle span {
		width: 13px;
		height: 13px;
		border: 1px solid var(--muted);
		border-radius: 50%;
		font-size: 9px;
		line-height: 11px;
		text-align: center;
		font-weight: 600;
	}
	.reward-info {
		width: min(320px, 80vw);
		white-space: normal;
		font-weight: 400;
		line-height: 1.5;
	}
	.reward-info p {
		margin: 0;
	}
	.reward-control strong {
		font-size: 13px;
		margin-right: 0;
	}
	.reward-control button,
	.mobile-controls button {
		font-size: 13px;
	}
	.muted {
		color: var(--muted);
	}
	.settings {
		padding: 12px 14px;
		background: var(--head);
		border-bottom: 1px solid var(--line);
		display: flex;
		gap: 25px;
		flex-wrap: wrap;
		font-size: 13px;
	}
	.options {
		align-self: flex-start;
	}
	.options label {
		white-space: nowrap;
	}
	.priority {
		display: grid;
		gap: 5px;
	}
	.priority small {
		color: var(--muted);
	}
	.popover {
		position: absolute;
		z-index: 8;
		top: 100%;
		right: 12px;
		background: #fff;
		border: 1px solid var(--line);
		border-radius: 8px;
		box-shadow: 0 8px 24px #172f5128;
		padding: 12px;
		min-width: 200px;
		display: grid;
		gap: 8px;
		font-size: 13px;
	}
	.popover button {
		text-align: left;
	}
	.column-filter.filter-active {
		font-weight: 700;
		text-decoration: underline;
		text-underline-offset: 3px;
	}
	.column-popover {
		position: fixed;
		right: auto;
		width: min(300px, calc(100vw - 16px));
		max-height: calc(100dvh - 16px);
		overflow-y: auto;
		z-index: 30;
	}
	.column-label {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
	}
	.column-label select,
	.column-label input {
		width: 70%;
		min-width: 0;
	}
	.column-popover input[type='number'] {
		padding: 4px 6px;
		border: 1px solid var(--line);
		border-radius: 5px;
		color: var(--ink);
		background: var(--surface);
	}
	.column-popover input[type='range'] {
		width: 100%;
	}
	.column-actions {
		display: flex;
		justify-content: space-between;
		gap: 6px;
	}
	.filter-error {
		margin: 0;
		color: #b42318;
	}
	.checks {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 7px;
	}
	.mobile-price-sort {
		display: none;
	}
	.price-sort label {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
	}
	.event-popover {
		top: 140px;
		right: 8px;
	}
	.event-popover label {
		display: flex;
		justify-content: space-between;
		gap: 12px;
		align-items: center;
	}
	.event-popover > div {
		display: flex;
		justify-content: space-between;
		gap: 6px;
	}
	.table-wrap {
		width: 100%;
		overflow-x: auto;
	}
	table {
		border-collapse: separate;
		border-spacing: 0;
		font: inherit;
		font-variant-numeric: tabular-nums;
	}
	.main {
		width: max-content;
		table-layout: fixed;
		font-size: 15px;
	}
	.col-position {
		width: 40px;
	}
	.col-name {
		width: 235px;
	}
	.col-fund {
		width: 175px;
	}
	.col-reward {
		width: 53px;
	}
	.col-amount {
		width: 140px;
	}
	.col-disclose {
		width: 55px;
	}
	.col-goal {
		width: 120px;
	}
	.col-period {
		width: 115px;
	}
	.col-event {
		width: 85px;
	}
	.main th,
	.main td {
		padding: 8px 7px;
		text-align: right;
		vertical-align: middle;
	}
	.main thead th {
		background: var(--head);
		color: var(--muted);
		font-size: 13px;
		font-weight: 600;
	}
	.main thead tr:first-child th {
		border-bottom: 1px solid var(--line);
	}
	.main thead tr:nth-child(2) th {
		height: 34px;
	}
	.main th.position,
	.main td.position {
		width: 40px;
		text-align: center;
		position: sticky;
		left: 0;
		z-index: 2;
		background: var(--surface);
	}
	.main th.namehead,
	.main th.namecell {
		width: 250px;
		text-align: left;
		position: sticky;
		left: 40px;
		z-index: 2;
		background: var(--surface);
		padding: 0;
		border-right: 1px solid var(--line);
	}
	.main th.namehead {
		padding: 8px 12px;
	}
	.namehead .arrow {
		vertical-align: middle;
	}
	.member-sort-status {
		margin-left: 5px;
		font-size: 11px;
		color: var(--muted);
		font-weight: 400;
	}
	.main th.rewardhead,
	.main td.reward-stack {
		border-left: 1px solid var(--line);
		border-right: 1px solid var(--line);
	}
	.main .reward-first {
		border-left: 1px solid var(--line);
	}
	.main .reward-last {
		border-right: 1px solid var(--line);
	}
	.main thead .position,
	.main thead .namehead {
		z-index: 4;
		background: var(--head);
	}
	.main tr.stripe > td,
	.main tr.stripe > th {
		background: var(--stripe);
	}
	.main tbody tr:not(.detail-row):hover > td,
	.main tbody tr:not(.detail-row):hover > th {
		background: var(--highlight);
	}
	.fundhead,
	.fund {
		width: 175px;
	}
	.amounthead,
	.amount {
		width: 140px;
	}
	.main th.disclosehead,
	.main td.detail-toggle {
		text-align: center;
	}
	.goalhead,
	.goal {
		width: 125px;
	}
	.periodhead,
	.period {
		width: 120px;
	}
	.eventhead,
	.event {
		width: 85px;
	}
	.event {
		white-space: nowrap;
	}
	.event .event-tag {
		display: block;
		width: max-content;
		max-width: 100%;
		margin-left: auto;
		padding: 1px 5px;
		border-radius: 4px;
		white-space: normal;
	}
	.event .graduation {
		color: #633b89;
		background: #f0e8f8;
	}
	.event .birthday-graduation {
		color: #805133;
		background: #f8eada;
	}
	.event .birthday-graduation-alt {
		color: #285c70;
		background: #e0f0f4;
	}
	.event .joint {
		color: #326044;
		background: #e2f2e6;
	}
	.event .special {
		color: #8a4930;
		background: #fae7db;
	}
	.dark .event .graduation {
		color: #e2c9f6;
		background: #4a385c;
	}
	.dark .event .birthday-graduation {
		color: #f2d3ad;
		background: #59483a;
	}
	.dark .event .birthday-graduation-alt {
		color: #b5e2ed;
		background: #304d59;
	}
	.dark .event .joint {
		color: #b8e1c0;
		background: #304f3b;
	}
	.dark .event .special {
		color: #ffd0b6;
		background: #603f34;
	}
	.goal .goal-rate {
		display: block;
		width: max-content;
		margin: 3px 0 0 auto;
		padding: 0 5px;
		border-radius: 3px;
		font-size: 12px;
		line-height: 1.4;
	}
	.goal-rate-label {
		display: block;
		font-size: 12px;
		font-weight: 400;
	}
	.fund b,
	.amount b {
		font-size: 16px;
		white-space: nowrap;
	}
	.fund b {
		display: inline-block;
		font-size: 17px;
		width: 160px;
		max-width: 100%;
		text-align: right;
		padding: 0 5px;
		border-radius: 3px;
	}
	.tier-one {
		color: #59462e;
		background: #fff7ee;
	}
	.tier-two {
		color: #76283a;
		background: #ffcccf;
	}
	.tier-three {
		color: #7f2b0b;
		background: #ffb995;
	}
	.tier-four {
		color: #301400;
		background: #ff7200;
	}
	.fund small,
	.amount small,
	.period small,
	.event small,
	.eventhead small {
		display: block;
		color: var(--muted);
		font-size: 13px;
		margin-top: 3px;
		font-weight: 400;
	}
	.fund .fund-average {
		display: grid;
		grid-template-columns: 29px 60px 26px minmax(0, 1fr);
		width: 160px;
		max-width: 100%;
		margin-left: auto;
		text-align: left;
		white-space: nowrap;
	}
	.fund-average > span:first-child {
		padding-left: 4px;
	}
	.fund-average > span:nth-child(2) {
		text-align: right;
	}
	.fund-count {
		text-align: right;
	}
	.fund-slash {
		text-align: center;
	}
	.fund-heading-slash {
		margin-inline: 5px;
	}
	.amount .amount-difference {
		display: grid;
		grid-template-columns: 1fr max-content;
		gap: 8px;
		align-items: baseline;
		width: 125px;
		max-width: 100%;
		margin-left: auto;
		text-align: left;
		white-space: nowrap;
	}
	.amount-difference span:last-child {
		text-align: right;
	}
	.amount-difference span:first-child {
		text-align: right;
		font-size: 12px;
	}
	.date-separator {
		display: none;
	}
	.rewardhead {
		text-align: left !important;
	}
	.pricehead {
		text-align: right;
		white-space: nowrap;
		padding: 4px 7px 4px 2px !important;
	}
	.price-sort-slot {
		display: inline-flex;
		width: 16px;
		height: 26px;
		vertical-align: middle;
		align-items: center;
		justify-content: center;
	}
	.pricehead .price-sort-slot .arrow {
		width: 16px;
		min-width: 16px;
		padding: 0;
	}
	.arrow {
		padding: 0 2px;
		min-width: 16px;
		min-height: 26px;
		font-size: 12px;
		color: #75869b;
	}
	.sort-indicator {
		display: inline-flex;
		flex-direction: column;
		vertical-align: middle;
		font-size: 10px;
		line-height: 7px;
		color: #a3afbf;
	}
	.sort-indicator .chosen {
		color: var(--accent);
	}
	.active,
	.arrow.active {
		color: var(--accent);
		font-weight: 700;
	}
	.pricehead .arrow {
		animation: reveal-sort 0.2s ease-out;
	}
	@keyframes reveal-sort {
		from {
			opacity: 0;
			transform: translateX(5px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}
	.member-wrap {
		display: flex;
		align-items: stretch;
		min-height: 68px;
	}
	.member-wrap a {
		flex: 1;
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 8px 0 8px 10px;
		color: var(--ink);
		text-decoration: none;
		min-width: 0;
	}
	.member-wrap a:hover b {
		text-decoration: underline;
		color: var(--accent);
	}
	.member-wrap img {
		width: 40px;
		height: 40px;
		object-fit: cover;
		border-radius: 6px;
		flex: none;
	}
	.member-wrap b {
		font-size: 16px;
		overflow-wrap: anywhere;
	}
	.member-wrap small {
		display: flex;
		align-items: baseline;
		gap: 7px;
		color: var(--muted);
		font-size: 14px;
		padding-left: 4px;
		font-weight: 400;
		overflow-wrap: anywhere;
	}
	.external {
		display: inline-block;
		width: 14px;
		height: 14px;
		flex: none;
		fill: #8d8d8d;
		vertical-align: -2px;
	}
	.disclose {
		width: 44px;
		min-height: 44px;
		flex: none;
		color: var(--muted);
		font-size: 20px;
	}
	.disclose:hover,
	.disclose[aria-expanded='true'] {
		color: var(--accent);
		background: var(--highlight);
	}
	.reward {
		text-align: right;
		white-space: nowrap;
		padding: 0 7px;
	}
	.main td.reward-stack {
		padding: 5px 0;
	}
	.reward-values {
		display: grid;
		width: 100%;
	}
	.reward-distribution {
		padding: 4px 7px 0;
		text-align: left;
	}
	.mobile-price {
		display: none;
	}
	.track {
		display: block;
		height: 3px;
		margin-top: 5px;
		background: #e8edf4;
		border-radius: 2px;
	}
	.track span {
		display: block;
		height: 100%;
		background: #7fa5d6;
		border-radius: 2px;
	}
	.distribution {
		display: flex;
		width: 100%;
		height: 22px;
		background: #edf1f6;
		overflow: hidden;
		border-radius: 3px;
	}
	.segment {
		background: var(--segment-color);
		color: white;
		font-size: 12px;
		display: flex;
		align-items: center;
		justify-content: center;
		line-height: 1;
		overflow: hidden;
		white-space: nowrap;
		text-align: center;
		container: reward-segment / inline-size;
	}
	.segment span {
		padding: 0 3px;
	}
	.hidden-segment {
		background: #778493;
	}
	@container reward-segment (max-width: 70px) {
		.segment span {
			display: none;
		}
	}
	.distribution-labels {
		display: flex;
		width: 100%;
		font-size: 11px;
		margin-top: 3px;
	}
	.distribution-labels span {
		flex: 1 1 0;
		min-width: 0;
		padding: 0 2px;
		text-align: center;
		line-height: 1.3;
		overflow-wrap: anywhere;
		color: var(--segment-color);
	}
	.distribution-labels span + span {
		border-left: 1px solid var(--line);
	}
	.distribution-labels .hidden-label {
		color: var(--muted);
	}
	.dark .distribution-labels .hidden-label {
		color: var(--muted);
	}
	.detail-row > td {
		background: #f0f4f9;
		padding: 15px 18px;
		text-align: left;
	}
	.detail {
		display: grid;
		grid-template-columns: minmax(220px, 300px) minmax(370px, 560px);
		justify-content: end;
		gap: 18px;
		text-align: left;
	}
	.summary strong {
		font-size: 14px;
	}
	.project-note {
		margin: 7px 0;
		color: var(--ink);
		font-size: 13px;
		line-height: 1.5;
	}
	.summary div {
		display: flex;
		justify-content: space-between;
		gap: 10px;
		margin-top: 7px;
		color: var(--muted);
		font-size: 14px;
	}
	.summary b {
		color: var(--ink);
	}
	.detail-table {
		overflow-x: auto;
	}
	.detail-table table {
		width: 100%;
		background: #fff;
		font-size: 14px;
	}
	.detail-table th,
	.detail-table td {
		padding: 5px !important;
		border-bottom: 1px solid var(--line);
	}
	.milestones {
		grid-column: 1/-1;
		font-size: 13px;
	}
	.milestones > div {
		margin-top: 5px;
	}
	.milestones b {
		display: inline-block;
		min-width: 110px;
	}
	.empty {
		text-align: center;
		padding: 22px;
		color: var(--muted);
	}
	.footer {
		border: 0;
		border-top: 1px solid var(--line);
		font-size: 12px;
		color: var(--muted);
	}
	.footer button {
		min-height: 32px;
	}
	.back-to-table {
		position: fixed;
		right: 18px;
		bottom: 18px;
		z-index: 20;
		padding: 9px 12px;
		border: 1px solid var(--line);
		border-radius: 6px;
		background: var(--surface);
		box-shadow: 0 4px 14px #172f5133;
	}
	.mobile-controls {
		display: none;
	}
	.sr-only {
		position: absolute;
		width: 1px;
		height: 1px;
		padding: 0;
		margin: -1px;
		overflow: hidden;
		clip: rect(0, 0, 0, 0);
		white-space: nowrap;
		border: 0;
	}
	@media (max-width: 1000px) {
		.project-table {
			width: 100%;
		}
		.mobile-reward-controls {
			display: block;
			padding: 10px 14px;
			border-bottom: 1px solid var(--line);
		}
		.mobile-price-sort {
			display: grid;
			gap: 4px;
		}
		.main {
			width: 100%;
			min-width: 0;
			display: block;
		}
		.main > thead {
			display: none;
		}
		.main > tbody {
			display: block;
		}
		.main tr:not(.detail-row) {
			display: grid;
			grid-template-columns: repeat(4, minmax(0, 1fr));
			gap: 4px 0;
			padding: 10px 8px;
			border-bottom: 1px solid var(--line);
		}
		.main tr:not(.detail-row) > * {
			border: 0;
			position: static;
			width: auto !important;
			min-width: 0;
			background: transparent !important;
			padding: 2px 4px;
		}
		.main td.position {
			grid-column: 1;
			grid-row: 1;
			text-align: left;
			align-self: center;
		}
		.main th.namecell {
			grid-column: 1/3;
			grid-row: 1;
			padding-left: 24px;
		}
		.member-wrap {
			min-height: 48px;
		}
		.member-wrap a {
			padding: 3px;
		}
		.main td.event {
			grid-column: 3;
			grid-row: 1;
			align-self: center;
		}
		.main td.detail-toggle {
			grid-column: 4;
			grid-row: 1;
			align-self: center;
			text-align: right;
		}
		.main td.fund {
			grid-column: 1/-1;
			grid-row: 2;
			text-align: left;
		}
		.fund .fund-average {
			margin-left: 0;
		}
		.main td.amount {
			grid-column: 1/-1;
		}
		.main td.goal {
			grid-column: 1/-1;
			text-align: left;
		}
		.goal .goal-rate {
			display: inline-block;
			margin-left: 8px;
		}
		.main td.goal::before {
			content: '最終目標額  ';
			color: var(--muted);
			font-size: 11px;
		}
		.main td.period {
			grid-column: 1/-1;
			grid-row: 3;
			text-align: left;
			font-size: 11px;
		}
		.main td.period br {
			display: none;
		}
		.main td.period .date-separator {
			display: inline;
		}
		.main td.period small {
			display: inline;
		}
		.main td.reward-stack {
			grid-column: 1/-1;
			padding: 2px 4px;
		}
		.reward-values {
			grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
		}
		.reward {
			padding: 5px 3px;
		}
		.mobile-price {
			display: block;
			color: var(--muted);
			font-size: 11px;
		}
		.detail-row,
		.detail-row > td {
			display: block;
			width: 100%;
		}
		.detail {
			grid-template-columns: 1fr;
		}
		.detail-table {
			min-width: 0;
		}
		.mobile-controls {
			display: flex;
			flex-wrap: wrap;
			justify-content: space-between;
			align-items: center;
			gap: 10px;
			padding: 8px 14px;
			border-bottom: 1px solid var(--line);
			font-size: 12px;
		}
		.event-popover {
			top: 165px;
		}
		.footer label {
			margin-left: 0;
		}
	}
	@media (max-width: 450px) {
		.project-table {
			border-radius: 0;
		}
		.reward-control {
			gap: 6px;
		}
		.reward-control strong {
			width: 100%;
		}
		.detail-row > td {
			padding: 10px 6px;
		}
		.detail-table table {
			font-size: 12px;
		}
		.detail-table th,
		.detail-table td {
			padding: 4px 2px !important;
		}
		.footer {
			gap: 5px 8px;
		}
		.member-wrap img {
			width: 34px;
			height: 34px;
		}
		.member-wrap b {
			font-size: 16px;
		}
		.period {
			overflow-wrap: anywhere;
		}
	}
	@media (pointer: coarse) {
		button,
		select {
			min-height: 44px;
		}
		.arrow {
			min-width: 32px;
		}
		.reward-control button {
			min-height: 44px;
		}
		.reward-control .info-toggle {
			width: 44px;
		}
		.disclose {
			min-width: 44px;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.pricehead .arrow {
			animation: none;
		}
	}
</style>
