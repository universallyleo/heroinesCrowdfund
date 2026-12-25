# ProjectDataTable

`ProjectDataTable.svelte` displays one agency's completed projects. The catalogue
uses it from `AgencyProjects.svelte`. It can also be imported independently and
given the processed rows from `processAgencyData`.

```svelte
<script>
	import ProjectDataTable from '$lib/ProjectDataTable.svelte';
	import { processAgencyData } from '$lib/procData.js';
	import projects from '$lib/data/heroinesCF.json';

	let tableState = $state();
	const view = processAgencyData(projects);
	const logos = { 'iLiFE!': '/heroinesCrowdfund/gpLogo/ilife.jpg' };
</script>

<ProjectDataTable rows={view.processedData} agencyId="heroines" {logos} bind:tableState />
```

Resolve logo paths using SvelteKit's configured base path in production. The example
above uses the GitHub Pages base path. Supply URLs for the primary group names as
keys. Missing mappings leave the member name visible without an image.

## Properties

| Property         | Purpose                                                                               |
| ---------------- | ------------------------------------------------------------------------------------- |
| `rows`           | Processed project rows. The parent may apply group, member and funding filters first. |
| `agencyId`       | Stable agency identifier used to scope detail keys. Defaults to `heroines`.           |
| `logos`          | Optional map from primary group names to logo URLs.                                   |
| `tableState`     | Optional bindable state object. If omitted, the component owns its own state.         |
| `loadMilestones` | Optional asynchronous function receiving `{ agencyId, projectId, row }`.              |
| `eventRows`      | Optional complete agency rows used to populate the event filter choices.              |
| `onEventApply`   | Optional callback receiving the applied year and type.                                |

The rows must have unique CAMPFIRE project URLs, `total`, `pricePatrons`,
`eventYear`, `start`, `end`, and the processed `member`, `group`,
`type`, `totalpatrons` and `period` fields. `finalGoalYen` is optional.
The goal is shown as unknown when absent or null. Keep the source array in snapshot
order because it is also the final tie-breaker.

The component handles sorting, pagination, year/type filters, reward display modes,
visible prices, expansion and display settings. The catalogue's parent applies
group, member and funding filters and coordinates their draft/applied state with
the table's event filters. Pass an already filtered `rows` array, supply the full
agency rows as `eventRows`, and reset `tableState.page` when applying a parent filter.

When maintaining independent sessions for agencies, keep one reactive
`tableState` object per agency and remount the component with a keyed block
on agency changes. Its `year` and `type` properties are the applied event
filters. The parent can update them to keep other filtering controls synchronized.
The state is session-only and is not persisted automatically.
The `pageSize` field is a number or `'all'` for every matching project.

The optional milestone loader returns `null` when no detail file is available,
or an object with matching agency and project IDs.

```js
async function loadMilestones({ agencyId, projectId }) {
	// The parent resolves the published file for this project.
	return {
		schemaVersion: 1,
		agencyId,
		projectId,
		milestones: [{ amountYen: 100000, unlock: 'イベント開催' }]
	};
}
```

The component calls the loader after a row opens, caches successful results
within the mounted instance and offers retry after rejection. Passing no loader
keeps the financial breakdown available without requesting milestones.
