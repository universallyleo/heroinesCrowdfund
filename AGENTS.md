# Project reference

Start with [the agent handover](docs/agent_handover.md) for the current branch status,
design decisions, scrape review procedure and D1 release and recovery workflow. Consult
[README](README.md) for the checklist and the linked specifications for full details.

Japanese SPA summarizing idol crowdfunding projects from CAMPFIRE, with separate agency snapshots.
The catalogue groups idol crowdfunding projects by agency. HEROINES is the public-known
name and imaginate the company name for the same agency; they are not separate agencies.
Use the exact proper-name label `heroines/imaginate` in the agency selector,
without a katakana translation. Registered agencies are `heroines` and `madsink` (MAD’S iNK).
Scraping runs manually outside the app. The browser displays a bundled JSON snapshot
with filters, sorting, pagination, funding totals, supporter counts, and reward breakdowns.
Here, an agency "database" means a committed JSON snapshot. Cloudflare D1 stores reviewed
milestones for the planned export workflow. The browser uses static files and has no
runtime database API or LLM integration.

## Design spec convention

- Store feature designs in `docs/specs/` as `YYYY-MM-DD-<status>-<feature>.md`.
  Use the design's creation date in Japan time and a snake_case feature name.
- Status is `design` while being developed, `spec` once the design is finalized with user agreement,
  and `implemented` only after implementation and its required validation are complete.
  Rename the same document when its status changes, retaining its creation date and
  feature name; update links and its internal status instead of keeping duplicate copies.
- A finalized spec records the design, not permission to implement. Respect any separate
  user confirmation requirement, and keep proposed behavior distinct from current behavior.
- Finalized designs awaiting implementation are the
  [responsive catalogue and data table](docs/specs/2026-12-24-spec-responsive_catalogue.md),
  [mobile catalogue](docs/specs/2026-12-26-spec-mobile_catalogue.md),
  [project data architecture](docs/specs/2026-12-25-spec-project_data_architecture.md)
  and [D1 milestone schema](docs/specs/2026-12-26-spec-d1_milestones.md).
  They define the organizer's final goal, milestone delivery and the replacement table.
  The stack and data flow below describe the current app.
- The implemented `multiple_agency` design is
  [2026-09-10-implemented-multiple_agency.md](docs/specs/2026-09-10-implemented-multiple_agency.md).
  Implementation was explicitly authorized on 2026-11-15, including MAD’S iNK onboarding.
  The frontend was completed before editing the update workflow. Feature-branch delivery
  does not authorize merging or deploying to production.

## Multi-agency behavior and maintenance

- The Japanese `事務所` selector changes the title, attribution links, content-update date,
  data table, and filters together. Both heroines/imaginate CAMPFIRE links remain visible;
  imaginate is attribution only, not an automated discovery profile.
- Snapshots load lazily and successful imports are cached. The parent page owns per-agency
  session settings; keyed `AgencyProjects` instances recreate tables/filter indexes. Switching
  back restores draft and applied filters independently, sort, page size, and page number.
  Refresh returns to heroines. Display settings are stored in localStorage, including theme,
  mobile layout, difference colors and per-agency table preferences. Filters and expanded rows
  remain session-only. There is no URL persistence.
- First visit shows all completed projects in snapshot order, 20 rows per page. Funding bounds
  derive from the selected data and round outward to thousands of yen. Apply/reset returns to
  page 1; reset preserves sort and page size. Loading, retry, reload, empty, and no-match UI is Japanese.
- `src/lib/data/agencies.json` is the shared frontend/Python registry. Stable IDs resolve owned
  database, metadata, progress, and backup paths, plus named scrapers and discovery profiles.
  Keep manual workflow choices synchronized with registry IDs. All entries are visible.
- Each agency's `updatedAt` means record-content update, not scrape attempt or build time.
  No-op/progress-only/error runs preserve it. The footer's `サイト更新` is the build date.
  Heroines metadata was bootstrapped from its verified content commit on 2026-11-12.
- MAD’S iNK titles require `campfire_madsink.py`; financial HTML parsing remains shared.
  `madsink_members.json` records reviewed membership and reference links. Per the user,
  use **latest known** groups even for historical events: main group first, then collaboration
  groups, joined by `/` in `subject.group`, matching the existing heroines format.
  `ちちゃめど` and `まっずぷりんす` are collaboration groups. The user confirmed all five
  shortened MADS PRINCE names and retaining MADMED for former members without a newer group.
  Unknown/ambiguous members must be confirmed with the user, never guessed. Update the mapping
  after review; the next valid MAD’S iNK stage reapplies it to stored rows and updates freshness
  if record content changes. Editing mapping files alone does not update bundled records.
