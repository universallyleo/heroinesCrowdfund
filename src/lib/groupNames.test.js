// @ts-nocheck
import { expect, test } from 'bun:test';
import { groupId, groupName } from './groupNames.js';

test('MADOROMI legacy and current identifiers share the requested labels', () => {
	expect(groupId('MADOROMI')).toBe('madoromi');
	expect(groupId('madoromi')).toBe('madoromi');
	expect(groupName('madoromi')).toBe('MADOROMI-マドロミ-');
	expect(groupName('madoromi', true)).toBe('MADOROMI');
	expect(groupName('めっ！')).toBe('めっ！');
});
