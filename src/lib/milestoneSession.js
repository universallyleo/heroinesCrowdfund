import { base } from '$app/paths';
import heroines from './data/agencies/heroines/milestone-revisions.json';
import madsink from './data/agencies/madsink/milestone-revisions.json';
import { createMilestoneLoader } from './milestoneLoader.js';

export const loadMilestones = createMilestoneLoader(base, {
	heroines: heroines.revisions,
	madsink: madsink.revisions
});