- Initial MAD’S iNK scrape: 27 completed projects and one pending open project (`991831`),
  with no parsing failures. Heroines' 340 records were preserved with an identical Git content hash; its checkpoint
  `990003` and 14 pending entries were migrated losslessly into per-source progress.

## Stack

- Svelte 5 runes, SvelteKit 2, Vite 7, JavaScript ES modules with JSDoc.
- `ProjectDataTable.svelte` manages table sorting, event filters and pagination;
  pure agency filters select rows for its parent. The table integration is on a feature branch.
- Component CSS and shared CSS variables; no CSS framework.
- Bun for dependencies and data scripts; `bun.lock` is the committed lockfile.
- Python CLI with `requests` and BeautifulSoup for automated scraping; the notebook
  remains available with `pyperclip` as a manual reference.
- Static adapter and GitHub Actions deploy to GitHub Pages.
- `svelte-check`, TypeScript tooling, and Prettier. Several core files use `@ts-nocheck`.
- `@svar-ui/svelte-grid` is installed but unused by the current app.

## File map

| Path                                                      | Responsibility                                                               |
| --------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `src/routes/+page.svelte`                                 | Agency selection/loading, parent session state, header/metadata/footer.      |
| `src/routes/+page.js`                                     | `prerender = true`, `ssr = false`: static shell with client rendering.       |
| `src/routes/+layout.svelte`                               | Favicon, shared CSS variables, layout wrapper.                               |
| `src/lib/procData.js`                                     | Pure per-snapshot rows/indexes; money and UTC calendar-day formatting.       |
| `src/lib/agencies.js`, `agencyCatalog.js`                 | Registry imports, lazy/cached loading, stale-result protection, Japan dates. |
| `src/lib/agencyState.js`                                  | Independent draft/applied filters, defaults/reset, pure row selection.       |
| `src/lib/AgencyProjects.svelte`                           | Keyed table subtree, logo mapping and per-agency filtering state.            |
| `src/lib/milestoneLoader.js`, `static/details/`          | Versioned milestone file loading and initial verified static detail files.   |
| `src/lib/ProjectDataTable.svelte`, `projectTable.js`      | Responsive table, reward calculations, sorting and display settings.         |
| `src/lib/agencyColors.js`                                 | Independent agency funding, reward and achievement color settings.          |
| `src/lib/data/agencies.json`                              | Registry consumed by JS and Python.                                          |
| `src/lib/data/agencies/*/metadata.json`                   | Agency ownership and last record-content update timestamp.                   |
| `src/lib/data/agencies/madsink/projects.json`             | Reviewed MAD’S iNK completed records.                                        |
| `scrape_data/agency_config.py`                            | Registry/path/schema validation and lossless legacy progress migration.      |
| `scrape_data/campfire_madsink.py`, `madsink_members.json` | MAD’S iNK title/year parser and reviewed latest-group mapping.               |
| `scrape_data/summarize_report.py`                         | GitHub coverage warnings and run summary.                                    |
| `scrape_data/progress/madsink.json`                       | MAD’S iNK checkpoints and pending projects.                                  |
| `src/lib/data/heroinesCF.json`                            | Dataset bundled into the app. Filename is not a freshness guarantee.         |
| `src/lib/ProjectSelector.svelte`                          | Legacy standalone filter sidebar; not rendered by the integrated table.      |
| `src/lib/GroupFilter.svelte`                              | Group checkboxes and project counts.                                         |
| `src/lib/*Cell.svelte`, `ThSortCustom.svelte`             | Cell rendering and sortable headers.                                         |
| `src/lib/ProjectOverview.svelte`                          | Unused view-switch placeholder.                                              |
| `src/lib/assets/`, `static/`                              | Imported images/icons and static-file directory.                             |
| `scrape_data/scraper.py`                                  | Automated listing discovery, project parsing, validation, and staged output. |
| `scrape_data/milestones.py`                               | Review-only milestone extraction from project descriptions, in thousand yen. |
| `scrape_data/milestone-research/`                         | Separate historical candidates, source lines and user-confirmed corrections. |
| `scrape_data/backfill_milestones.py`, `build_goal_samples.py` | Historical collection and feature-branch goal preview generation.       |
| `scrape_data/migrate_milestones.py`, `milestones.sql` | Local SQLite preview and versioned JSON exports in ignored `scrape_data/milestone-local/`. |
| `scrape_data/reviewed_milestone_updates.py`                | Publishes explicitly reviewed agency milestone files to D1 during the manual update. |
| `scrape_data/export_d1_milestones.py`                      | Exports pinned D1 revisions into Pages build output with integrity checks.   |
| `scrape_data/d1_backup.py`, `.github/workflows/d1-backup.yml` | D1 backup and non-overwriting restoration, including historical revisions. |
| `src/lib/data/goal-samples/`                              | Separate yen-valued candidate-goal overlays for the feature-branch preview. |
| `src/lib/data/project-notes/heroines.json`                 | User-provided project notes displayed in the relevant expanded breakdowns.   |
| `scrape_data/apply_update.py`                             | Applies staged files, creates backups, commits, and pushes database updates. |
| `scrape_data/scrape_progress.json`                        | Committed checkpoint and pending-project state.                              |
| `scrape_data/test_*.py`                                   | Scraper and update-application tests run by the GitHub Action.               |
| `scrape_data/scraper.ipynb`                               | Optional manual scraping reference; not used by the automated workflow.      |
| `scrape_data/old/`                                        | Archived manual scripts and historical exports; not used by the pipeline.    |
| `.github/workflows/build.yml`                             | Build and Pages deployment.                                                  |
| `.github/workflows/update-data.yml`                       | Manual scrape, staged merge, backup, push, and rebuild orchestration.        |

