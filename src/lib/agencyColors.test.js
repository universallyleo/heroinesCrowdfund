// @ts-nocheck
import { describe, expect, test } from 'bun:test';
import { agencyColors, fundingColor, goalColor, goalColorDescription, rewardColor } from './agencyColors.js';

describe('agency color schemes', () => {
	test('keeps each agency independently configurable', () => {
		const changed = structuredClone(agencyColors.madsink);
		changed.funding.limits = [2_000_000, 3_000_000, 5_000_000];
		changed.rewards.priceColors[10_000] = '#123456';
		changed.goal.limits = [50, 100, 150, 200, 300];
		expect(fundingColor(changed, 1_500_000)).not.toEqual(fundingColor(agencyColors.heroines, 1_500_000));
		expect(rewardColor(changed, 2, 6, 10_000)).toBe('#123456');
		expect(rewardColor(agencyColors.heroines, 2, 6, 10_000)).toBe('#a8cbdc');
		expect(goalColor(changed, 65)).not.toBe(goalColor(agencyColors.heroines, 65));
		expect(goalColorDescription(changed)).toContain('300%以上');
	});
	test('preserves current threshold boundaries and reward palettes', () => {
		const scheme = agencyColors.heroines;
		expect(fundingColor(scheme, 999_999).background).toBe('#fff7ee');
		expect(fundingColor(scheme, 1_000_000).background).toBe('#ffcccf');
		expect(fundingColor(scheme, 4_000_000).background).toBe('#ffb995');
		expect(fundingColor(scheme, 8_000_000).background).toBe('#ff7200');
		expect(goalColor(scheme, 74.999)).toBe('#ffffb2');
		expect(goalColor(scheme, 75)).toBe('#fed976');
		expect(goalColor(scheme, 250)).toBe('#f03b20');
		expect(goalColor(scheme, 250.001)).toBe('#bd0026');
		expect(rewardColor(scheme, 0, 5, 3000)).toBe('#2166ac');
		expect(rewardColor(scheme, 4, 5, 100000)).toBe('#931729');
	});
	test('uses MAD’S iNK thresholds at each boundary', () => {
		const scheme = agencyColors.madsink;
		expect([1_599_999, 1_600_000, 3_000_000, 10_000_000].map((v) => fundingColor(scheme, v).background))
			.toEqual(['#fff7ee', '#ffcccf', '#ffb995', '#ff7200']);
		expect([99.99, 100, 140, 250].map((v) => goalColor(scheme, v)))
			.toEqual(['#fff7ee', '#ffcccf', '#ffb995', '#ff7200']);
		expect(goalColorDescription(scheme)).toContain('250%以上');
	});
});
