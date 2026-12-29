// @ts-nocheck
import { expect, test } from 'bun:test';
import * as state from './agencyState.js';
import * as catalog from './agencyCatalog.js';
import { migrateRewardMetric, rewardValue, sortProjects } from './projectTable.js';

const view = {
	gpMap: new Map([['A', {}]]),
	processedData: [
		{ group: ['A'], member: '甲, 乙', eventYear: 2026, total: 155500 },
		{ group: ['A'], member: '丙', eventYear: 2025, total: 0 }
	]
};
test('reward counts use selections, and saved legacy metric names migrate', () => {
	const row = {
		rest: 194,
		pricePatrons: [
			{ price: 10000, patrons: 136 },
			{ price: 50000, patrons: 65 }
		]
	};
	expect(rewardValue(row, 10000, '支援数')).toBe(136);
	expect(rewardValue(row, 10000, '支援数比')).toBe(136 / 201);
	expect(migrateRewardMetric('人数')).toBe('支援数');
	expect(migrateRewardMetric('人数比')).toBe('支援数比');
});
test('draft edits stay unapplied; reset preserves sort and size and resets page', () => {
	expect(typeof state.createAgencyState).toBe('function');
	const a = state.createAgencyState(view),
		b = state.createAgencyState(view);
	expect(a.draft.minFund).toBe(0);
	expect(a.draft.maxFund).toBe(156);
	a.draft.member = '乙';
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(2);
	state.applyDraft(a);
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(1);
	a.draft.member = '丙';
	expect(a.applied.member).toBe('乙');
	expect(b.applied.member).toBe('');
	a.sort = { field: 'total', direction: 'desc' };
	a.pageSize = 5;
	a.page = 2;
	state.resetFilters(a, view);
	expect(a.page).toBe(1);
	expect(a.pageSize).toBe(5);
	expect(a.sort.direction).toBe('desc');
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(2);
	a.draft.minFund = 999;
	expect(() => state.applyDraft(a)).toThrow();
});
test('column filters apply independently and reject invalid funding ranges', () => {
	const a = state.createAgencyState(view);
	a.draft.member = '乙';
	a.draft.minFund = 100;
	a.page = 3;
	state.applyFundingFilters(a, view);
	expect(a.page).toBe(1);
	expect(a.applied.member).toBe('');
	expect(a.applied.minFund).toBe(100);
	state.applyEventFilters(a, '2026', '');
	state.applyMemberFilters(a);
	expect(a.applied.member).toBe('乙');
	expect(a.applied.minFund).toBe(100);
	expect(a.applied.year).toBe('2026');
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(1);
	a.draft.maxFund = 50;
	expect(() => state.applyFundingFilters(a, view)).toThrow();
	expect(a.applied.maxFund).toBe(156);
});
test('shared project exclusions work across both group paths and leave solo projects visible', () => {
	const rows = [
		{ group: ['iLiFE!'], member: 'あいす', eventYear: 2026, total: 100000 },
		{ group: ['iLiFE!', 'i-COL'], member: 'あいす', eventYear: 2026, total: 200000 },
		{ group: ['i-COL', 'iLiFE!'], member: 'あいす', eventYear: 2025, total: 300000 },
		{ group: ['iLiFE!', 'GILTY×GILTY'], member: '心花りり', eventYear: 2026, total: 400000 }
	];
	const view = {
		processedData: rows,
		gpMap: new Map(['iLiFE!', 'i-COL', 'GILTY×GILTY'].map((g) => [g, {}]))
	};
	const a = state.createAgencyState(view);
	const shared = state.sharedGroupMembers(rows);
	expect(shared.get('iLiFE!').get(state.collaborationKey(rows[1], 'あいす')).count).toBe(2);
	expect(shared.get('i-COL').get(state.collaborationKey(rows[2], 'あいす')).count).toBe(2);
	a.draft.excludedCollaborations = [state.collaborationKey(rows[1], 'あいす')];
	expect(state.filterAgencyRows(rows, a.applied)).toHaveLength(4);
	state.applyMemberFilters(a);
	expect(state.filterAgencyRows(rows, a.applied)).toEqual([rows[0], rows[3]]);
	a.draft.groups = ['i-COL'];
	state.applyMemberFilters(a);
	expect(state.filterAgencyRows(rows, a.applied)).toHaveLength(0);
	state.resetFilters(a, view);
	expect(state.filterAgencyRows(rows, a.applied)).toHaveLength(4);
});
test('excluded members apply after group filtering and can be removed without changing other filters', () => {
	const a = state.createAgencyState(view);
	a.draft.excludedMembers = ['乙'];
	state.applyMemberFilters(a);
	expect(state.filterAgencyRows(view.processedData, a.applied)).toEqual([view.processedData[1]]);
	a.draft.excludedMembers = [];
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(1);
	state.applyMemberFilters(a);
	expect(state.filterAgencyRows(view.processedData, a.applied)).toHaveLength(2);
	a.draft.member = '甲';
	a.draft.excludedMembers = ['丙'];
	state.applyMemberFilters(a);
	expect(state.filterAgencyRows(view.processedData, a.applied)).toEqual([view.processedData[0]]);
	state.resetFilters(a, view);
	expect(a.applied.excludedMembers).toEqual([]);
});
test('group and member sort keys compose using the primary group', () => {
	const rows = [
		{ group: ['B', 'A'], member: 'あ' },
		{ group: ['A'], member: 'え' },
		{ group: ['A'], member: 'あ' }
	];
	const sorted = sortProjects(
		rows,
		{ key: 'group', direction: 1 },
		[{ key: 'member', direction: 1 }],
		'支援数'
	);
	expect(sorted).toEqual([rows[2], rows[1], rows[0]]);
});
test('goal difference sorts the signed amount shown in the final-goal cell', () => {
	const rows = [
		{ total: 900, finalGoalYen: 1000 },
		{ total: 1500, finalGoalYen: 1000 },
		{ total: 1000, finalGoalYen: null },
		{ total: 1200, finalGoalYen: 1000 }
	];
	expect(sortProjects(rows, { key: 'goalDifference', direction: -1 }, [], '支援数')).toEqual([
		rows[1],
		rows[3],
		rows[0],
		rows[2]
	]);
	expect(sortProjects(rows, { key: 'goalDifference', direction: 1 }, [], '支援数')).toEqual([
		rows[0],
		rows[3],
		rows[1],
		rows[2]
	]);
});
test('loader retries failures, caches success, and selection suppresses stale completion', async () => {
	expect(typeof catalog.createAgencyLoader).toBe('function');
	let attempts = 0;
	const loader = catalog.createAgencyLoader({
		a: async () => {
			if (++attempts === 1) throw Error('network');
			return { default: [] };
		}
	});
	await expect(loader('a')).rejects.toThrow('network');
	expect(await loader('a')).toEqual([]);
	await loader('a');
	expect(attempts).toBe(2);
	await expect(loader('unknown')).rejects.toThrow();
	let finish;
	const selected = catalog.createSelectionLoader((id) =>
		id === 'slow' ? new Promise((resolve) => (finish = resolve)) : Promise.resolve(['fast'])
	);
	const seen = [];
	const slow = selected('slow', (result) => seen.push(result));
	await selected('fast', (result) => seen.push(result));
	finish(['slow']);
	await slow;
	expect(seen).toEqual([{ status: 'ready', data: ['fast'] }]);
});

test('invalid catalogue configuration is rejected before rendering a default agency', () => {
	expect(typeof catalog.validateCatalog).toBe('function');
	const registry = {
		schemaVersion: 1,
		defaultAgencyId: 'a',
		agencies: [
			{
				id: 'a',
				label: 'A',
				sources: [{ label: 'A', url: 'https://example.com' }],
				databasePath: 'src/lib/data/agencies/a/projects.json',
				metadataPath: 'src/lib/data/agencies/a/metadata.json'
			}
		]
	};
	const files = { './data/agencies/a/projects.json': async () => ({ default: [] }) };
	const metadata = {
		'./data/agencies/a/metadata.json': { schemaVersion: 1, agencyId: 'a', updatedAt: null }
	};
	expect(catalog.validateCatalog(registry, files, metadata)).toHaveLength(1);
	expect(() =>
		catalog.validateCatalog({ ...registry, defaultAgencyId: 'missing' }, files, metadata)
	).toThrow();
	expect(() =>
		catalog.validateCatalog(
			{ ...registry, agencies: [...registry.agencies, ...registry.agencies] },
			files,
			metadata
		)
	).toThrow();
	expect(() => catalog.validateCatalog(registry, {}, metadata)).toThrow();
});