## Data flow

1. The manual `Update scraped crowdfunding data` action selects one agency. `scraper.py
--agency <id>` resolves files/sources from the registry, validates ownership/data, and
   traverses each configured listing sequentially to its own checkpoint (null = complete scan).
   `--full-scan` ignores discovery checkpoints but skips already stored historical pages.
2. Deduplicate canonical project IDs across profiles. Keep failed/unfinished projects pending.
   Retry known pending URLs even if every listing fails. Failed discovery preserves that source's
   checkpoint and discards its incomplete results; successful sources/pending completions may publish.
   Total operational failure stages no applicable update. Partial reports remain applicable.
3. Stage database, metadata, progress, and report in a temporary directory. Reports include agency,
   source outcomes, source/registry fingerprints, and content-change flags. Scraping never directly
   changes committed data. New project pages also produce `candidate_milestones.json` with
   original Japanese descriptions and amounts in thousand yen, for manual review only. These
   candidates are not applied or published; existing records are not backfilled. All diagnostics
   stay in GitHub, not the SPA.
4. `apply_update.py --agency <id>` validates all candidates, identities, fingerprints, and semantic
   change flags before writes. Changed records create an exact database/metadata backup pair under
   `src/lib/data/old/<agency>/backup_at_<UTC>_run<id>_attempt<attempt>{,.metadata}.json`.
   Local application failures roll back owned files. `--publish` additionally requires a clean main
   checkout, stages only owned changed paths/backups, commits, and pushes without force.
   Without `--publish`, application is local and performs no Git operations.
   With `--publish`, an optional committed `scrape_data/reviewed-milestones/<agency>.json`
   supplies explicitly reviewed milestone lists. New D1 revisions are read back before the matching
   snapshot, manifest, metadata and static files are committed. A D1 artifact backup precedes
   reviewed updates. Snapshot backups include their matching milestone manifest. Dry runs do not apply them.
5. Public record/metadata changes explicitly invoke `build.yml` at the pushed SHA. Progress-only
   updates do not rebuild. Dry runs upload reports/candidates without application, backups, or Git.
   Updates share repository-wide serialization. The build refuses an obsolete revision at deployment
   time; after deployment failure, rerun at current main instead of relying on another scrape.
6. On selection, `processAgencyData(records)` keeps `per === '終了'`, flattens `subject`, derives
   `totalpatrons`, `averageFund`, `period`, and `ppTotal`, and returns independent `gpMap`, `mbSet`,
   and `yrSelection`. Raw cached records are not mutated. Zero supporters display `—` for the average.
   The member and funding header panels update their own draft/applied conditions independently;
   on phones the ranking list uses a sorting sheet and filter sheet. Project cards are
   deferred pending redesign; PC display can be forced after a warning.
   The phone layout preference is held by the parent page for the current session.
   The desktop event filters remain in the event menu.
   The feature branch stores reviewed goals in agency snapshots and loads milestone details
   on demand from versioned files under `static/details/`, using agency revision manifests.
   Those files were verified against D1 during initial import. The feature-branch Pages
   build exports the pinned revisions from D1 into its generated output. GitHub validation
   and production deployment are pending. Historical review data is not loaded in the browser.
