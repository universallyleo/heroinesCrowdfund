// @ts-nocheck
// Parent-owned session state: drafts must never double as applied filters.
export function createAgencyState(view) {
	const amounts = view.processedData.map((row) => row.total);
	const filters = {
		groups: [...view.gpMap.keys()],
		excludedCollaborations: [],
		member: '',
		excludedMembers: [],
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
		metric: '支援数',
		priceSortBasis: 'order',
		listingOrder: false,
		hidden: [],
		open: [],
		stripe: true,
		showLogo: true,
		year: '',
		type: ''
	};
}
const copyFilters = (filters) => ({
	...filters,
	groups: [...filters.groups],
	excludedCollaborations: [...(filters.excludedCollaborations ?? [])],
	excludedMembers: [...(filters.excludedMembers ?? [])]
});

// A shared project can be reached through either group. The same key controls it in both rows.
export function collaborationKey(row, member) {
	return JSON.stringify([[...row.group].sort(), member]);
}

export function sharedGroupMembers(rows) {
	const byGroup = new Map();
	for (const row of rows) {
		if (row.group.length < 2) continue;
		for (const group of row.group) {
			if (!byGroup.has(group)) byGroup.set(group, new Map());
			for (const member of row.member.split(',').map((name) => name.trim())) {
				const key = collaborationKey(row, member);
				const entries = byGroup.get(group);
				if (!entries.has(key))
					entries.set(key, {
						key,
						member,
						otherGroups: row.group.filter((name) => name !== group),
						count: 0
					});
				entries.get(key).count++;
			}
		}
	}
	return byGroup;
}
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
	state.applied = {
		...state.applied,
		groups: [...state.draft.groups],
		excludedCollaborations: [...(state.draft.excludedCollaborations ?? [])],
		member: state.draft.member,
		excludedMembers: [...(state.draft.excludedMembers ?? [])]
	};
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
			(row.group.length < 2 ||
				!row.member
					.split(',')
					.some((member) =>
						(filters.excludedCollaborations ?? []).includes(collaborationKey(row, member.trim()))
					)) &&
			(!filters.member ||
				row.member
					.split(',')
					.map((s) => s.trim())
					.includes(filters.member)) &&
			!row.member
				.split(',')
				.map((s) => s.trim())
				.some((member) => (filters.excludedMembers ?? []).includes(member)) &&
			(filters.year === '' || row.eventYear === Number(filters.year)) &&
			(!filters.type || row.type === filters.type) &&
			row.total >= filters.minFund * 1000 &&
			row.total <= filters.maxFund * 1000
	);
}
