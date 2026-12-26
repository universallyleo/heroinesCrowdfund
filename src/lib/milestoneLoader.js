// The manifest advertises only files available for this agency and release.
export function createMilestoneLoader(base, revisions, fetchFile = fetch) {
	const cache = new Map();
	return async ({ agencyId, projectId }) => {
		const revision = revisions[agencyId]?.[projectId];
		if (!revision) return null;
		if (!/^[a-z][a-z0-9_]*$/.test(agencyId) || !/^[1-9][0-9]*$/.test(projectId) ||
			!/^[a-f0-9]{64}$/.test(revision)) throw new Error('Invalid milestone reference');
		const key = `${agencyId}/${projectId}.${revision}`;
		if (!cache.has(key)) {
			const request = (async () => {
				const response = await fetchFile(`${base}/details/${key}.json`);
				if (!response.ok) throw new Error('Milestones unavailable');
				const data = await response.json();
				if (data.schemaVersion !== 1 || data.agencyId !== agencyId ||
					data.projectId !== projectId || !Array.isArray(data.milestones) ||
					!data.milestones.length) throw new Error('Invalid milestone file');
				const milestones = data.milestones.map(({ amountThousandYen, unlock }) => {
					const amountYen = amountThousandYen * 1000;
					if (typeof amountThousandYen !== 'number' || !Number.isSafeInteger(amountYen) ||
						amountYen <= 0 || typeof unlock !== 'string' || !unlock.trim())
						throw new Error('Invalid milestone');
					return { amountYen, unlock };
				});
				return { agencyId, projectId, milestones };
			})();
			cache.set(key, request);
			request.catch(() => { if (cache.get(key) === request) cache.delete(key); });
		}
		return cache.get(key);
	};
}
