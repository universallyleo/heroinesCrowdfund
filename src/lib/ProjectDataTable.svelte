<script>
	// @ts-nocheck
	import { groupName } from './groupNames.js';
	import { tick } from 'svelte';
	import {
		metricNames,
		migrateRewardMetric,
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
	import MemberFilter from './MemberFilter.svelte';
	import HorizontalScrollbar from './HorizontalScrollbar.svelte';
	import { applyFundingFilters, applyMemberFilters, createAgencyState, filterAgencyRows, resetFilters } from './agencyState.js';
	import { agencyColors, fundingColor, goalBandIndex, goalColor as colorGoal, goalColorDescription, rewardColor as colorReward } from './agencyColors.js';

	const defaults = () => ({
		page: 1,
		pageSize: 20,
		sort: null,
		secondary: [],
		metric: '支援数',
		priceSortBasis: 'order',
		listingOrder: false,
		hidden: [],
		open: [],
		stripe: true,
		showLogo: true,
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
		swapDifferenceColors = $bindable(false),
		mobileLayout = $bindable('ranking'),
		lastMobileLayout = $bindable('ranking'),
		tableState = $bindable(internalState)
	} = $props();
	let settingsOpen = $state(false),
		columnsOpen = $state(false),
		eventOpen = $state(false),
		infoOpen = $state(false);
	let eventYear = $state(''),
		eventType = $state(''),
		eventOrder = $state('');
	let secondaryDraft = $state([]);
	let mobilePanel = $state('');
	let mobileAnchor = $state(null);
	let layoutDraft = $state('ranking');
	let logoDraft = $state(true);
	let mobilePcLogo = $derived(tableState.mobilePcLogo ?? false);
	let stripeDraft = $state(true);
	let differenceColorsDraft = $state(false);
	let mobileDraft = $state(null);
	let mobileError = $state('');
	let mobileSortKey = $state('');
	let mobileSortDirection = $state('-1');
	let mobilePrice = $state('');
	let mobileMetric = $state('支援数');
	$effect(() => {
		if (mobileLayout === 'cards') mobileLayout = 'ranking';
	});
	$effect(() => {
		const metric = migrateRewardMetric(tableState.metric);
		if (metric !== tableState.metric) tableState.metric = metric;
	});
	let mobileMemberGroups = $derived(groupedMembers(mobileDraft));
	let mobileFilterMembers = $derived([...new Set(mobileMemberGroups.flatMap((group) => group.members))]);
	async function openMobilePanel(panel, event) {
		mobileAnchor = event.currentTarget;
		mobileError = '';
		if (panel === 'filter' && !mobileDraft) mobileDraft = structuredClone($state.snapshot(tableState.mobileFilterDraft ?? tableState.draft));
		if (panel === 'settings') {
			layoutDraft = mobileLayout;
			logoDraft = mobileLayout === 'pc' ? mobilePcLogo : tableState.showLogo;
			stripeDraft = tableState.stripe;
			differenceColorsDraft = swapDifferenceColors;
			secondaryDraft = tableState.secondary.map((x) => ({ ...x }));
		}
		if (panel === 'sort') {
			const sort = tableState.sort;
			mobileSortKey = sort?.key.startsWith('price:') ? 'price' : sort?.key ?? '';
			mobilePrice = sort?.key.startsWith('price:') ? sort.key.slice(6) : String(visible[0] ?? '');
			mobileMetric = tableState.priceSortBasis === 'ratio' ? ratioMetric : valueMetric;
			mobileSortDirection = String(sort?.direction ?? -1);
		}
		mobilePanel = panel;
		await tick();
		tableSection?.querySelector('.phone-sheet button')?.focus();
	}
	function closeMobilePanel() {
		if (mobilePanel === 'filter' && mobileDraft) tableState.mobileFilterDraft = structuredClone($state.snapshot(mobileDraft));
		mobilePanel = '';
		mobileAnchor?.focus();
	}
	function applyMobileSort() {
		if (mobileSortKey === 'price') {
			tableState.metric = mobileMetric.startsWith('金額') ? '金額' : '支援数';
			tableState.priceSortBasis = mobileMetric.endsWith('比') ? 'ratio' : 'value';
		}
		tableState.sort = mobileSortKey ? { key: mobileSortKey === 'price' ? 'price:' + mobilePrice : mobileSortKey, direction: Number(mobileSortDirection) } : null;
		tableState.listingOrder = !mobileSortKey;
		tableState.page = 1;
		closeMobilePanel();
	}
	function applyMobileFilter() {
		if (!Number.isInteger(mobileDraft.minFund) || !Number.isInteger(mobileDraft.maxFund) || mobileDraft.minFund > mobileDraft.maxFund || mobileDraft.minFund < fundBounds.minFund || mobileDraft.maxFund > fundBounds.maxFund) {
			mobileError = '支援額の範囲を確認してください。';
			return;
		}
		tableState.draft = structuredClone($state.snapshot(mobileDraft));
		tableState.applied = structuredClone($state.snapshot(mobileDraft));
		tableState.year = mobileDraft.year;
		tableState.type = mobileDraft.type;
		onEventApply?.(mobileDraft.year, mobileDraft.type);
		tableState.page = 1;
		mobileDraft = null;
		tableState.mobileFilterDraft = null;
		closeMobilePanel();
	}
	function applyMobileSettings() {
		mobileLayout = layoutDraft;
		if (layoutDraft !== 'pc') lastMobileLayout = 'ranking';
		tableState.secondary = secondaryDraft.map((x) => ({ ...x }));
		if (layoutDraft === 'pc') tableState.mobilePcLogo = logoDraft;
		else tableState.showLogo = logoDraft;
		tableState.stripe = stripeDraft;
		swapDifferenceColors = differenceColorsDraft;
		closeMobilePanel();
	}
	async function toggleAllDetails() {
		const stickyBottom = tableSection?.querySelector('.phone-toolbar')?.getBoundingClientRect().bottom ?? 0;
		const anchor = [...(tableSection?.querySelectorAll('.phone-ranking article') ?? [])].find((element) => element.getBoundingClientRect().bottom > stickyBottom);
		const before = anchor?.getBoundingClientRect().top;
		const ids = pageRows.map(projectId);
		const allOpen = ids.every((id) => tableState.open.includes(id));
		if (allOpen) tableState.open = tableState.open.filter((id) => !ids.includes(id));
		else {
			tableState.open = [...new Set([...tableState.open, ...ids])];
			if (loadMilestones) for (const row of pageRows) if (!details[keyFor(row)]) fetchDetails(row);
		}
		await tick();
		if (anchor && before != null) window.scrollBy(0, anchor.getBoundingClientRect().top - before);
	}
	let details = $state({});
	let tableSection = $state(null);
	let tableWrap = $state(null);
	let tableElement = $state(null);
	let horizontalPosition = $state(0);
	let scrollViewportWidth = $state(0);
	let scrollbarBounds = $state({ left: 0, width: 0, visible: false });
	let scrollWidth = $state(0);
	let memberColumnWidth = $state(250);
	let hasHorizontalOverflow = $state(false);
	$effect(() => {
		if (!tableWrap || !tableElement) return;
		const update = () => {
			scrollWidth = tableWrap.scrollWidth;
			scrollViewportWidth = tableWrap.clientWidth;
			memberColumnWidth = tableElement.querySelector('.namehead')?.getBoundingClientRect().width ?? 250;
			hasHorizontalOverflow = tableWrap.scrollWidth > tableWrap.clientWidth + 1;
			updateScrollPosition();
		};
		const observer = new ResizeObserver(update);
		observer.observe(tableWrap);
		observer.observe(tableElement);
		update();
		return () => observer.disconnect();
	});
	let showBackToTable = $state(false);
	let filterPanel = $state('');
	let filterAnchor = $state(null);
	let filterPosition = $state({ top: 0, left: 0 });
	let filterError = $state('');
	let memberSortPrimary = $state('');
	let memberSortSecondary = $state('');
	$effect(() => {
		if (mobileDraft?.member && !mobileFilterMembers.includes(mobileDraft.member)) mobileDraft.member = '';
	});
	const memberSortKeys = ['group', 'member'];
	const sortChoice = (entry) =>
		entry && memberSortKeys.includes(entry.key) ? `${entry.key}:${entry.direction}` : '';
	const parseSortChoice = (value) => {
		const [key, direction] = value.split(':');
		return value ? { key, direction: Number(direction) } : null;
	};
	const collator = new Intl.Collator('ja');
	function groupedMembers(draft) {
		if (!filterView || !draft) return [];
		const groups = new Map([...draft.groups].sort(collator.compare).map((group) => [group, new Set()]));
		const rows = filterAgencyRows(filterView.processedData, { ...draft, member: '', excludedMembers: [], year: '', type: '', minFund: -Infinity, maxFund: Infinity });
		for (const row of rows) {
			for (const group of row.group) {
				const members = groups.get(group);
				if (members) for (const name of row.member.split(',')) members.add(name.trim());
			}
		}
		return [...groups].filter(([, members]) => members.size).map(([group, members]) => ({ group, members: [...members].sort(collator.compare) }));
	}
	let groupsAvailable = $derived(
		filterView ? [...filterView.gpMap.keys()].sort(collator.compare) : []
	);
	let filterMemberGroups = $derived(groupedMembers(tableState.draft));
	let filterMembers = $derived([...new Set(filterMemberGroups.flatMap((group) => group.members))]);
	let fundBounds = $derived(filterView ? createAgencyState(filterView).draft : null);
	let memberFiltered = $derived(
		filterView &&
			tableState.applied &&
			(tableState.applied.groups.length !== groupsAvailable.length || tableState.applied.excludedCollaborations?.length || tableState.applied.member || tableState.applied.excludedMembers?.length)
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
		const width = Math.min(filterPanel === 'member' ? 370 : 300, window.innerWidth - 16);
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
			memberSortPrimary = tableState.sort ? sortChoice(tableState.sort) : tableState.listingOrder || !tableState.secondary.length ? 'project' : '';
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
				tableState.draft.excludedCollaborations = [];
				tableState.draft.member = '';
				tableState.draft.excludedMembers = [];
				if (memberSortKeys.includes(tableState.sort?.key)) tableState.sort = null;
				tableState.secondary = tableState.secondary.filter(
					(entry) => !memberSortKeys.includes(entry.key)
				);
			} else if (memberSortPrimary === 'project') {
				tableState.sort = null;
				tableState.listingOrder = true;
			} else {
				const primary = parseSortChoice(memberSortPrimary) ?? tableState.sort;
				const secondary = parseSortChoice(memberSortSecondary);
				if (secondary && (!primary || primary.key === secondary.key)) {
					filterError = primary
						? '最初と次の並び順は異なる項目を選んでください。'
						: '最初の並び順を選んでください。';
					return;
				}
				if (memberSortPrimary) { tableState.sort = primary; tableState.listingOrder = false; }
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
		goalDifference: '目標との差額',
		goalRate: '達成率',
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
			合同生誕祭: 'joint'
		})[eventTypeOf(row).trim()] ?? '';
	const count = (row) => row.totalpatrons ?? row.rest ?? 0;
	let colorScheme = $derived(agencyColors[agencyId] ?? agencyColors.heroines);
	const fmt = (v) => Number(v).toLocaleString('ja-JP');
	// Prices are sorted low to high; keep their colours stable when columns are hidden.
	const rewardColor = (index, count, price) => colorReward(colorScheme, index, count, price);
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
	function goalDifference(row) {
		return Number.isFinite(row.finalGoalYen) && row.finalGoalYen > 0 && Number.isFinite(row.total)
			? row.total - row.finalGoalYen
			: null;
	}
	function signedMoney(value) {
		return value == null ? '—' : (value > 0 ? '+' : '') + money(value);
	}
	function differenceTone(value, swapped = swapDifferenceColors) {
		if (value == null || value === 0) return '';
		return (value > 0) !== swapped ? 'difference-red' : 'difference-green';
	}
	const goalColor = (percentage) => colorGoal(colorScheme, percentage);
	const goalTextColor = (percentage) =>
		colorScheme.goal.textColors?.[goalBandIndex(colorScheme, percentage)] ?? rewardTextColor(goalColor(percentage));
	function updateScrollPosition() {
		positionFilter();
		if (!tableSection) return;
		const rect = tableSection.getBoundingClientRect();
		showBackToTable = rect.height > window.innerHeight && rect.top < -80;
		if (tableWrap) {
			const tableRect = tableWrap.getBoundingClientRect();
			const header = tableElement?.querySelector('.namehead');
			const mobilePC = mobileLayout === 'pc' && window.innerWidth < 960;
			const clipped = mobilePC ? Math.min(horizontalPosition, Math.max(0, (header?.getBoundingClientRect().width ?? 0) - 42)) : 0;
			const frozenEdge = (header?.getBoundingClientRect().right ?? tableRect.left) - clipped;
			const left = Math.max(0, tableRect.left, frozenEdge);
			const right = Math.min(window.innerWidth, tableRect.right);
			scrollbarBounds = { left, width: Math.max(0, right - left), visible: tableRect.top < window.innerHeight && tableRect.bottom > 0 };
		}
	}
	function backToTable() {
		const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		tableSection?.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
	}
	const metricLabel = (metric) => metric;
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
	let valueMetric = $derived(tableState.metric.startsWith('金額') ? '金額' : '支援数');
	let ratioMetric = $derived(valueMetric === '金額' ? '金額比' : '支援数比');
	let sortMetric = $derived(tableState.priceSortBasis === 'ratio' ? ratioMetric : valueMetric);
	let sorted = $derived(tableState.listingOrder ? [...filtered] : sortProjects(filtered, tableState.sort, tableState.secondary, sortMetric));
	let pageSize = $derived(
		tableState.pageSize === 'all' ? Math.max(1, sorted.length) : tableState.pageSize
	);
	let pageCount = $derived(Math.max(1, Math.ceil(sorted.length / pageSize)));
	let page = $derived(Math.min(Math.max(1, tableState.page), pageCount));
	let pageRows = $derived(sorted.slice((page - 1) * pageSize, page * pageSize));
	$effect(() => {
		if (!loadMilestones) return;
		for (const row of pageRows) {
			if (tableState.open.includes(projectId(row)) && !details[keyFor(row)]) fetchDetails(row);
		}
	});
	$effect(() => {
		pageRows.length;
		tableState.open.length;
		const frame = requestAnimationFrame(updateScrollPosition);
		return () => cancelAnimationFrame(frame);
	});
	let sortChoices = $derived([
		'member',
		'group',
		'total',
		'average',
		'count',
		'subtotal',
		'difference',
		'goal',
		'goalDifference',
		'goalRate',
		'period',
		'year',
		...visible.map((p) => 'price:' + p)
	]);

	$effect(() => {
		if (tableState.metric.endsWith('比')) {
			tableState.priceSortBasis = 'ratio';
			tableState.metric = tableState.metric.startsWith('金額') ? '金額' : '支援数';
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
		tableState.listingOrder = false;
		if (key.startsWith('price:') && tableState.priceSortBasis === 'order') tableState.priceSortBasis = 'value';
		const dir = current(key);
		tableState.sort =
			dir === -1 ? { key, direction: 1 } : dir === 1 ? null : { key, direction: -1 };
		tableState.page = 1;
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
		else if (!clear && eventOrder) { tableState.sort = { key: 'year', direction: Number(eventOrder) }; tableState.listingOrder = false; }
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

{#snippet sortArrow(key, shown = true)}
	<button
		class:sort-hidden={!shown}
		disabled={!shown}
		aria-hidden={!shown}
		class:active={current(key)}
		class="arrow"
		type="button"
		onclick={() => changeSort(key)}
		aria-label={label(key) +
			'の並べ替え' +
			(current(key) === -1 ? '、降順' : current(key) === 1 ? '、昇順' : '')}
	>
		<span class="sort-indicator" aria-hidden="true">{current(key) === -1 ? '▼' : current(key) === 1 ? '▲' : '↕'}</span>
	</button>
{/snippet}

{#snippet stripePreview(enabled)}
	<span class="setting-example stripe-example" class:stripe-example-enabled={enabled} aria-hidden="true"><span>1</span><span>2</span></span>
{/snippet}

{#snippet logoPreview(enabled)}
	<span class="setting-example logo-example" aria-hidden="true">{#if enabled && Object.values(logos)[0]}<img src={Object.values(logos)[0]} alt="" />{/if}<span>メンバー</span></span>
{/snippet}

{#snippet differencePreview(swapped)}
	<span class="setting-example difference-example"><span class={differenceTone(100, swapped)}>+100円</span><span class={differenceTone(-100, swapped)}>−100円</span></span>
{/snippet}

{#snippet priorityPreview()}
	<div class="priority-example">同額の場合　{#if secondaryDraft.length}{#each secondaryDraft as item, i}{i ? ' → ' : ''}{label(item.key)} {item.direction === -1 ? '▼' : '▲'}{/each}{:else}掲載順{/if}</div>
{/snippet}

{#snippet detail(row)}
	<div class="detail" class:has-milestones={details[keyFor(row)]?.status === 'loading' || details[keyFor(row)]?.status === 'error' || details[keyFor(row)]?.data?.milestones?.length}>
		<div class="summary">
			<strong>{member(row)} {row.eventYear}年 {eventTypeOf(row)}</strong>
			{#if projectNotes[projectId(row)]?.text}
				<p class="project-note">{projectNotes[projectId(row)].text}</p>
			{/if}
			<div><span>総支援額</span><b>{money(row.total)}</b></div>
			<div class="summary-average"><span>平均</span><span>{count(row) ? money(row.total / count(row)) : '—'}</span><span>/</span><span>{fmt(count(row))}人</span></div>
			<div class="summary-divider"><span>リターン合計</span><b>{money(rewardTotal(row))}</b></div>
			<div><span>差額</span><b>{money(row.total - rewardTotal(row))}</b></div>
			<div class="summary-divider"><span>最終目標額</span><b>{money(row.finalGoalYen ?? null)}</b></div>
			<div><span>目標との差</span><b class={differenceTone(goalDifference(row))}>{signedMoney(goalDifference(row))}</b></div>
			<div><span>達成率</span>{#if goalPercentage(row) != null}{@const rate = goalPercentage(row)}<b class="summary-goal-rate" style:background={goalColor(rate)} style:color={goalTextColor(rate)}>{rate.toFixed(1)}%</b>{:else}<b>—</b>{/if}</div>
			<div class="summary-divider"><span>クラファ期間</span><b class="summary-period"><span>{row.start} 〜 {row.end}</span><small>{row.period != null ? row.period + '日' : '—'}</small></b></div>
		</div>
		<div class="detail-table">
			<table aria-label={member(row) + 'のリターン明細'}>
				<thead
					><tr><th>単価</th><th>支援数</th><th>小計</th><th>支援数比</th><th>金額比</th></tr></thead
				>
				<tbody
					>{#each rewards(row) as [p, n], i (p)}
						<tr
							><td class="detail-price"><span class="reward-color-key" style:background={rewardColor(i, rewards(row).length, p)} aria-hidden="true"></span>{money(p)}</td><td>{fmt(n)}</td><td>{money(p * n)}</td><td
								>{rewardValue(row, p, '支援数比') == null
									? '算出不可'
									: percent(rewardValue(row, p, '支援数比'))}</td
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
			<div class="milestones milestones-list">
				<strong>目標と達成内容</strong
				>{#each details[keyFor(row)].data.milestones as item, i (i)}<div>
						<b>{money(item.amountYen)}</b>
						<span>{item.unlock}</span>
					</div>{/each}
			</div>
		{/if}
	</div>
{/snippet}

{#snippet memberCell(row)}
	<div class="member-wrap">
		{#if (tableState.showLogo || (mobileLayout === 'pc' && mobilePcLogo)) && logos[primaryGroup(row)]}<img
				src={logos[primaryGroup(row)]}
				alt=""
				loading="lazy"
			/>{/if}
		<span><b>{member(row)}</b><small>
			<a class="project-link" href={row.url} target="_blank" rel="noopener noreferrer"
				aria-label={member(row) + ' ' + row.eventYear + '年 ' + eventTypeOf(row) + 'をCAMPFIREで開く'}><svg class="external" viewBox="0 0 24 24" aria-hidden="true"
						><path
							d="M18 19H6c-.55 0-1-.45-1-1V6c0-.55.45-1 1-1h5c.55 0 1-.45 1-1s-.45-1-1-1H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-6c0-.55-.45-1-1-1s-1 .45-1 1v5c0 .55-.45 1-1 1M14 4c0 .55.45 1 1 1h2.59l-9.13 9.13a.996.996 0 1 0 1.41 1.41L19 6.41V9c0 .55.45 1 1 1s1-.45 1-1V4c0-.55-.45-1-1-1h-5c-.55 0-1 .45-1 1"
						/></svg
					></a>
			<span title={groups(row).map((group) => groupName(group)).join(' / ')}>{groups(row).map((group) => groupName(group, true)).join(' / ')}</span></small></span>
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
					parts.length,
					p
				)}
				<div
					class="segment"
					style:width={value * 100 + '%'}
					style:--segment-color={color}
					style:color={rewardTextColor(color)}
				>
					<span>{priceLabel(p)}円 {percent(value)}</span>
				</div>
			{/each}
			{#if hiddenSum}<div class="segment hidden-segment" style:width={hiddenSum * 100 + '%'}>
					<span>非表示分 {percent(hiddenSum)}</span>
				</div>{/if}
		</div>
	{/if}
{/snippet}

{#snippet rewardControls()}
	<div class="controls">
		<div class="reward-control">
			<strong>リターン単価別</strong>
			<div class="reward-actions">
				<div class="metric-toggle" role="group" aria-label="表示する指標">
					<button aria-pressed={valueMetric === '支援数'} onclick={() => (tableState.metric = '支援数')}>支援数</button>
					<button aria-pressed={valueMetric === '金額'} onclick={() => (tableState.metric = '金額')}>支援金額</button>
				</div>
				<button
					class="info-toggle"
					aria-label="リターン表示の説明"
					aria-expanded={infoOpen}
					onclick={() => {
						infoOpen = !infoOpen;
						columnsOpen = false;
					}}><span aria-hidden="true">?</span></button
				>
				<button class="reward-sort" onclick={() => {
					tableState.priceSortBasis = tableState.priceSortBasis === 'ratio' ? 'order' : tableState.priceSortBasis === 'order' ? 'value' : 'ratio';
					if (tableState.priceSortBasis === 'order') { tableState.sort = null; tableState.listingOrder = false; }
				tableState.page = 1;
				}}>{tableState.priceSortBasis === 'order' ? '掲載順' : tableState.priceSortBasis === 'ratio' ? '比例順' : valueMetric === '支援数' ? '件数順' : '金額順'} ↕</button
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

	</div>
{/snippet}

{#snippet mobileBar(row)}
	{@const parts = rewards(row)}
	{#if parts.length && parts.some(([p]) => rewardValue(row, p, ratioMetric) != null)}
		<div class="mobile-bar" aria-hidden="true">
			{#each parts as [p], i (p)}
				{@const share = rewardValue(row, p, ratioMetric) ?? 0}
				{@const color = rewardColor(i, parts.length, p)}
				<div class="segment" style:width={share * 100 + '%'} style:--segment-color={color} style:color={rewardTextColor(color)}><span>{priceLabel(p)}円 {percent(share)}</span></div>
			{/each}
		</div>
	{:else}<span>算出不可</span>{/if}
{/snippet}

{#snippet mobileDetails(row)}
	{@const parts = rewards(row)}
	<div class="mobile-detail" id={'mobile-detail-' + agencyId + '-' + projectId(row)}>
		<div class="mobile-detail-header">
			<strong>{row.eventYear}年 {eventTypeOf(row)}</strong>
		</div>
		<div class="mobile-mix"><span>{metricLabel(ratioMetric)}</span>{@render mobileBar(row)}</div>
		<table aria-label={member(row) + 'のリターン内訳'}>
			<thead><tr><th>単価</th><th>支援数</th><th>支援数比</th><th>小計</th><th>金額比</th></tr></thead>
			<tbody>{#each parts as [p,n], i (p)}
				<tr class:chosen={tableState.sort?.key === 'price:' + p}>
					<td><span class="reward-color-key" style:background={rewardColor(i, parts.length, p)} aria-hidden="true"></span>{money(p)}</td><td>{fmt(n)}</td>
					<td>{rewardValue(row,p,'支援数比') == null ? '算出不可' : percent(rewardValue(row,p,'支援数比'))}</td>
					<td>{money(p*n)}</td><td>{rewardValue(row,p,'金額比') == null ? '算出不可' : percent(rewardValue(row,p,'金額比'))}</td>
				</tr>
			{/each}</tbody>
		</table>
		<div class="mobile-totals">
			<span>リターン合計</span><b>{money(rewardTotal(row))}</b><span class="mobile-total-difference"><span>差</span><span>{money(row.total - rewardTotal(row))}</span></span>
			<span>最終目標額</span><b>{money(row.finalGoalYen ?? null)}</b><span class="mobile-total-difference"><span>差</span><span class={differenceTone(goalDifference(row))} class:long-difference={Math.abs(goalDifference(row) ?? 0) >= 10_000_000}>{signedMoney(goalDifference(row))}</span><span class="mobile-total-rate">達成率 {#if goalPercentage(row) != null}{@const rate = goalPercentage(row)}<b class="mobile-goal-rate" style:background={goalColor(rate)} style:color={goalTextColor(rate)}>{rate.toFixed(1)}%</b>{:else}—{/if}</span></span>
			<span>クラファ期間</span><span class="mobile-duration-dates"><span>{row.start || '—'}</span><span>{row.end || '—'}</span></span><span class="mobile-duration-days">{row.period != null ? row.period + '日' : '—'}</span>
		</div>
		{#if projectNotes[projectId(row)]?.text}<p>{projectNotes[projectId(row)].text}</p>{/if}
		{#if details[keyFor(row)]?.status === 'loading'}<p role="status">目標を読み込んでいます…</p>
		{:else if details[keyFor(row)]?.status === 'error'}<p role="status">目標を読み込めませんでした。<button onclick={() => fetchDetails(row)}>再試行</button></p>
		{:else if details[keyFor(row)]?.data?.milestones?.length}
			<div class="milestones milestones-list"><strong>目標と達成内容</strong>{#each details[keyFor(row)].data.milestones as item}<div><b>{money(item.amountYen)}</b><span>{item.unlock}</span></div>{/each}</div>
		{/if}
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
			settingsOpen = false;
			infoOpen = false;
			if (mobilePanel) closeMobilePanel();
		}
	}}
/>
<section
	bind:this={tableSection}
	class="project-table"
	class:dark={darkMode}
	class:forced-pc={mobileLayout === 'pc'}
	class:pc-scrolled={horizontalPosition > 0}
	class:pc-vertical={horizontalPosition >= 150}
	class:phone-pc-logo={mobilePcLogo}
	class:desktop-logo-hidden={!tableState.showLogo}
	class:ranking-mode={mobileLayout === 'ranking'}
	style:--phone-member-clip={Math.min(horizontalPosition, Math.max(0, memberColumnWidth - 42)) + 'px'}
	aria-label="プロジェクト一覧"
>
	<div class="toolbar">
		<div class="toolbar-summary"><span aria-live="polite">{notice} 対象プロジェクト {sorted.length}件</span>
			<button class="reset-order" onclick={() => {
				tableState.sort = null;
				tableState.priceSortBasis = 'order';
				tableState.listingOrder = true;
				tableState.page = 1;
			}}>掲載順に戻す</button></div>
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
				<label><input type="checkbox" bind:checked={tableState.stripe} /> 交互の背景色 {@render stripePreview(tableState.stripe)}</label>
				<label><input type="checkbox" bind:checked={tableState.showLogo} /> グループロゴ {@render logoPreview(tableState.showLogo)}</label>
				<label><input type="checkbox" bind:checked={swapDifferenceColors} /> 差額の赤と緑を入れ替える {@render differencePreview(swapDifferenceColors)}</label>
			</div>
			<div class="priority">
				<div><strong>優先順</strong> <small>同じ値のプロジェクトを並べる順番</small></div>
				{@render priorityPreview()}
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
				<div class="priority-actions"><label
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
				<button class="settings-apply"
					onclick={() => {
						tableState.secondary = secondaryDraft.map((x) => ({ ...x }));
						tableState.listingOrder = false;
						tableState.page = 1;
						settingsOpen = false;
					}}>適用</button
				></div>
			</div>
		</div>
	{/if}
	<div class="phone-top">
		<div class="phone-top-actions">
			<button aria-label={darkMode ? 'ライトテーマ' : 'ダークテーマ'} onclick={() => darkMode = !darkMode}>{darkMode ? '☀' : '☾'}</button>
			<button onclick={(e) => openMobilePanel('settings', e)}>⚙ 詳細設定</button>
		</div>
		{#if mobileLayout === 'pc'}<button onclick={() => { mobileLayout = 'ranking'; lastMobileLayout = 'ranking'; }}>スマホ表示に戻す</button>{/if}
	</div>
	{#if mobileLayout !== 'pc'}
		<div class="phone-toolbar">
			<span aria-live="polite">{sorted.length} 件</span>
			<button onclick={(e) => openMobilePanel('sort', e)}>↕ 並べ替え</button>
			{#if filterView}<button onclick={(e) => openMobilePanel('filter', e)}>☰ 絞り込み</button>{/if}
			{#if mobileLayout === 'ranking'}<button onclick={toggleAllDetails} disabled={!pageRows.length} aria-expanded={pageRows.length > 0 && pageRows.every((r) => tableState.open.includes(projectId(r)))}>{pageRows.length > 0 && pageRows.every((r) => tableState.open.includes(projectId(r))) ? '全て閉じる' : '全て開く'}</button>{/if}
			{#if tableState.sort}<small>{label(tableState.sort.key)} {tableState.sort.direction === -1 ? '▼' : '▲'}</small>{/if}
			{#if filterView && (memberFiltered || fundingFiltered || tableState.year || tableState.type)}
				<small>絞り込み:
					{#if memberFiltered}<span>{tableState.applied.member || 'グループ ' + tableState.applied.groups.length + '件'}{tableState.applied.excludedCollaborations?.length ? '・兼任を一部除外' : ''}{tableState.applied.excludedMembers?.length ? '・メンバー ' + tableState.applied.excludedMembers.length + '名を除外' : ''}</span>{/if}
					{#if tableState.year}<span> {tableState.year}年</span>{/if}{#if tableState.type}<span> {tableState.type}</span>{/if}
					{#if fundingFiltered}<span> {money(tableState.applied.minFund * 1000)}〜{money(tableState.applied.maxFund * 1000)}</span>{/if}
					<button onclick={() => { resetFilters(tableState, filterView); mobileDraft = null; tableState.mobileFilterDraft = null; }}>条件をリセット</button>
				</small>
			{/if}
		</div>
	{/if}
	{#if mobileLayout === 'ranking'}
		<div class="phone-ranking">
			{#each pageRows as row, i (keyFor(row))}
				<article class:stripe={tableState.stripe && ((page - 1) * pageSize + i + 1) % 2 === 0}>
					<div class="phone-row">
						<button class="phone-rank" aria-expanded={tableState.open.includes(projectId(row))} aria-controls={'mobile-detail-' + agencyId + '-' + projectId(row)} aria-label={member(row) + 'の内訳を' + (tableState.open.includes(projectId(row)) ? '閉じる' : '開く')} onclick={() => toggleDetail(row)}>
							<span>{(page - 1) * pageSize + i + 1}</span>
							<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2.5 8 6 4 9.5"/></svg>
						</button>
						<div class="phone-identity">
							{#if tableState.showLogo && logos[primaryGroup(row)]}<img src={logos[primaryGroup(row)]} alt="" loading="lazy" />{/if}
							<div><strong>{member(row)}</strong><small><a class="phone-project-link" href={row.url} target="_blank" rel="noopener noreferrer" aria-label={member(row) + 'のCAMPFIREページを開く'}><svg class="external" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 19H6c-.55 0-1-.45-1-1V6c0-.55.45-1 1-1h5c.55 0 1-.45 1-1s-.45-1-1-1H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-6c0-.55-.45-1-1-1s-1 .45-1 1v5c0 .55-.45 1-1 1M14 4c0 .55.45 1 1 1h2.59l-9.13 9.13a.996.996 0 1 0 1.41 1.41L19 6.41V9c0 .55.45 1 1 1s1-.45 1-1V4c0-.55-.45-1-1-1h-5c-.55 0-1 .45-1 1"/></svg></a><span title={groups(row).map((group) => groupName(group)).join(' / ')}>{groups(row).map((group) => groupName(group, true)).join(' / ')}</span></small></div>
						</div>
						<div class="phone-figures">
							<b class="phone-total" style:color={fundingColor(colorScheme, row.total).text} style:background={fundingColor(colorScheme, row.total).background}>{money(row.total)}</b>
							<div class="phone-average"><span>平均 {count(row) ? money(row.total / count(row)) : '—'}</span><span>/</span><span>{fmt(count(row))}人</span><span class="phone-days">{row.period != null ? row.period + '日間' : '—'}</span></div>
							<div class="phone-goal"><span>目標 {money(row.finalGoalYen ?? null)}</span><span class="phone-goal-difference"><span>差</span><span class={differenceTone(goalDifference(row))} class:long-difference={Math.abs(goalDifference(row) ?? 0) >= 10_000_000}>{signedMoney(goalDifference(row))}</span></span></div>
							{#if tableState.sort?.key.startsWith('price:')}{@const p = Number(tableState.sort.key.slice(6))}{@const v = rewardValue(row,p,sortMetric)}<div class="phone-selected">{label(tableState.sort.key)} {v == null ? (rewardValue(row,p,valueMetric) == null ? '設定なし' : '算出不可') : sortMetric.endsWith('比') ? percent(v) : sortMetric === '金額' ? money(v) : fmt(v) + '件'}</div>{/if}
						</div>
					</div>
					{#if tableState.open.includes(projectId(row))}{@render mobileDetails(row)}{/if}
				</article>
			{/each}
			{#if !sorted.length}<p class="empty">条件に一致するプロジェクトがありません。{#if filterView}<button onclick={() => { resetFilters(tableState, filterView); mobileDraft = null; tableState.mobileFilterDraft = null; }}>条件をリセット</button>{/if}</p>{/if}
		</div>
	{/if}
	<div class="mobile-reward-controls">{@render rewardControls()}</div>
	<div class="mobile-controls">
		<label
			>並び順 <select
				value={tableState.sort ? tableState.sort.key + ':' + tableState.sort.direction : ''}
				onchange={(e) => {
					const selection = e.currentTarget.value;
					const separator = selection.lastIndexOf(':');
					const key = separator < 0 ? '' : selection.slice(0, separator);
					const direction = selection.slice(separator + 1);
					tableState.sort = key ? { key, direction: Number(direction) } : null;
					tableState.listingOrder = !key;
					tableState.page = 1;
				}}
				><option value="">掲載順</option>{#each sortChoices as key}<option value={key + ':-1'}
						>{label(key)} ↓</option
					><option value={key + ':1'}>{label(key)} ↑</option>{/each}</select
			></label
		>{#if filterView}<button
				aria-label="メンバーの絞り込みと並べ替え"
				aria-expanded={filterPanel === 'member'}
				onclick={(e) => openFilter('member', e)}>メンバー <svg class="member-filter-icon" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 5h11M2 9h11M2 13h11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="var(--head)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>{memberFiltered ? ' •' : ''}</button
			><button aria-expanded={filterPanel === 'fund'} onclick={(e) => openFilter('fund', e)}
				>総支援額 ☰{fundingFiltered ? ' •' : ''}</button
			>{/if}<button aria-label="イベントの絞り込みと並べ替え" aria-expanded={eventOpen} onclick={openEvent}>イベント <svg class="member-filter-icon" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 5h11M2 9h11M2 13h11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="var(--head)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
	</div>
	<div id="project-table-scroll" class="table-wrap" bind:this={tableWrap} onscroll={() => {
		horizontalPosition = tableWrap.scrollLeft;
		positionFilter();
		requestAnimationFrame(updateScrollPosition);
	}}>
		<table class="main" bind:this={tableElement}>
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
								aria-label="メンバーの絞り込みと並べ替え"
				aria-expanded={filterPanel === 'member'}
								onclick={(e) => openFilter('member', e)}>メンバー <svg class="member-filter-icon" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 5h11M2 9h11M2 13h11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="var(--head)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></button
							>{:else}メンバー{/if}
						{#if current('group')}<small class="member-sort-status"
								>グループ{current('group') === 1 ? '↑' : '↓'}</small
							>{/if}</th
					><th rowspan="2" class="fundhead two-line-head"
						><div class="heading-primary">
							{#if filterView}<button
									class:filter-active={fundingFiltered}
									class="column-filter"
									aria-expanded={filterPanel === 'fund'}
									onclick={(e) => openFilter('fund', e)}>総支援額 ☰</button
								>{:else}総支援額{/if}
							{@render sortArrow('total')}
						</div>
						<div class="heading-secondary">
							<span>平均 {@render sortArrow('average')}</span><span class="fund-heading-slash">/</span><span>人数 {@render sortArrow('count')}</span>
						</div></th
					><th rowspan="2" class="periodhead">クラファ期間 {@render sortArrow('period')}</th><th
						colspan={Math.max(1, visible.length)}
						class="rewardhead">{@render rewardControls()}</th
					><th rowspan="2" class="amounthead two-line-head"
						><div class="heading-primary">リターン合計 {@render sortArrow('subtotal')}</div>
						<div class="heading-secondary"><span>差額 {@render sortArrow('difference')}</span></div></th
					><th rowspan="2" class="eventhead"
						><button aria-label="イベントの絞り込みと並べ替え" aria-expanded={eventOpen} onclick={openEvent}>イベント <svg class="member-filter-icon" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 5h11M2 9h11M2 13h11" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="var(--head)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 2v14m-2-12 2-2 2 2m-4 10 2 2 2-2" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg></button
						>{#if tableState.year || tableState.type || current('year')}<small
								>{tableState.year}{tableState.year ? '年 ' : ''}{tableState.type}
								{current('year') === 1 ? '↑' : current('year') === -1 ? '↓' : ''}</small
							>{/if}</th
					><th
						rowspan="2"
						class="goalhead two-line-head"
						title={goalColorDescription(colorScheme)}
						><div class="heading-primary">最終目標額 {@render sortArrow('goal')}</div><div class="heading-secondary"><span>差額 {@render sortArrow('goalDifference')}</span><span>達成率 {@render sortArrow('goalRate')}</span></div></th
					><th rowspan="2" class="disclosehead">内訳</th></tr
				>
				<tr
					>{#if visible.length}{#each visible as p, priceIndex}<th
								class="pricehead"
								class:reward-first={priceIndex === 0}
								class:reward-last={priceIndex === visible.length - 1}
								><span>{priceLabel(p)}</span><span class="price-sort-slot">{@render sortArrow('price:' + p, tableState.priceSortBasis !== 'order')}</span></th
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
							><b style:color={fundingColor(colorScheme, row.total).text} style:background={fundingColor(colorScheme, row.total).background}>{money(row.total)}</b><small class="fund-average"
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
							<div class="card-reward-grid">
								{#each visible as p}{@const parts = rewards(row)}{@const index = parts.findIndex(([price]) => price === p)}{@const v = rewardValue(row,p,ratioMetric)}
									<div class="card-reward" style:color={index < 0 ? undefined : rewardColor(index,parts.length,p)}><span>{priceLabel(p)}</span><b>{valueText(row,p)}</b><small>{v == null ? (index < 0 ? '／' : '算出不可') : percent(v)}</small></div>
								{/each}
							</div>
							<div
								class="reward-values"
								style:grid-template-columns={'repeat(' +
									Math.max(1, visible.length) +
									', minmax(0, 1fr))'}
							>
								{#each visible as p}{@const parts = rewards(row)}{@const index = parts.findIndex(([price]) => price === p)}{@const color = index < 0 ? undefined : rewardColor(index, parts.length, p)}<div class="reward"><span class="sr-only">{priceLabel(p)}円 </span><span class="mobile-price" aria-hidden="true">{priceLabel(p)}</span><span style:color={rewardValue(row, p, valueMetric) == null ? undefined : color} aria-label={rewardValue(row, p, valueMetric) == null ? '設定なし' : undefined}>{valueText(row, p)}</span></div>{/each}
							</div>
							<div class="reward-values reward-percentages" style:grid-template-columns={'repeat(' + Math.max(1, visible.length) + ', minmax(0, 1fr))'}>{#each visible as p}{@const parts = rewards(row)}{@const v = rewardValue(row, p, ratioMetric)}<div class="reward" style:color={v == null ? undefined : rewardColor(parts.findIndex(([price]) => price === p), parts.length, p)}>{v == null ? (rewardValue(row, p, valueMetric) == null ? '／' : '算出不可') : percent(v)}</div>{/each}</div>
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
							>{money(row.finalGoalYen ?? null)}<small class="amount-difference" aria-label={'総支援額と目標額の差 ' + signedMoney(goalDifference(row))}><span>差</span><span class={differenceTone(goalDifference(row))}>{signedMoney(goalDifference(row))}</span></small><div class="goal-achievement"><span>達成率</span>{#if goalPercentage(row) != null}{@const percentage =
									goalPercentage(row)}{@const color = goalColor(percentage)}<small
									class="goal-rate"
									style:background={color}
									style:color={goalTextColor(percentage)}
									title="総支援額 ÷ 最終目標額"
									aria-label={'目標達成率 ' + percentage.toFixed(1) + '%'}
									>{percentage.toFixed(1)}%</small
								>{:else}<span>—</span>{/if}</div></td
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
	{#if hasHorizontalOverflow && scrollbarBounds.visible && scrollbarBounds.width > 0}
		<HorizontalScrollbar left={scrollbarBounds.left} width={scrollbarBounds.width} mobile={mobileLayout === 'pc'}
			max={Math.max(0, scrollWidth - scrollViewportWidth)} value={horizontalPosition}
			onscroll={(position) => { if (tableWrap) tableWrap.scrollLeft = position; }} />
	{/if}
	{#if filterPanel && filterView}
		<div
			class="popover column-popover"
			class:member-popover={filterPanel === 'member'}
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
				<hr class="column-section-divider" />
				<GroupFilter
					gps={groupsAvailable}
					gpMap={filterView.gpMap}
					rows={filterView.processedData}
					bind:selected={tableState.draft.groups}
					bind:excluded={tableState.draft.excludedCollaborations}
				/>
				<MemberFilter groups={filterMemberGroups} bind:member={tableState.draft.member} bind:excluded={tableState.draft.excludedMembers} />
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
	{#if mobilePanel}
		<div class="phone-overlay" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) closeMobilePanel(); }}>
			<div class="phone-sheet" role="dialog" aria-modal="true" aria-label={mobilePanel === 'sort' ? '並べ替え' : mobilePanel === 'filter' ? '絞り込み' : '詳細設定'}>
				<header><strong>{mobilePanel === 'sort' ? '並べ替え' : mobilePanel === 'filter' ? '絞り込み' : '詳細設定'}</strong><button aria-label="閉じる" onclick={closeMobilePanel}>×</button></header>
				<div class="phone-sheet-content">
					{#if mobilePanel === 'sort'}
						<label>項目<select bind:value={mobileSortKey}><option value="">掲載順</option>{#each sortChoices.filter((key) => !key.startsWith('price:')) as key}<option value={key}>{label(key)}</option>{/each}<option value="price">リターン単価別</option></select></label>
						{#if mobileSortKey === 'price'}<label>単価<select bind:value={mobilePrice}>{#each available as p}<option value={String(p)}>{money(p)}</option>{/each}</select></label>
						<label>指標<select bind:value={mobileMetric}><option value="支援数">支援数</option><option value="金額">支援金額</option><option value="支援数比">支援数比</option><option value="金額比">金額比</option></select></label>{/if}
						{#if mobileSortKey}<label>方向<select bind:value={mobileSortDirection}><option value="-1">降順 ▼</option><option value="1">昇順 ▲</option></select></label>{/if}
					{:else if mobilePanel === 'filter' && mobileDraft}
						<div class="phone-filter-pair">
							<label>開催年<select bind:value={mobileDraft.year}><option value="">すべて</option>{#each years as year}<option value={String(year)}>{year}年</option>{/each}</select></label>
							<label>イベント<select bind:value={mobileDraft.type}><option value="">すべて</option>{#each types as type}<option value={type}>{type}</option>{/each}</select></label>
						</div>
						<hr class="phone-filter-divider" />
						<details><summary>グループ ({mobileDraft.groups.length} / {groupsAvailable.length}){mobileDraft.excludedCollaborations?.length ? '・兼任を一部除外' : ''}</summary><GroupFilter gps={groupsAvailable} gpMap={filterView.gpMap} rows={filterView.processedData} bind:selected={mobileDraft.groups} bind:excluded={mobileDraft.excludedCollaborations} showLabel={false} /></details>
						<MemberFilter part="only" groups={mobileMemberGroups} bind:member={mobileDraft.member} bind:excluded={mobileDraft.excludedMembers} />
						<hr class="phone-filter-divider" />
						<MemberFilter part="exclude" groups={mobileMemberGroups} bind:member={mobileDraft.member} bind:excluded={mobileDraft.excludedMembers} />
						<hr class="phone-filter-divider" />
						<label>支援額 下限（円）<input type="number" step="1000" min={fundBounds.minFund * 1000} max={fundBounds.maxFund * 1000} value={mobileDraft.minFund * 1000} oninput={(e) => mobileDraft.minFund = e.currentTarget.value === '' ? NaN : Number(e.currentTarget.value) / 1000} /></label>
						<input class="phone-fund-slider" type="range" aria-label="支援額 下限" min={fundBounds.minFund} max={fundBounds.maxFund} step="1" value={Number.isFinite(mobileDraft.minFund) ? mobileDraft.minFund : fundBounds.minFund} oninput={(e) => mobileDraft.minFund = Number(e.currentTarget.value)} />
						<div class="phone-fund-bounds"><span>{money(fundBounds.minFund * 1000)}</span><span>{money(fundBounds.maxFund * 1000)}</span></div>
						<label>支援額 上限（円）<input type="number" step="1000" min={fundBounds.minFund * 1000} max={fundBounds.maxFund * 1000} value={mobileDraft.maxFund * 1000} oninput={(e) => mobileDraft.maxFund = e.currentTarget.value === '' ? NaN : Number(e.currentTarget.value) / 1000} /></label>
						<input class="phone-fund-slider" type="range" aria-label="支援額 上限" min={fundBounds.minFund} max={fundBounds.maxFund} step="1" value={Number.isFinite(mobileDraft.maxFund) ? mobileDraft.maxFund : fundBounds.maxFund} oninput={(e) => mobileDraft.maxFund = Number(e.currentTarget.value)} />
						<div class="phone-fund-bounds"><span>{money(fundBounds.minFund * 1000)}</span><span>{money(fundBounds.maxFund * 1000)}</span></div>
						{#if mobileError}<p role="alert">{mobileError}</p>{/if}
					{:else}
						<fieldset class="phone-layout"><legend>表示形式</legend>
							<div class="phone-layout-toggle">
								<label><input type="radio" bind:group={layoutDraft} value="ranking" onchange={() => logoDraft = tableState.showLogo} /><span>スマホ用一覧 <i class="layout-example list-example" aria-hidden="true"><i></i><i></i><i></i></i></span></label>
								<label><input type="radio" bind:group={layoutDraft} value="pc" onchange={() => logoDraft = mobilePcLogo} /><span>PC用テーブル <i class="layout-example table-example" aria-hidden="true"><i></i><i></i><i></i></i></span></label>
							</div>
							<small>PC用テーブルは全列を横にスクロールして表示します。</small>
						</fieldset>
						{#if layoutDraft === 'pc'}<p class="phone-warning">PC表示では横スクロールが必要です。画面の幅によっては、表示が崩れたり、一部の操作がしづらくなったりします。</p>{/if}
						<label class="phone-check"><input type="checkbox" bind:checked={logoDraft} /> グループロゴ {@render logoPreview(logoDraft)}</label>
						<label class="phone-check"><input type="checkbox" bind:checked={stripeDraft} /> 交互の背景色 {@render stripePreview(stripeDraft)}</label>
						<label class="phone-check"><input type="checkbox" bind:checked={differenceColorsDraft} /> 差額の赤と緑を入れ替える {@render differencePreview(differenceColorsDraft)}</label>
						<strong>優先順 <small>同じ値のプロジェクトを並べる順番</small></strong>
						{@render priorityPreview()}
						{#each secondaryDraft as item, i}<div>{label(item.key)} <button onclick={() => setSecondary(i,{direction:-item.direction})}>{item.direction === -1 ? '降順' : '昇順'}</button><button aria-label="優先順を上へ" onclick={() => moveSecondary(i,-1)}>↑</button><button aria-label="優先順を下へ" onclick={() => moveSecondary(i,1)}>↓</button><button aria-label="削除" onclick={() => secondaryDraft = secondaryDraft.filter((_,n) => n !== i)}>×</button></div>{/each}
						<label>追加<select onchange={(e) => { if (e.currentTarget.value) addSecondary(e.currentTarget.value); e.currentTarget.value = ''; }}><option value="">選択</option>{#each sortChoices as key}<option value={key}>{label(key)}</option>{/each}</select></label>
					{/if}
				</div>
				<footer>
					{#if mobilePanel === 'filter'}<button onclick={() => { resetFilters(tableState,filterView); mobileDraft = null; tableState.mobileFilterDraft = null; closeMobilePanel(); }}>条件をリセット</button>{/if}
					<button class="phone-apply" onclick={() => mobilePanel === 'sort' ? applyMobileSort() : mobilePanel === 'filter' ? applyMobileFilter() : applyMobileSettings()}>{mobilePanel === 'settings' && layoutDraft === 'pc' && mobileLayout !== 'pc' ? 'PC表示に切り替える' : '適用'}</button>
				</footer>
			</div>
		</div>
	{/if}
	<div class="footer">
		<label
			>表示件数 <select bind:value={tableState.pageSize} onchange={() => (tableState.page = 1)}
				>{#each [5, 10, 20, 50, 100, 200, 300] as n}<option value={n}>{n}</option>{/each}<option
					value="all">全件</option
				></select
			></label
		><span
			>{sorted.length ? (page - 1) * pageSize + 1 : 0}–{Math.min(page * pageSize, sorted.length)} / {sorted.length}</span
		><button disabled={page <= 1} onclick={() => (tableState.page = page - 1)}>‹ 前</button><span
			>{page} / {pageCount}</span
		><button disabled={page >= pageCount} onclick={() => (tableState.page = page + 1)}>次 ›</button>
	</div>
	{#if showBackToTable}<button
			class="back-to-table"
			onclick={backToTable}
			aria-label="表の先頭へ戻る">↑ 表の先頭</button
		>{/if}
</section>

<style>
	.phone-top, .phone-toolbar, .phone-ranking, .phone-overlay, .card-reward-grid { display: none; }
	@media (max-width: 959px) {
		.project-table { width: 100%; }
		.project-table.forced-pc .col-position { width:26px; }
		.project-table.forced-pc .main th.position,
		.project-table.forced-pc .main td.position { width:26px; padding:0; }
		.project-table.forced-pc .main th.namehead,
		.project-table.forced-pc .main th.namecell { left:26px; clip-path:inset(0 var(--phone-member-clip) 0 0); }
		.project-table.forced-pc.pc-scrolled .main th.namehead::after,
		.project-table.forced-pc.pc-scrolled .main th.namecell::after { content:''; position:absolute; top:0; bottom:0; right:var(--phone-member-clip); width:1px; background:var(--line); pointer-events:none; }
		.project-table.forced-pc:not(.phone-pc-logo) .member-wrap img { display:none; }
		.project-table.forced-pc.pc-scrolled .member-wrap img,
		.project-table.forced-pc.pc-scrolled .member-wrap small { display:none; }
		.project-table.forced-pc.pc-scrolled .member-wrap { box-sizing:border-box; width:calc(100% - var(--phone-member-clip)); padding:4px; overflow:hidden; }
		.project-table.forced-pc.pc-vertical .member-wrap { justify-content:center; }
		.project-table.forced-pc.pc-vertical .member-wrap b { writing-mode:vertical-rl; text-orientation:upright; line-height:1.2; }
		.project-table .toolbar, .project-table .mobile-controls { display: none; }
		.project-table .phone-top { display:flex; justify-content:flex-end; align-items:center; gap:8px; padding:4px 10px; }
		.phone-top-actions { display:flex; gap:6px; }
		.phone-top button, .phone-toolbar button, .phone-sheet button { min-height:44px; }
		.project-table .phone-toolbar { display:flex; position:sticky; top:0; z-index:5; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0 4px; padding:0 8px; background:var(--head); border-block:1px solid var(--line); font-size:12px; }
		.phone-toolbar button { padding:0 3px; }
		.phone-toolbar small { flex-basis:100%; color:var(--muted); }
		.project-table.ranking-mode .phone-ranking { display:block; }
		.project-table.ranking-mode .table-wrap, .project-table.ranking-mode .mobile-reward-controls { display:none; }
		.project-table.forced-pc .mobile-reward-controls { display:none; }
		.phone-ranking article { border-bottom:1px solid var(--line); padding:8px 4px; }
		.phone-ranking article.stripe { background:var(--stripe); }
		.phone-row { display:grid; grid-template-columns:28px minmax(0,1fr) minmax(176px, 49%); align-items:center; column-gap:4px; }
		.phone-rank { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; width:28px; height:44px; padding:0; color:var(--ink); font-size:12px; }
		.phone-rank svg { width:11px; height:11px; fill:none; stroke:var(--muted); stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; transition:transform 220ms ease; }
		.phone-rank[aria-expanded='true'] svg { transform:rotate(90deg); }
		.phone-rank span { font-weight:700; line-height:1; letter-spacing:-.3px; }
		.phone-identity { display:flex; align-items:center; gap:5px; min-width:0; overflow-wrap:anywhere; }
		.phone-identity img { width:30px; height:30px; border-radius:5px; object-fit:cover; }
		.phone-identity small { display:flex; align-items:center; gap:5px; font-size:11px; color:var(--muted); }
		.phone-project-link { display:inline-flex; flex:none; align-items:center; justify-content:center; padding:4px 2px; }
		.phone-identity strong { font-size:14px; }
		.phone-figures { min-width:0; text-align:right; }
		.phone-total { display:block; font-size:16px; padding:2px 4px; border-radius:3px; white-space:nowrap; }
		.phone-average, .phone-goal { display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:2px; margin-top:3px; font-size:11px; color:var(--muted); }
		.phone-average span, .phone-goal span { white-space:nowrap; }
		.phone-goal { display:grid; grid-template-columns:minmax(0,1fr) 82px; gap:2px; }
		.phone-goal > span:first-child { text-align:left; }
		.phone-goal-difference { display:grid; grid-template-columns:14px minmax(0,1fr); gap:2px; text-align:left; }
		.phone-goal-difference > span:last-child { text-align:right; }
		.phone-goal-difference .long-difference { letter-spacing:-.55px; }
		.phone-days { border-left:1px solid var(--line); padding-left:4px; color:var(--ink); }
		.phone-selected { font-size:11px; color:var(--accent); }
		.mobile-detail { margin:8px 5px 2px 24px; padding:2px 6px 8px; border:1px solid var(--line); border-radius:6px; background:var(--surface); overflow-wrap:anywhere; }
		.mobile-detail-header { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:2px; font-size:11px; }
		.mobile-mix { display:flex; align-items:center; gap:7px; font-size:11px; color:var(--muted); margin-bottom:8px; }
		.mobile-mix > span { white-space:nowrap; }
		.mobile-bar { display:flex; width:100%; height:21px; overflow:hidden; border-radius:3px; }
		.mobile-bar .segment { min-width:0; }
		.mobile-detail table { width:100%; border-collapse:collapse; font-size:11px; font-variant-numeric:tabular-nums; }
		.mobile-detail th, .mobile-detail td { padding:4px 2px; border-bottom:1px solid var(--line); text-align:right; white-space:nowrap; }
		.mobile-detail th:first-child, .mobile-detail td:first-child { text-align:left; }
		.mobile-detail th { background:var(--head); font-weight:500; }
		.mobile-detail tr.chosen { background:var(--highlight); font-weight:700; }
		.mobile-totals { display:grid; grid-template-columns:max-content minmax(0,1fr) minmax(0,1fr); align-items:baseline; gap:6px 8px; padding:8px 0; margin-bottom:8px; border-bottom:1px solid var(--line); font-size:11px; font-variant-numeric:tabular-nums; }
		.mobile-totals > b, .mobile-total-difference { text-align:right; }
		.mobile-total-difference { display:grid; grid-template-columns:14px 68px; justify-content:end; align-items:baseline; gap:2px; white-space:nowrap; text-align:left; }
		.mobile-total-difference > span:nth-child(2) { text-align:right; }
		.mobile-total-difference .long-difference { letter-spacing:-.4px; }
		.mobile-total-rate { grid-column:1/-1; display:block; margin-top:3px; color:var(--muted); text-align:right; }
		.mobile-goal-rate { padding:1px 3px; border-radius:3px; }
		.mobile-duration-dates { display:flex; flex-direction:column; text-align:right; color:var(--muted); white-space:nowrap; }
		.mobile-duration-days { align-self:center; text-align:right; white-space:nowrap; }
		.project-table .phone-overlay { display:flex; position:fixed; inset:0; z-index:50; align-items:end; background:#1119; }
		.phone-sheet { display:flex; flex-direction:column; width:100%; max-height:90dvh; background:var(--surface); color:var(--ink); border-radius:14px 14px 0 0; padding:8px 16px max(10px,env(safe-area-inset-bottom)); }
		.phone-sheet header, .phone-sheet footer { display:flex; align-items:center; justify-content:space-between; gap:8px; }
		.phone-sheet-content { overflow:auto; overscroll-behavior:contain; }
		.phone-sheet-content > label { display:flex; align-items:center; justify-content:space-between; min-height:48px; gap:8px; }
		.phone-sheet select, .phone-sheet input[type=number] { width:62%; min-width:0; min-height:44px; font-size:16px; }
		.phone-filter-pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; padding:6px 0; }
		.phone-filter-pair label { display:grid; gap:4px; min-width:0; }
		.phone-sheet .phone-filter-pair select { width:100%; }
		.phone-filter-divider { width:100%; border:0; border-top:1px solid var(--line); margin:8px 0; }
		.phone-sheet fieldset { display:grid; gap:4px; border:0; padding:4px 0; }
		.phone-sheet fieldset label { min-height:44px; display:flex; align-items:center; gap:8px; }
		.phone-sheet-content > label.phone-check { justify-content:flex-start; flex-wrap:wrap; gap:4px 8px; }
		.phone-check input { margin:0; }
		.phone-fund-slider { display:block; width:100%; min-height:32px; margin:0; accent-color:var(--accent); }
		.phone-fund-bounds { display:flex; justify-content:space-between; gap:8px; color:var(--muted); font-size:12px; }
		.phone-sheet .phone-layout { display:block; margin:0 0 8px; }
		.phone-layout-toggle { display:flex; gap:2px; padding:2px; border:1px solid var(--line); border-radius:6px; background:var(--head); }
		.phone-sheet .phone-layout-toggle label { position:relative; display:flex; flex:1; min-width:0; min-height:44px; justify-content:center; }
		.phone-layout-toggle input { position:absolute; opacity:0; width:100%; height:100%; margin:0; cursor:pointer; }
		.phone-layout-toggle span { display:flex; width:100%; min-height:40px; align-items:center; justify-content:center; border-radius:4px; padding:3px; color:var(--muted); }
		.phone-layout-toggle input:checked + span { background:var(--surface); color:var(--accent); font-weight:700; box-shadow:0 1px 2px #0002; }
		.phone-layout-toggle input:focus-visible + span { outline:2px solid var(--accent); outline-offset:1px; }
		.phone-layout > small { display:block; color:var(--muted); margin-top:5px; }
		.phone-sheet footer { border-top:1px solid var(--line); padding-top:8px; justify-content:flex-end; }
		.phone-sheet .phone-apply { background:var(--accent); color:var(--surface); padding:0 16px; border-radius:5px; }
		.phone-warning { background:var(--highlight); padding:10px; }
	}
	@media (min-width: 960px) {
		.project-table.desktop-logo-hidden .member-wrap img { display:none; }
	}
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
	.toolbar-summary { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
	.reset-order { border: 1px solid var(--line); border-radius: 5px; padding: 3px 8px; }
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
		flex-direction: column;
		align-items: flex-start;
	}
	.options label {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 5px;
	}
	.setting-example { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 400; }
	.stripe-example { flex-direction: column; align-items: stretch; gap: 0; width: 30px; line-height: 11px; text-align: center; border: 1px solid var(--line); }
	.stripe-example span { background: var(--surface); color: var(--muted); }
	.stripe-example-enabled span:nth-child(2) { background: var(--stripe); }
	.logo-example { padding: 2px 4px; border: 1px solid var(--line); background: var(--surface); color: var(--muted); }
	.logo-example img { width: 17px; height: 17px; object-fit: cover; border-radius: 2px; }
	.difference-example { gap: 8px; font-variant-numeric: tabular-nums; }
	.priority-example { color: var(--muted); font-size: 11px; }
	.layout-example { display: inline-flex; width: 28px; height: 21px; padding: 2px; border: 1px solid var(--line); background: var(--surface); gap: 2px; }
	.layout-example i { display: block; flex: 1; background: var(--muted); opacity: .55; }
	.list-example { flex-direction: column; }
	.priority {
		display: grid;
		gap: 5px;
	}
	.priority small {
		color: var(--muted);
	}
	.priority-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
	.settings-apply { border: 1px solid var(--line); border-radius: 5px; padding: 4px 12px; }
	.metric-toggle { display: inline-flex; padding: 2px; gap: 2px; border: 1px solid var(--line); border-radius: 6px; background: var(--line); }
	.metric-toggle button { padding: 3px 7px; border-radius: 4px; background: transparent; color: var(--muted); }
	.metric-toggle button[aria-pressed='true'] { background: var(--surface); color: var(--accent); font-weight: 700; box-shadow: 0 1px 2px #0002; }
	.main th.two-line-head { text-align: right; }
	.two-line-head .heading-primary,
	.two-line-head .heading-secondary { display: flex; align-items: center; justify-content: flex-end; min-height: 26px; white-space: nowrap; }
	.two-line-head .heading-primary { gap: 2px; font-size: 13px; font-weight: 600; }
	.two-line-head .heading-primary .column-filter { color: inherit; }
	.two-line-head .heading-primary .column-filter:hover,
	.two-line-head .heading-primary .column-filter.filter-active { color: var(--accent); }
	.two-line-head .heading-secondary { gap: 2px; color: var(--muted); font-size: 12px; font-weight: 400; }
	.two-line-head .heading-secondary > span { display: inline-flex; align-items: center; gap: 1px; }
	.reward-percentages { font-size: 10px; }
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
	.member-filter-icon {
		width: 18px;
		height: 18px;
		vertical-align: middle;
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
	.column-popover.member-popover {
		width: min(370px, calc(100vw - 16px));
	}
	.column-section-divider {
		width: 100%;
		margin: 4px 0;
		border: 0;
		border-top: 1px solid var(--line);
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
		border-bottom: 1px solid var(--line);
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
	.goal .goal-rate {
		display: inline-block;
		width: max-content;
		margin: 0;
		padding: 0 5px;
		border-radius: 3px;
		font-size: 12px;
		line-height: 1.4;
	}
	.goal .amount-difference {
		color: var(--muted);
		font-size: 13px;
		font-weight: 400;
		margin-top: 3px;
	}
	.goal-achievement {
		display: grid;
		grid-template-columns: 1fr max-content;
		align-items: baseline;
		gap: 8px;
		width: 125px;
		max-width: 100%;
		margin: 3px 0 0 auto;
		color: var(--muted);
		font-size: 13px;
		text-align: left;
	}
	.goal-achievement > span:first-child {
		text-align: right;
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
		margin-inline: 2px;
	}
	.amount .amount-difference, .goal .amount-difference {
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
		font-size: 13px;
	}
	.period { color: var(--muted); font-size: 12px; }
	.period small { color: var(--ink); }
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
		vertical-align: baseline;
		align-items: baseline;
		justify-content: center;
	}
	.pricehead .price-sort-slot .arrow {
		width: 16px;
		min-width: 16px;
		padding: 0;
	}
	.arrow.sort-hidden { visibility: hidden; }
	.arrow {
		padding: 0 2px;
		min-width: 16px;
		min-height: 26px;
		font-size: 12px;
		color: #75869b;
	}
	.sort-indicator {
		display: inline-block;
		vertical-align: baseline;
		font-size: 15px;
		line-height: 1;
		color: var(--muted);
		opacity: 0.75;
	}
	.arrow.active .sort-indicator { color: var(--accent); font-size: 14px; opacity: 1; }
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
		align-items: center;
		gap: 8px;
		min-height: 68px;
		min-width: 0;
		padding: 8px 0 8px 10px;
		color: var(--ink);
	}
	.project-link { display: inline-flex; flex: none; color: var(--accent); }
	.project-link:hover .external { fill: var(--accent); }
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
	.detail-row > td {
		background: #f0f4f9;
		padding: 15px 18px;
		text-align: left;
	}
	.detail {
		display: grid;
		grid-template-columns: minmax(220px, 300px) minmax(330px, 450px);
		justify-content: end;
		gap: 18px;
		text-align: left;
	}
	.detail.has-milestones {
		grid-template-columns: minmax(200px, 300px) minmax(330px, 450px) minmax(240px, 400px);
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
	.summary .summary-average {
		display: grid;
		grid-template-columns: 1fr max-content 26px max-content;
		gap: 0;
		font-size: 13px;
		font-variant-numeric: tabular-nums;
	}
	.summary-average > span:nth-child(2), .summary-average > span:last-child { text-align: right; }
	.summary-average > span:nth-child(3) { text-align: center; }
	.summary-goal-rate { padding: 0 5px; border-radius: 3px; font-size: 12px; }
	.summary-period { display: flex; flex-direction: column; align-items: flex-end; text-align: right; white-space: nowrap; }
	.summary-period small { color: var(--muted); font-weight: 400; }
	.difference-red, .summary b.difference-red { color: #b42332; }
	.difference-green, .summary b.difference-green { color: #167043; }
	.dark .difference-red, .dark .summary b.difference-red { color: #ff8c97; }
	.dark .difference-green, .dark .summary b.difference-green { color: #78d9a0; }
	.summary .summary-divider {
		border-top: 1px solid var(--line);
		padding-top: 7px;
	}
	.reward-color-key {
		display: inline-block;
		width: 7px;
		height: 7px;
		border-radius: 2px;
		margin-right: 3px;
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
	.detail-table td.detail-price { position: relative; padding-left: 17px !important; text-align: right; white-space: nowrap; }
	.detail-price .reward-color-key { position: absolute; left: 5px; top: 50%; transform: translateY(-50%); margin: 0; }
	.milestones {
		font-size: 13px;
		min-width: 0;
		overflow-wrap: anywhere;
	}
	.milestones-list {
		display: grid;
		grid-template-columns: max-content minmax(0, 1fr);
		gap: 5px 8px;
	}
	.milestones-list > strong { grid-column: 1 / -1; }
	.milestones-list > div { display: contents; }
	.milestones-list > div > b {
		text-align: right;
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}
	.milestones-list > div > span { min-width: 0; white-space: pre-line; }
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
	.footer select {
		width: 5.5em;
		padding: 4px 2px;
	}
	.footer button {
		min-height: 32px;
		border: 1px solid var(--line);
		border-radius: 5px;
		padding: 3px 9px;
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
	@media (max-width: 959px) {
		.project-table:not(.forced-pc) {
			width: 100%;
		}
		.project-table:not(.forced-pc) .mobile-reward-controls {
			display: block;
			padding: 10px 14px;
			border-bottom: 1px solid var(--line);
		}
		.project-table:not(.forced-pc) .mobile-price-sort {
			display: grid;
			gap: 4px;
		}
		.project-table:not(.forced-pc) .main {
			width: 100%;
			min-width: 0;
			display: block;
		}
		.project-table:not(.forced-pc) .main > thead {
			display: none;
		}
		.project-table:not(.forced-pc) .main > tbody {
			display: block;
		}
		.project-table:not(.forced-pc) .main tr:not(.detail-row) {
			display: grid;
			grid-template-columns: repeat(4, minmax(0, 1fr));
			gap: 4px 0;
			padding: 10px 8px;
			border-bottom: 1px solid var(--line);
		}
		.project-table:not(.forced-pc) .main tr:not(.detail-row) > * {
			border: 0;
			position: static;
			width: auto !important;
			min-width: 0;
			background: transparent !important;
			padding: 2px 4px;
		}
		.project-table:not(.forced-pc) .main td.position {
			grid-column: 1;
			grid-row: 1;
			text-align: left;
			align-self: center;
		}
		.project-table:not(.forced-pc) .main th.namecell {
			grid-column: 1/3;
			grid-row: 1;
			padding-left: 24px;
		}
		.project-table:not(.forced-pc) .member-wrap {
			min-height: 48px;
		}
		.project-table:not(.forced-pc) .member-wrap {
			padding: 3px;
		}
		.project-table:not(.forced-pc) .main td.event {
			grid-column: 3;
			grid-row: 1;
			align-self: center;
		}
		.project-table:not(.forced-pc) .main td.detail-toggle {
			grid-column: 4;
			grid-row: 1;
			align-self: center;
			text-align: right;
		}
		.project-table:not(.forced-pc) .main td.fund {
			grid-column: 1/-1;
			grid-row: 2;
			text-align: left;
		}
		.project-table:not(.forced-pc) .fund .fund-average {
			margin-left: 0;
		}
		.project-table:not(.forced-pc) .main td.amount {
			grid-column: 1/-1;
		}
		.project-table:not(.forced-pc) .main td.goal {
			grid-column: 1/-1;
			text-align: left;
		}
		.project-table:not(.forced-pc) .goal .goal-rate {
			display: inline-block;
			margin-left: 8px;
		}
		.project-table:not(.forced-pc) .main td.goal::before {
			content: '最終目標額  ';
			color: var(--muted);
			font-size: 11px;
		}
		.project-table:not(.forced-pc) .main td.period {
			grid-column: 1/-1;
			grid-row: 3;
			text-align: left;
			font-size: 11px;
		}
		.project-table:not(.forced-pc) .main td.period br {
			display: none;
		}
		.project-table:not(.forced-pc) .main td.period .date-separator {
			display: inline;
		}
		.project-table:not(.forced-pc) .main td.period small {
			display: inline;
		}
		.project-table:not(.forced-pc) .main td.reward-stack {
			grid-column: 1/-1;
			padding: 2px 4px;
		}
		.project-table:not(.forced-pc) .reward-values {
			grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
		}
		.project-table:not(.forced-pc) .reward {
			padding: 5px 3px;
		}
		.project-table:not(.forced-pc) .mobile-price {
			display: block;
			color: var(--muted);
			font-size: 11px;
		}
		.project-table:not(.forced-pc) .detail-row,
		.project-table:not(.forced-pc) .detail-row > td {
			display: block;
			width: 100%;
		}
		.project-table:not(.forced-pc) .detail {
			grid-template-columns: 1fr;
		}
		.project-table:not(.forced-pc) .detail-table {
			min-width: 0;
		}
		.project-table:not(.forced-pc) .mobile-controls {
			display: flex;
			flex-wrap: wrap;
			justify-content: space-between;
			align-items: center;
			gap: 10px;
			padding: 8px 14px;
			border-bottom: 1px solid var(--line);
			font-size: 12px;
		}
		.project-table:not(.forced-pc) .event-popover {
			top: 165px;
		}
		.project-table:not(.forced-pc) .footer label {
			margin-left: 0;
		}
	}
	@media (max-width: 450px) {
		.project-table:not(.forced-pc) {
			border-radius: 0;
		}
		.project-table:not(.forced-pc) .reward-control {
			gap: 6px;
		}
		.project-table:not(.forced-pc) .reward-control strong {
			width: 100%;
		}
		.project-table:not(.forced-pc) .detail-row > td {
			padding: 10px 6px;
		}
		.project-table:not(.forced-pc) .detail-table table {
			font-size: 12px;
		}
		.project-table:not(.forced-pc) .detail-table th,
		.project-table:not(.forced-pc) .detail-table td {
			padding: 4px 2px !important;
		}
		.project-table:not(.forced-pc) .footer {
			gap: 5px 8px;
		}
		.project-table:not(.forced-pc) .member-wrap img {
			width: 34px;
			height: 34px;
		}
		.project-table:not(.forced-pc) .member-wrap b {
			font-size: 16px;
		}
		.project-table:not(.forced-pc) .period {
			overflow-wrap: anywhere;
		}
	}
	@media (pointer: coarse) {
		button,
		select {
			min-height: 44px;
		}
		.footer select {
			min-height: 32px;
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
	@media (max-width: 959px) {
		.project-table .mobile-controls { display: none !important; }
		.project-table.ranking-mode .mobile-reward-controls { display: none !important; }
		.project-table:not(.forced-pc) .reward-values { display:none; }
		.project-table:not(.forced-pc) .card-reward-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(48px,1fr)); gap:6px 0; }
		.card-reward { text-align:center; font-size:11px; }
		.card-reward span, .card-reward b, .card-reward small { display:block; }
		.card-reward span { color:var(--muted); }
		.card-reward b { font-size:14px; }
		.project-table:not(.forced-pc) .main td.fund { grid-column:1/3; grid-row:2; }
		.project-table:not(.forced-pc) .main td.goal { grid-column:3/5; grid-row:2; text-align:right; }
	}
	@media (max-width: 360px) {
		.phone-row { grid-template-columns: 28px minmax(0,1fr); }
		.phone-rank { grid-column: 1; grid-row: 1 / 3; }
		.phone-identity { grid-column: 2; grid-row: 1; }
		.phone-figures { grid-column: 2; grid-row: 2; }
	}
	@media (prefers-reduced-motion: reduce) {
		.phone-rank svg { transition:none; }
		.pricehead .arrow {
			animation: none;
		}
	}
</style>
