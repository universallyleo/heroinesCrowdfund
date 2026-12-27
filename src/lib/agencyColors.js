// Palettes run from the lowest to highest funding tier or reward price.
function initialScheme() {
	return {
		funding: {
			limits: [1_000_000, 4_000_000, 8_000_000],
			colors: [
				{ text: '#59462e', background: '#fff7ee' },
				{ text: '#76283a', background: '#ffcccf' },
				{ text: '#7f2b0b', background: '#ffb995' },
				{ text: '#301400', background: '#ff7200' }
			]
		},
		rewards: {
			palette6: ['#2166ac', '#67a9cf', '#a8cbdc', '#dba98f', '#d65d38', '#931729'],
			palette8: ['#2166ac', '#4393c3', '#92c5de', '#d1e5f0', '#dba98f', '#db8767', '#b94b3a', '#931729'],
			// Optional exact yen price-to-color overrides, independent of the number of rewards.
			priceColors: {}
		},
		goal: {
			limits: [75, 110, 140, 190, 250],
			colors: ['#ffffb2', '#fed976', '#feb24c', '#fd8d3c', '#f03b20', '#bd0026'],
			lastLimitInclusive: true
		}
	};
}

export const agencyColors = {
	heroines: initialScheme(),
	madsink: {
		funding: {
			limits: [1_600_000, 3_000_000, 10_000_000],
			colors: [
				{ text: '#59462e', background: '#fff7ee' },
				{ text: '#76283a', background: '#ffcccf' },
				{ text: '#7f2b0b', background: '#ffb995' },
				{ text: '#301400', background: '#ff7200' }
			]
		},
		rewards: {
			palette6: ['#2166ac', '#67a9cf', '#a8cbdc', '#dba98f', '#d65d38', '#931729'],
			palette8: ['#2166ac', '#4393c3', '#92c5de', '#d1e5f0', '#dba98f', '#db8767', '#b94b3a', '#931729'],
			priceColors: {}
		},
		goal: {
			limits: [100, 140, 250],
			colors: ['#fff7ee', '#ffcccf', '#ffb995', '#ff7200'],
			textColors: ['#59462e', '#76283a', '#7f2b0b', '#301400'],
			lastLimitInclusive: false
		}
	}
};

export function fundingColor(scheme, total) {
	const index = scheme.funding.limits.findIndex((limit) => total < limit);
	return scheme.funding.colors[index < 0 ? scheme.funding.colors.length - 1 : index];
}

export function goalBandIndex(scheme, percentage) {
	const { limits, colors, lastLimitInclusive } = scheme.goal;
	const index = limits.findIndex((limit, i) =>
		lastLimitInclusive && i === limits.length - 1 ? percentage <= limit : percentage < limit
	);
	return index < 0 ? colors.length - 1 : index;
}

export function goalColor(scheme, percentage) {
	return scheme.goal.colors[goalBandIndex(scheme, percentage)];
}

export function goalColorDescription(scheme) {
	const { limits, lastLimitInclusive } = scheme.goal;
	const bands = [limits[0] + '%未満'];
	for (let i = 1; i < limits.length; i++) bands.push(limits[i - 1] + '–' + limits[i] + '%');
	bands.push(limits.at(-1) + (lastLimitInclusive ? '%超' : '%以上'));
	return '達成率＝総支援額÷最終目標額。色の区分：' + bands.join('、');
}

export function rewardColor(scheme, index, count, price) {
	const { palette6, palette8, priceColors } = scheme.rewards;
	if (Object.hasOwn(priceColors, price)) return priceColors[price];
	const palette = count === 6 ? palette6 : palette8;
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
