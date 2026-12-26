// @ts-nocheck
// Parent-owned session state: drafts must never double as applied filters.
export function createAgencyState(view) {
	const amounts = view.processedData.map((row) => row.total);
	const filters = {
		groups: [...view.gpMap.keys()],
		member: '',
		year: '',
		type: '',
		minFund: Math.floor((amounts.length ? Math.min(...amounts) : 0) / 1000),
		maxFund: Math.ceil(Math.max(0, ...amounts) / 1000)
	};
	return {
		draft: structuredClone(filters),
		applied: filters,
		sort: null,
		pageSize: 20,
		page: 1,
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
	};
}
const copyFilters = (filters) => ({ ...filters, groups: [...filters.groups] });
export function applyDraft(state) {
	const { minFund, maxFund } = state.draft;
	if (!Number.isFinite(minFund) || !Number.isFinite(maxFund) || minFund > maxFund)
		throw new Error('支援額の最小値は最大値以下にしてください。');
	state.applied = copyFilters(state.draft);
	state.year = state.applied.year;
	state.type = state.applied.type;
	state.page = 1;
}
export function resetFilters(state, view) {
	const initial = createAgencyState(view);
	state.draft = initial.draft;
	state.applied = initial.applied;
	state.year = '';
	state.type = '';
	state.page = 1;
}
export function applyEventFilters(state, year, type) {
	state.applied = { ...state.applied, year, type };
	state.draft = { ...state.draft, year, type };
	state.year = year;
	state.type = type;
	state.page = 1;
}
export function applyMemberFilters(state) {
	state.applied = { ...state.applied, groups: [...state.draft.groups], member: state.draft.member };
	state.page = 1;
}
export function applyFundingFilters(state, view) {
	const { minFund, maxFund } = state.draft;
	const bounds = createAgencyState(view).draft;
	if (
		!Number.isInteger(minFund) ||
		!Number.isInteger(maxFund) ||
		minFund < bounds.minFund ||
		maxFund > bounds.maxFund ||
		minFund > maxFund
	)
		throw new Error('支援額の範囲を確認してください。最小値は最大値以下にしてください。');
	state.applied = { ...state.applied, minFund, maxFund };
	state.page = 1;
}
export function filterAgencyRows(rows, filters) {
	return rows.filter(
		(row) =>
			row.group.some((group) => filters.groups.includes(group)) &&
			(!filters.member ||
				row.member
					.split(',')
					.map((s) => s.trim())
					.includes(filters.member)) &&
			(filters.year === '' || row.eventYear === Number(filters.year)) &&
			(!filters.type || row.type === filters.type) &&
			row.total >= filters.minFund * 1000 &&
			row.total <= filters.maxFund * 1000
	);
}
