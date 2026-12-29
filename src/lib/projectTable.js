// Standalone table calculations. All input rows remain unchanged.
// Reward counts measure selections. Project-level supporters are stored separately in rest.
export const metricNames = ['支援数', '金額', '支援数比', '金額比'];
// Migrate preferences saved before reward selections were distinguished from supporters.
export function migrateRewardMetric(metric) {
	if (metric === '人数') return '支援数';
	if (metric === '人数比') return '支援数比';
	return metric;
}
export const money = (value) =>
	value == null ? '—' : Math.round(value).toLocaleString('ja-JP') + '円';
export const priceLabel = (price) =>
	price % 10000 === 0 ? price / 10000 + '万' : price / 1000 + '千';
export const percent = (value) => (value * 100).toFixed(1) + '%';

export function projectId(row) {
	return String(row.url?.match(/\/projects\/(\d+)/)?.[1] ?? row.projectId ?? row.id);
}

export function rewards(row) {
	const totals = new Map();
	for (const item of row.pricePatrons ?? [])
		totals.set(item.price, (totals.get(item.price) ?? 0) + item.patrons);
	return [...totals].sort((a, b) => a[0] - b[0]);
}

export function rewardTotal(row) {
	return rewards(row).reduce((sum, [price, count]) => sum + price * count, 0);
}

export function rewardValue(row, price, metric) {
	const all = rewards(row);
	const match = all.find(([p]) => p === Number(price));
	if (!match) return null;
	const [p, count] = match;
	const totalCount = all.reduce((sum, [, n]) => sum + n, 0);
	const totalAmount = all.reduce((sum, [cost, n]) => sum + cost * n, 0);
	if (metric === '支援数') return count;
	if (metric === '金額') return p * count;
	if (metric === '支援数比') return totalCount ? count / totalCount : null;
	return totalAmount ? (p * count) / totalAmount : null;
}

export function getValue(row, key, metric) {
	if (key.startsWith('price:')) return rewardValue(row, Number(key.slice(6)), metric);
	const count = row.totalpatrons ?? row.rest ?? 0;
	switch (key) {
		case 'member':
			return row.member ?? row.subject?.member ?? '';
		case 'group': {
			const groups = row.group ?? row.subject?.group ?? '';
			return Array.isArray(groups) ? (groups[0] ?? '') : String(groups).split(/[/／]/)[0].trim();
		}
		case 'total':
			return row.total;
		case 'average':
			return count ? row.total / count : null;
		case 'count':
			return count;
		case 'subtotal':
			return rewardTotal(row);
		case 'difference':
			return row.total - rewardTotal(row);
		case 'goal':
			return row.finalGoalYen ?? null;
		case 'goalDifference':
			return Number.isFinite(row.finalGoalYen) && row.finalGoalYen > 0 && Number.isFinite(row.total)
				? row.total - row.finalGoalYen
				: null;
		case 'goalRate':
			return row.finalGoalYen > 0 ? row.total / row.finalGoalYen : null;
		case 'period':
			return (
				row.period ??
				(row.start && row.end
					? (Date.parse(row.end + 'T00:00:00Z') - Date.parse(row.start + 'T00:00:00Z')) / 86400000
					: null)
			);
		case 'year':
			return row.eventYear ?? null;
		default:
			return null;
	}
}

export function sortProjects(rows, sort, secondary, metric) {
	const keys = sort ? [sort, ...secondary.filter((entry) => entry.key !== sort.key)] : secondary;
	if (!keys.length) return [...rows];
	const collator = new Intl.Collator('ja');
	return rows
		.map((row, index) => ({ row, index }))
		.sort((a, b) => {
			for (const { key, direction } of keys) {
				const left = getValue(a.row, key, metric);
				const right = getValue(b.row, key, metric);
				if (left == null || right == null) {
					if (left == null && right == null) continue;
					return left == null ? 1 : -1;
				}
				const result = typeof left === 'string' ? collator.compare(left, right) : left - right;
				if (result) return result * direction;
			}
			return a.index - b.index;
		})
		.map(({ row }) => row);
}
