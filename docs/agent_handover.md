# Agent handover

Read [AGENTS.md](../AGENTS.md) first for repository rules and commands. This guide
collects the decisions and procedures needed to continue work. [README.md](../README.md)
is the progress checklist. Read the relevant specification before changing a feature.
When this guide describes an implementation, check the active branch and `git status`
first. A specification or a feature-branch change is not a production deployment.

## Project and present state

This is a Japanese SvelteKit catalogue of completed CAMPFIRE crowdfunding projects.
The site is statically hosted on GitHub Pages. `heroines/imaginate` is one agency,
with `heroines` as its ID. `madsink` is MAD’S iNK. The agency selector switches the
dataset, title, attribution, update date and filters together. The imaginate profile
is an attribution link, not another discovery source.

The custom desktop table and mobile ranking view are integrated into main.
The user has reviewed their UI. Full cross-agency, mobile, build
and release acceptance remains on the README checklist. The mobile project-card option
is deferred for redesign. The feature-branch D1 build, backup and restore changes were
rehearsed in GitHub against an isolated database. The full production update workflow
has not been exercised end to end. Check
the worktree before starting since changes may be uncommitted. Do not merge or deploy
merely because a design is finalized or the feature branch has been pushed.

The feature branch incorporated 13 newer HEROINES projects from `main`, for 353
HEROINES projects at that point. Their milestone details remain unreviewed and their
goals unknown. GitHub successfully built the feature branch under the Pages subpath
and read 365 pinned lists from D1. The update and restore flows still require an
end-to-end workflow rehearsal. The feature validation action restored all 2,892
rows into a temporary D1 database, tested a reviewed update and export, and deleted
the temporary database. It did not publish the site or test the production
`update-data.yml` orchestration.

