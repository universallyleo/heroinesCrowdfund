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

	const defaults = () => ({
		page: 1,
		pageSize: 20,
		sort: null,
		secondary: [],
		metric: '人数',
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
		loadMilestones = null,
		eventRows = rows,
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
	const names = {
		member: 'メンバー',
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
	const rewardPalette6 = ['#2166ac', '#67a9cf', '#d1e5f0', '#fddbc7', '#ef8a62', '#b2182b'];
	const rewardPalette8 = [
		'#2166ac', '#4393c3', '#92c5de', '#d1e5f0', '#fddbc7', '#f4a582', '#d6604d', '#b2182b'
	];
	function rewardColor(index, count) {
		const palette = count === 6 ? rewardPalette6 : rewardPalette8;
		if (count === palette.length) return palette[index];
		const position = count === 1 ? 0 : (index * (palette.length - 1)) / (count - 1);
		const lower = Math.floor(position), upper = Math.ceil(position), fraction = position - lower;
		const channels = [1, 3, 5].map((offset) => {
			const a = parseInt(palette[lower].slice(offset, offset + 2), 16);
			const b = parseInt(palette[upper].slice(offset, offset + 2), 16);
			return Math.round(a + (b - a) * fraction).toString(16).padStart(2, '0');
		});
		return '#' + channels.join('');
	}
	function rewardTextColor(color) {
		const channels = [1, 3, 5].map((offset) => parseInt(color.slice(offset, offset + 2), 16));
		return channels[0] * 0.299 + channels[1] * 0.587 + channels[2] * 0.114 > 155
			? '#172235' : '#fff';
	}
	const metricLabel = (metric) => metric.replace('人数', '支援数');
	const label = (key) =>
		key.startsWith('price:')
			? priceLabel(Number(key.slice(6))) + '円の' + metricLabel(tableState.metric)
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
	let sorted = $derived(
		sortProjects(filtered, tableState.sort, tableState.secondary, tableState.metric)
	);
	let pageSize = $derived(
		tableState.pageSize === 'all' ? Math.max(1, sorted.length) : tableState.pageSize
	);
	let pageCount = $derived(Math.max(1, Math.ceil(sorted.length / pageSize)));
	let page = $derived(Math.min(Math.max(1, tableState.page), pageCount));
	let pageRows = $derived(sorted.slice((page - 1) * pageSize, page * pageSize));
	let ratio = $derived(tableState.metric.endsWith('比'));
	let maximums = $derived(
		Object.fromEntries(
			visible.map((p) => [
				p,
				Math.max(1, ...filtered.map((r) => rewardValue(r, p, tableState.metric) ?? 0))
			])
		)
	);
	let sortChoices = $derived([
		'member',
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
		const v = rewardValue(row, p, tableState.metric);
		if (v == null) return '／';
		if (ratio) return percent(v);
		return fmt(tableState.metric === '金額' ? v / 1000 : v);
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
		.reduce((sum, [p]) => sum + (rewardValue(row, p, tableState.metric) ?? 0), 0)}
	{#if parts.every(([p]) => rewardValue(row, p, tableState.metric) == null)}
		<span class="muted">算出不可</span>
	{:else}
		<div class="distribution" aria-hidden="true">
			{#each parts.filter(([p]) => !tableState.hidden.includes(p)) as [p] (p)}
				{@const value = rewardValue(row, p, tableState.metric) ?? 0}
				{@const color = rewardColor(parts.findIndex(([price]) => price === p), parts.length)}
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
					style:--segment-color={rewardColor(parts.findIndex(([price]) => price === p), parts.length)}
					>{priceLabel(p)} {percent(rewardValue(row, p, tableState.metric) ?? 0)}</span
				>{/each}{#if hiddenSum}<span class="hidden-label">非表示分 {percent(hiddenSum)}</span>{/if}
		</div>
	{/if}
{/snippet}

{#snippet rewardControls()}
	<div class="controls">
		<div class="reward-control">
			<strong>リターン単価別</strong><label
				><span class="sr-only">表示する指標</span><select bind:value={tableState.metric}
					>{#each metricNames as metric}<option value={metric}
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
		{#if sortOpen}<div class:ratio-sort={ratio} class="popover price-sort">
				<strong>単価を選択</strong>{#each visible as p}<div>
						{priceLabel(p)}
						{@render sortArrow('price:' + p)}
					</div>{/each}
			</div>{/if}
	</div>
{/snippet}

<svelte:window
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			eventOpen = false;
			columnsOpen = false;
			sortOpen = false;
			settingsOpen = false;
			infoOpen = false;
		}
	}}
/>
<section class="project-table" class:dark={darkMode} aria-label="プロジェクト一覧">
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
		><button aria-expanded={eventOpen} onclick={openEvent}>イベント ☰</button>
	</div>
	<div class="table-wrap">
		<table class="main">
			<colgroup>
				<col class="col-position" /><col class="col-name" /><col class="col-fund" /><col
					class="col-period"
				/>
				{#if ratio}<col
						class="col-ratio"
					/>{:else}{#each visible.length ? visible : [0] as p (p)}<col
							class="col-reward"
							style:width={Math.max(53, 400 / Math.max(1, visible.length)) + 'px'}
						/>{/each}{/if}
				<col class="col-amount" /><col class="col-event" /><col class="col-goal" /><col class="col-disclose" />
			</colgroup>
			<thead
				><tr
					><th rowspan="2" class="position">#</th><th rowspan="2" class="namehead"
						>メンバー {@render sortArrow('member')}</th
					><th rowspan="2" class="fundhead"
						><div>総支援額 {@render sortArrow('total')}</div>
						<div>平均 {@render sortArrow('average')} / 人数 {@render sortArrow('count')}</div></th
					><th rowspan="2" class="periodhead">クラファ期間 {@render sortArrow('period')}</th><th
						colspan={ratio ? 1 : Math.max(1, visible.length)}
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
					><th rowspan="2" class="goalhead">最終目標額 {@render sortArrow('goal')}</th
					><th rowspan="2" class="disclosehead">内訳</th></tr
				>
				<tr
					>{#if ratio}<th class="ratiohead">割合（%）</th
						>{:else if visible.length}{#each visible as p}<th class="pricehead"
								><span>{priceLabel(p)}</span>{#if sortOpen}{@render sortArrow(
										'price:' + p
									)}{:else if current('price:' + p)}<span class="active"
										>{current('price:' + p) === -1 ? '▾' : '▴'}</span
									>{/if}</th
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
								><span class="fund-separator">/</span><span>{fmt(count(row))}人</span></small
							></td
						>
						<td class="period"
							>{row.start}<span class="date-separator"> 〜 </span><br />{row.end}<small
								>{row.period != null ? row.period + '日' : ''}</small
							></td
						>
						{#if ratio}<td class="ratio">{@render distribution(row)}</td
							>{:else}{#each visible as p}<td class="reward"
									><span class="mobile-price">{priceLabel(p)}</span><span
										aria-label={rewardValue(row, p, tableState.metric) == null
											? '設定なし'
											: undefined}>{valueText(row, p)}</span
									>{#if tableState.bars && rewardValue(row, p, tableState.metric) != null}<span
											class="track"
											><span
												style:width={(rewardValue(row, p, tableState.metric) / maximums[p]) * 100 +
													'%'}
											></span></span
										>{/if}</td
								>{/each}{/if}
						<td class="amount"
							><b>{money(rewardTotal(row))}</b><small class="amount-difference"
								><span>差額</span><span>{money(row.total - rewardTotal(row))}</span></small
							></td
						><td class="event">{row.eventYear}年<small>{eventTypeOf(row)}</small></td><td
							class="goal">{money(row.finalGoalYen ?? null)}</td
						><td class="detail-toggle"><button
								class="disclose"
								type="button"
								aria-expanded={tableState.open.includes(projectId(row))}
								aria-controls={'detail-' + agencyId + '-' + projectId(row)}
								aria-label={member(row) + 'の内訳を' + (tableState.open.includes(projectId(row)) ? '閉じる' : '開く')}
								onclick={() => toggleDetail(row)}
								><span aria-hidden="true">{tableState.open.includes(projectId(row)) ? '⌃' : '⌄'}</span></button
							></td>
					</tr>
					{#if tableState.open.includes(projectId(row))}<tr class="detail-row"
							><td colspan={ratio ? 9 : visible.length + 8}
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
				? label(tableState.sort.key) + (tableState.sort.direction === -1 ? ' ↓' : ' ↑')
				: '掲載順'}</span
		>
	</div>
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
	.checks {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 7px;
	}
	.price-sort:not(.ratio-sort) {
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
	.col-ratio {
		width: 400px;
	}
	.col-amount {
		width: 140px;
	}
	.col-disclose { width: 55px; }
	.col-goal {
		width: 120px;
	}
	.col-period {
		width: 115px;
	}
	.col-event {
		width: 100px;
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
	}
	.main th.namehead {
		padding: 8px 12px;
	}
	.namehead span {
		float: right;
		font-weight: 400;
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
	.main th.disclosehead, .main td.detail-toggle { text-align: center; }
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
		width: 105px;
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
		grid-template-columns: 29px minmax(75px, max-content) auto 1fr;
		width: 160px;
		max-width: 100%;
		margin-left: auto;
		text-align: left;
		white-space: nowrap;
	}
	.fund-average span:nth-child(2) {
		text-align: right;
	}
	.amount .amount-difference {
		display: grid;
		grid-template-columns: 29px 1fr;
		width: 125px;
		max-width: 100%;
		margin-left: auto;
		text-align: left;
		white-space: nowrap;
	}
	.amount-difference span:last-child {
		text-align: right;
	}
	.fund-separator {
		padding-inline: 4px;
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
	.ratio {
		min-width: 270px;
		text-align: left !important;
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
		font-size: 10px;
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
	@container reward-segment (max-width: 55px) {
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
		.mobile-reward-controls {
			display: block;
			padding: 10px 14px;
			border-bottom: 1px solid var(--line);
		}
		.price-sort:not(.ratio-sort) {
			display: grid;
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
		.main td.detail-toggle { grid-column: 4; grid-row: 1; align-self: center; text-align: right; }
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
		.main td.reward {
			padding: 5px 3px;
		}
		.mobile-price {
			display: block;
			color: var(--muted);
			font-size: 11px;
		}
		.main td.ratio {
			grid-column: 1/-1;
			width: 100%;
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