7. The notebook remains a manual reference; historical scripts under `scrape_data/old/` are not
   part of this pipeline. For manual record corrections, update the matching metadata timestamp,
   validate, and rebuild. Changing scraping code alone does not change the app's snapshot.

Raw records contain `url`, `title`, numeric `total` (yen), numeric `rest` (supporters),
`per`, `start`/`end` (`YYYY-MM-DD`), `eventYear`, `subject: { group, member, type }`,
and `pricePatrons: [{ price, patrons }]`. Some historical exports also contain `sub`.
Groups split on `/` or `／`; the member index splits on commas.
`爆誕祭` in a project title is a stylized name for `生誕祭`. Preserve the title and
store its event type as `生誕祭` for filtering and display.
`ppTotal` sums reward price × supporters and is distinct from reported `total`.

Before updating data, check duplicate URLs, subject parsing, numeric fields, and event year.
The notebook uses the start year and hardcodes completed status; the older merge script
extracts event year from `sub`. Review these values against the project details.

Current scraping scope is CAMPFIRE only. Its page scraper and normalized record format
are intended for reuse by future agencies, but compatibility is not guaranteed: page
markup, title/member conventions, and event-year extraction may differ. Check representative
pages before onboarding an agency. If the existing parser does not fit, add a suitable
page-scraper script/adapter and review orchestration, dependencies, validation, and GitHub
Actions for required changes; do not assume selecting a different database is sufficient.
Current discovery profiles are `https://camp-fire.jp/profile/heroines/projects/post` and
`https://camp-fire.jp/profile/madsink/projects/post`, each scoped to its own agency.
The imaginate attribution link is not an additional automated discovery source.

## Commands and deployment

- Install: `bun install`; develop: `bun run dev`.
- Validate app changes: `bun test`; `bun run check`; build: `bun run build`; preview: `bun run preview`.
- Scraper tests: `python -m unittest discover -s scrape_data -p 'test_*.py' -v`.
- Local dry run: `python scrape_data/scraper.py --agency madsink --output-dir <temporary-directory>`.
- Local milestone preview: `python scrape_data/migrate_milestones.py`. Use `--stage <temporary-directory>` for a new scraper stage, or `--export-only` to regenerate details from the local database and manifests. This includes review candidates and does not apply or publish changes.
- Full scan: add `--full-scan`; the GitHub Action exposes the same option as an input.
- Formatting: `bun run lint` (Prettier only), `bun run format`.
- The scraper and update scripts have a Python unittest suite. The GitHub Action runs
  it before every scrape; frontend validation uses `bun test`, `bun run check`, and `bun run build`.
- Static output goes to `build/`. Production `BASE_PATH` controls the deployment subpath;
  CI sets it to `/<repository-name>`. Development uses an empty base path.
- Automatic deployment watches `src/**`, `static/**`, and `svelte.config.js` on `main`.
  Other changes require a manual workflow run or a watched-file change.
- `vite.config.js` injects `__BUILD_DATE__`; the footer shows build date, not scrape date.
- Scraper requests are sequential, spaced by one second, limited to 30 seconds, and retried
  three times. Failed sources/projects retain retry state while valid partial stages can publish.
- Run the `Update scraped crowdfunding data` workflow manually from GitHub. `dry_run=true`
  uploads staged results without committing, while `full_scan=true` ignores discovery checkpoints.
- The production workflow uses Node 24-compatible action versions (`checkout@v6`,
  `setup-python@v6`, `upload-artifact@v6`, `upload-pages-artifact@v5`, and
  `deploy-pages@v5`). Feature-branch validation does not constitute a production deployment.
- Restore a matching agency database/metadata backup pair together, retaining its original
  `updatedAt`, commit, then run the Pages build. Restore progress from Git too if intentionally
  rewinding discovery; otherwise review/full-scan so checkpoints do not skip removed records.
  Legacy heroines backups remain under `src/lib/data/old/`; recover their verified content date
  from Git, or use `null` when unknown. Never substitute another agency's metadata/progress.
- For milestone-enabled snapshots also restore the matching `.milestones.json` manifest.
  The manual D1 backup/restore workflow preserves all D1 revisions in a GitHub artifact for
  up to 90 days. Its restore adds missing rows and rejects conflicts without overwriting.
  Restore matching Git snapshot/metadata/pins separately and rebuild current main.
- Build recovery: `build.yml` has a manual `checkout-ref` input. Use current main (or a superseding
  revision containing the data commit); obsolete revisions are rejected before Pages deployment.

Keep Japanese UI text and existing Svelte/CSS patterns. Treat `.svelte-kit/`, `build/`,
and `node_modules/` as generated. Update this reference when architecture or data flow changes.