The database `idol-crowdfund` contains the first reviewed D1 import. That import
verified 2,892 milestone thresholds across 365 projects. Those are historical counts,
not a promise that the database or snapshots will never change. Two deleted pages,
[979262](https://camp-fire.jp/projects/979262/view) and
[956389](https://camp-fire.jp/projects/956389/view), remain uncollected. Keep their
goals unknown, issue no milestone request for them and retain their project notes.
The user said those 生誕祭 did not occur because the members left.

## Design decisions

The [table specification](specs/2026-12-24-spec-responsive_catalogue.md) and
[mobile specification](specs/2026-12-26-spec-mobile_catalogue.md) describe the
agreed design. Apply later decisions over old prototypes. In particular:

- On PC, only the external-link icon opens CAMPFIRE. The whole member cell is not
  a link. The group logo defaults to visible and can be hidden. Do not add a
  project-page photograph or watermark. The user chose to drop that idea.
- Keep the row number after sorting. Show total funding, average and supporter count
  together. The reward total and its difference from reported funding are separate.
  The difference is meaningful because supporters can add extra money.
- Reward prices can be filtered from the columns when their events are filtered.
  Preserve the price-level comparison, its count/amount selection, percentages,
  color-coded bar and sorting controls. Treat duplicate prices as needing review,
  not proof of distinct rewards.
- 内訳 is an independent rightmost control. On PC, milestones belong beside the
  reward table when present. On mobile, the compact ranking and expandable details
  are the default below 960 px. Forcing the PC table on a phone needs a warning.
- `爆誕祭` in a title is a styled name for `生誕祭`. Preserve the original title
  while storing and filtering the event type as `生誕祭`.
- Weighted ranking and more elaborate reward analytics are deferred. Avoid adding
  planning or test messages to the visitor-facing UI.
- Funding, reward-price and achievement colors are configured independently per agency
  in `src/lib/agencyColors.js`. MAD’S iNK funding thresholds are ¥1.6m, ¥3m and ¥10m,
  and achievement thresholds are 100%, 140% and 250%. Each threshold starts the
  higher tier. Its reward palette currently matches HEROINES but remains independent.
  HEROINES achievement has its own six bands, with exactly 250% in the fifth.
- Display the signed goal difference as total funding minus the goal. Positive
  values are red and negative values green by default, with a saved color-swap option.
  The reward difference is displayed without color or a plus sign.
  The advanced settings show live examples. Display preferences are stored locally
  by the browser; filters and open breakdowns remain session-only.
- Group filters show one row per group. Expand 兼任 to include or exclude a shared
  member's joint projects. The same shared project is excluded through every group
  that lists it, while single-group projects remain. Draft and applied exclusions
  stay in the agency's session state and reset with other filters.
- The member panel has separate show-only and exclude selectors with group
  headings. Selecting a name in the exclude selector adds it immediately to a
  removable list. Member exclusions apply after group filters and remain in the
  agency's session state until reset or removal.

For current code, start at `src/routes/+page.svelte`, `src/lib/AgencyProjects.svelte`,
`src/lib/ProjectDataTable.svelte`, `src/lib/projectTable.js` and `src/lib/agencyState.js`.
The registry is `src/lib/data/agencies.json`. The HEROINES snapshot is
`src/lib/data/heroinesCF.json` and the MAD’S iNK snapshot is
`src/lib/data/agencies/madsink/projects.json`.

## Data and milestone meanings

The [architecture specification](specs/2026-12-25-spec-project_data_architecture.md)
and [D1 specification](specs/2026-12-26-spec-d1_milestones.md) are authoritative for
the intended data contract.

- The agency snapshot contains project information, rewards, totals and
  `finalGoalYen` as whole yen. A missing or null goal means unknown, not zero.
- A reward is selected by a supporter at a pledge price. A milestone is an achievement
  unlocked by the project's total funding. D1 stores milestones in thousand yen,
  preserving fractional thousands for amounts that are not multiples of 1,000.
- The final goal comes from the organizer's bold achievement list in the project
  description. Ignore CAMPFIRE's own 100% goal. A final threshold describing how
  additional funds will be used counts as the goal, including a closing `¥…〜`
  sentence. Without a separate closing threshold, use the highest listed achievement.
  Ask the user about conflicting or ambiguous cases instead of guessing.
- Keep Japanese unlock text as written, including meaningful annotations. For distinct
  unlocks at the same threshold, join descriptions in source order with ` + `.
  A closing sentence that only describes use of extra funds is not an additional unlock.
  Preserve the original source and the user's decisions in the review files.
- Use agency ID plus the decimal CAMPFIRE project ID for ownership. The processed
  table row index is not a durable project ID. D1 keeps versioned milestone rows.
  Each agency's manifest pins the version that belongs to its snapshot.

The browser uses versioned static detail files, loaded only when an advertised
project's 内訳 opens. `milestoneSession.js` and `milestoneLoader.js` share successful
and in-flight requests within the session and allow retry after failure. Projects
without a pin need no request. `static/details/` supplies development files.
The feature-branch Pages build generates release files from pinned D1 versions and
fails if they are missing or inconsistent. It uses the read-only key. No browser
connects directly to D1.

## Scraping and reviewing

1. Read `AGENTS.md` and the agency registry. Use the existing manual GitHub action
   **Update scraped crowdfunding data** or run a local dry run as documented in
   README. Discovery is per agency. Do not treat `--full-scan` as a historical
   milestone backfill. Existing completed pages are skipped by the normal pipeline.
2. Inspect `run_report.json`, source outcomes, warnings, failures and pending entries.
   A partial run can contain valid results while reporting failures. A failed source
   preserves its checkpoint. Keep unfinished and failed projects pending. Do not
   silently discard them or mark a failed run successful.
3. Check each new project against its source. Verify URL/ID, title, agency, group,
   member, event type and event year, dates, funding, supporter counts and reward
   prices. The amount derived from rewards can differ from reported funding. Check
   duplicate project IDs. For MAD’S iNK, use the latest known group mapping, including
   historical projects. Ask the user about unknown members or ambiguous mappings.
4. `candidate_milestones.json` is an unapproved extraction. Compare the emphasized
   source section, every amount, unlock, closing line and relevant note with the
   candidate. Check malformed commas, duplicate thresholds, missing descriptions,
   unusual headings and conflicting goals. A generic review warning does not itself
   approve the content. Never publish an inferred or questionable value silently.
5. When uncertain, ask the user here and include the project link, the exact source
   phrase, the proposed value and its unit. Bundle related questions when useful.
   A missing or misplaced comma alone does not require confirmation when the intended
   amount is clear and consistent with neighbouring milestones. Ask if the amount
   is inconsistent with its neighbours or remains ambiguous for another reason.
   Record confirmed corrections and source wording in
   `scrape_data/milestone-research/reviewed-corrections.json` or an appropriate
   review record. Update the scraper when a confirmed pattern can be handled safely.
   User confirmation of a goal alone does not approve every unlock.
6. Only after review, prepare `scrape_data/reviewed-milestones/<agency>.json`
   in the format documented in [migration history](catalogue-migration-history.md#確認済みマイルストーンの更新).
   It is an explicit, committed review input,
   separate from automatically generated candidates. Include only reviewed projects.
   The implemented publishing path checks ownership, reads each new D1 revision back,
   then updates the goal, manifest, metadata and detail file. Repeating the same
   approved content is a no-op. The manual action currently checks out `main`,
   so changes to the workflow on a feature branch do not change the live workflow.

Historical candidates and source lines live under `scrape_data/milestone-research/`.
`review-needed.md` reports extraction flags, and `backfill_milestones.py` can
reparse cached pages. These files and the old goal-sample overlays are not the
visitor-facing source of truth. Keep extraction diagnostics out of the public UI.
Do not fetch or store project-header photos as member-cell backgrounds.

## Operations and recovery

Use `bun run dev` for local work, `bun run check` for Svelte checks and
`python -m unittest discover -s scrape_data -p 'test_*.py' -v` for scraper and
update tests. Run checks appropriate to the change. The user prefers avoiding
repeated builds and redundant test runs. If a server is started solely for a check,
stop that server afterward. Preserve any server the user asked to keep running.

The manual scrape stages its output and `apply_update.py` validates ownership,
source fingerprints and flags. `--publish` requires a clean `main` checkout.
No-op and progress-only runs must preserve the agency content timestamp and avoid
unnecessary public rebuilds. Never overwrite a verified list on a failed scrape.
An unchanged goal does not imply unchanged milestone content.

The implemented feature-branch backup workflow takes a D1 snapshot before applying
an agency's reviewed milestone file. It also offers a manual backup and a restore
that adds missing rows but refuses conflicting existing rows. GitHub artifacts expire
after at most 90 days and should be downloaded when longer retention is needed.
Cloudflare Time Travel has its own retention period. See the [migration history](catalogue-migration-history.md) for the recovery
steps. Restore the matching agency snapshot, metadata and milestone manifest
together, verify the corresponding D1 revisions, then build current `main`.
Restoring D1 alone does not restore or deploy the website. Perform a restore,
merge or production deployment only when requested or otherwise authorized.

`.github/workflows/validate-feature.yml` runs tests, a Pages build and a read-only D1
export on feature-branch pushes. Its opt-in D1 rehearsal creates an isolated temporary
database, restores the read-only backup, tests an update, then verifies its identity
before deletion. It runs only when explicitly selected in a manual dispatch or when
the push commit message contains `[d1-rehearsal]`. It never uses the production
database as the write target. An interrupted runner can leave a temporary database,
so check the action log for its cleanup result.

The GitHub Actions variables are `CLOUDFLARE_ACCOUNT_ID` and
`CLOUDFLARE_D1_DATABASE_ID`. The separate secrets are
`CLOUDFLARE_D1_READ_TOKEN` and `CLOUDFLARE_D1_WRITE_TOKEN`. Do not print,
request in chat, commit or expose their values. The Pages build only needs read access.
After any implementation, report what was actually checked and distinguish local
simulation from GitHub execution and production deployment.
