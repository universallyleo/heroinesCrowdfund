# Responsive crowdfunding catalogue and data table

**Status** `spec` · **Feature** `responsive_catalogue`

Created 2026-12-24 in Japan. Finalized 2026-12-25 in Japan.

This specification describes the agreed design for the Svelte table and mobile list.
Implementation and deployment are separate decisions. The
[existing agency behaviour](2026-09-10-implemented-multiple_agency.md) continues to apply.
The [project data architecture](2026-12-25-spec-project_data_architecture.md) defines
where the table gets its values and how 内訳 loads milestones.

## Comparison layout

Keep the project identity in view while comparing total funding, individual reward
prices and the amount attributable to rewards. Each project occupies one numbered row.
The two header lines mirror the values in the cells beneath them.

| Order | First header line                     | Second header line          | Row content                                      |
| ----- | ------------------------------------- | --------------------------- | ------------------------------------------------ |
| 1     | #                                     | Spans both lines            | Position in the filtered, sorted result          |
| 2     | メンバー                              | Spans both lines            | Group logo, member, external-link icon and group |
| 3     | 総支援額                              | 平均 / 人数                 | Reported total above average and supporter count |
| 4     | クラファ期間                          | Spans both lines            | Start and end dates and elapsed days             |
| 5     | リターン単価別の支援状況 and controls | Prices or ratio denominator | One metric per price or one segmented bar        |
| 6     | リターン合計                          | 差額                        | Reward subtotal above the difference             |
| 7     | イベント                              | Spans both lines            | Event year and type                              |
| 8     | 最終目標額                            | Spans both lines            | Final project goal in yen                        |
| 9     | 内訳                                  | Spans both lines            | Disclosure icon at the right edge                |

Keep the first two columns pinned on desktop. Keep the header aligned with the price
cells when the user changes the metric, filter or visible columns. Give the remaining
columns enough room for full amounts. Switch to the compact layout before labels or
numbers overlap. A project can expand across the table beneath its own row.
Center the table when it is narrower than the viewport, and use subtle separators
after the member column and around the reward group. On a long table, provide a
floating control that returns to the table header.

The [early funding study](../prototypes/funding-row.html) illustrates logo placement
and shading. Its project-photo watermark is superseded by the decision below, as are
its header, sorting and disclosure experiments. Measurements, icon geometry and the
treatment of crowded labels below are starting points for visual validation.

## Table behaviour

Replace the `@vincjo/datatables` dependency with a project-owned Svelte 5 table using
semantic table markup, Svelte runes and component CSS. Keep filtering, calculations,
sorting and pagination in shared, testable JavaScript so both layouts produce the
same results. Keep the original snapshot immutable.

1. Load the selected agency’s completed projects in snapshot order. Derive the stable
   CAMPFIRE project ID, group and member indexes, calendar duration and financial values.
2. Apply the active filters across the entire agency. Derive available reward prices
   and any comparison scales from all matching projects.
3. Sort using unrounded values, apply any ordered tie-breakers, then use snapshot order
   as the final tie-breaker. Missing values sort last in either direction. Keep real zeros.
4. Number the sorted projects from 1, then take the requested page. Render disclosures
   for the relevant projects, keyed by agency and project ID. A row index is never an identity.

### Session and controls

- Preserve the Japanese 事務所 selector, attribution, content dates, loading, retry,
  empty and no-match states. Start with `heroines/imaginate`, all completed projects,
  掲載順 and 20 rows. Support MAD’S iNK independently.
- Keep draft and applied filters separate. Retain group, member, event year and funding
  range, and add event type. Combine criteria with AND. Match any selected group and
  any listed member of a joint project where applicable. Use inclusive funding bounds
  in 1,000円 steps. Preview the matched count once per project. Keep apply and reset
  actions visible while options scroll.
- The group list has one row per group. Groups with joint projects have an expandable
  兼任 control. Its child rows name the member and other group and let the user
  include or exclude that shared project combination. The same shared combination
  stays in sync in both groups. Exclusion wins even if both groups are selected.
  Single-group projects remain visible. Group counts update with the exclusions,
  and matched projects are counted only once. These choices are session filters,
  not saved display settings. Checking a group with joint projects opens its 兼任
  rows automatically; unchecking the group closes them. A control before
  すべて選択 opens or closes all 兼任 rows without changing which projects match.
- Place group and member controls in the member column header, and the funding range
  in the total-funding header. On phones expose equivalent controls above the ranking list.
  Each panel applies or clears only its own criteria, keeping other drafts and applied
  filters intact. The funding panel accepts both numeric values and range sliders.
- The member panel has separate selectors for 表示するメンバー and 除外するメンバー,
  with a divider between them. Group headings divide the names inside both
  selectors and cannot be selected as members. Choosing a member in the first
  selector keeps the current show-only behavior. Choosing one in the second
  immediately adds the name to a removable 除外したメンバー list below it. Multiple
  names can be excluded. Removing
  a name lets that member appear again under the remaining group and project rules.
  Exclusion applies after group matching and removes a joint-member project if any
  named member is excluded. A divider separates the ordering controls from the
  group controls. Apply and reset treat these names as session filters.
- In the member panel offer group and member sorting, including a second sort key and
  independent directions. Sort a collaboration by its first listed group and retain
  unrelated tie-breakers. Show the active order in the footer.
- Apply and reset return to page 1. Reset clears project filters while retaining page
  size and any valid sort. Preserve the page-size choices 5, 10, 20, 50, 100, 200,
  300 and 全件. 全件 shows every matching project on one page.
  Show the range, total count and page navigation. Clamp invalid pages after changes.
- Keep the current sort, page, size, filters, metric, hidden prices and expanded project
  IDs separately for each agency during the session. Switching layouts uses the same
  state. Persist display preferences and sort settings in browser storage, separately
  for each agency where applicable. Filters and expanded projects remain session-only.
- Retain member and duration sorting. Add independent sorts for the final goal,
  its signed difference from total funding, achievement percentage, reward subtotal,
  reward difference, event year and selected reward metric at a given price.
  A quick sort starts on page 1. Use a visible direction indicator, an accessible
  control name and an announced sort description, including any tie-breakers.

### Row numbers, shading and settings

- Keep a narrow `#` column at the far left, pinned with the member cell. It gives the
  one-based position within the current filtered and sorted results. Number before
  pagination. Tied projects receive consecutive positions in stable order. Expanded
  details do not count as separate projects.
- By default, give even positions a faint blue-grey background across the whole row.
  Use the same position for numbering and shading so the pattern continues across page
  breaks. The hover and keyboard focus highlight takes precedence.
- The upper-right 詳細設定 button opens 表示 and 優先順. Keep 文字のみ
  accessible beside it. Under 表示, toggle 行の背景色を交互に表示 and グループロゴ
  independently. These switches take effect immediately and preserve the current
  order and page. Changing 表示件数 returns to page 1. Sort changes in the settings
  panel take effect on 適用. Keep the three quick sort arrows in the table header.
- Place a light/dark theme switch beside 詳細設定. Apply it to the page and table,
  retain the choice when switching agencies and reset it on refresh.
- When five projects are shown per page, page 2 starts at shaded position 6.
  Expanding position 6 leaves the next project unshaded at position 7.

## Member cell and disclosure

- Use the pinned member cell as the row header. Start at about 250 px wide and 68 px high.
  Show the member first in bold 17 px type, followed by the group in 13 px type.
  Allow wrapping between member names and between groups. Keep every name visible.
- Only the external-link icon opens the CAMPFIRE page. Place it before the group name,
  with spacing between them, and include the event and year in its accessible link name.
- Give 内訳 its own rightmost column with a button about 44 px wide, outside the member link.
  Label the column once with 内訳 in the table header. Use a down chevron while
  collapsed and an up chevron while expanded. Keep the control aligned across rows.
  Use an accessible name such as あいすの内訳を開く, aria-expanded and aria-controls.
  Keep focus on the button. Skip the rotation animation when reduced motion is requested.
  Opening details never navigates to CAMPFIRE or changes row positions.
- Show the group logo by default on a plain surface. Retain every group name,
  including collaborations. Allow about 270 px by 72 px with the logo.
  A missing logo leaves a clean text cell. The group-to-file mapping is an
  implementation decision.
- Display settings let the user hide or show the group logo. 文字のみ hides it.
- The user decided to remove the project-header photo watermark because using
  CAMPFIRE images could require contacting rights holders or the platform.
  Do not scrape, store, load or display project photos as member-cell backgrounds,
  and do not offer a background-photo setting. This supersedes the earlier
  default watermark and optional clean view shown in the prototype.
- Leave portraits optional for a later design. No portrait scraping or blank photo slots.

## Funding, final goal and period

Place funding immediately after the member cell and 最終目標額 at the far right of the table.
Right-align the bold total on the first line and a single compact line in smaller, lighter
type directly below it, for example `平均 28,377円 / 194人`. Use CAMPFIRE's reported total
and supporters. Sort by the unrounded average. Display — for an undefined average.

- Match the two header rows to the values below. Use 総支援額 on top and
  平均 / 人数 below, each with its own sort arrow. Only the arrow beside each label is a
  keyboard-accessible sort control. Use paired outline triangles at rest and a single filled
  triangle for the active direction, following the [League details](https://universallyleo.github.io/heroinesLeague/details/)
  pattern. Each cycles through descending, ascending and snapshot order. Highlight the active value.
- 詳細設定 offers 優先順 for ordered tie-breaks. Give each key its own direction and show
  priority numbers. For example, 三木零 and のもあちゃちゃ each have 89 supporters.
  With 人数 first, sorting 平均 ascending puts のもあちゃちゃ first within that tie.

### Final goal and duration

- Place **最終目標額** at the far right for now. A possible future layout puts it
  under the total funding amount, above the average. Show the organizer’s
  final goal from `finalGoalYen` as a right-aligned, sortable yen amount. Label its
  meaning as プロジェクト本文に記載された最終目標額. Keep unknown values last in
  either direction and display — with an accessible indication that the goal is unknown.
- Apply the [organizer’s goal rule](2026-12-25-spec-project_data_architecture.md#what-counts-as-the-final-goal).
  For [白空こあい](https://camp-fire.jp/projects/977796/view) the cell reads
  **8,600,000円**. Ignore the platform’s 100% goal. The table never needs to fetch
  or inspect the list of unlocks to show, sort or compare the final amount.
- Below the final goal, show the signed difference between total funding and the
  goal. Show — when the goal is unknown. Then show reported total funding divided by the final goal
  as a color-coded achievement percentage. Leave it absent if the goal is missing or zero.
  In the PC heading, place separate 差額 and 達成率 sort arrows on the second line,
  with 差額 to the left. Sort 差額 by total funding minus the final goal and keep
  unknown goals last in either direction.
  Use the six bands `<75%`, `75–<110%`, `110–<140%`, `140–<190%`,
  `190–250%` and `>250%`, using `#ffffb2`, `#fed976`, `#feb24c`, `#fd8d3c`,
  `#f03b20` and `#bd0026`, respectively.
- Show signed goal differences in red for positive values and green for negative
  values. Let the user swap those colors in settings. Show examples alongside the
  settings and remember the choice in browser storage. Show the reward difference
  without color or a plus sign.
- Distinguish non-birthday event types with restrained colors adapted to each theme.
- Configure funding, reward-price and goal-achievement colors independently for each
  agency. MAD’S iNK uses funding thresholds of ¥1.6m, ¥3m and ¥10m and achievement
  thresholds of 100%, 140% and 250%, with each boundary starting the higher band.
  Its reward palette currently matches HEROINES while remaining separately configurable.
- Place クラファ期間 immediately before the reward comparison. Keep the start and end dates and elapsed day count there.
  Sort by elapsed calendar days using the existing UTC day calculation.

## Reward comparison

Use the shared heading リターン単価別. Keep the metric selector, 並べ替え
and 表示列 in this header. For 支援数 and 金額 show one value per price. In the second
header row label the prices 3千, 6千, 1万, 2万, 3万, 5万, 10万, 30万 as applicable.
Omit 円 from individual price headings, including during sorting. Include the
currency in the accessible label. For ratios use one full-width comparison cell per project.

### Which prices appear

- Start with every price offered by at least one matching project, in numeric order.
  Compute this **after applying all project filters and before pagination**.
  Draft changes, sorting and changing pages leave the available prices alone.
  An offer with zero support still counts. Match by exact yen value, regardless of source order.
- With everything selected, the current snapshots each have eight prices.

| Agency             | Prices in ascending order                  |
| ------------------ | ------------------------------------------ |
| heroines/imaginate | 3千, 6千, 1万, 2万, 3万, 5万, 10万, 30万   |
| MAD’S iNK          | 3千, 6千, 1万, 3万, 10万, 15万, 20万, 30万 |

- In the 340-project heroines/imaginate snapshot, the ten projects offering 2万円
  or 3万円 are 卒業公演 or 生誕卒業公演. Filtering to 生誕祭 alone therefore removes
  both columns. Derive this from the offers so future event types work automatically.
- 表示列 opens checkboxes for the available prices, 適用 and すべて表示.
  Keep at least one visible when offers exist. Show the visible and available counts
  when some are hidden. Retain manual exclusions separately per agency for the session.
  If every available price would be hidden after filtering, restore those prices and
  announce it. With no matches, show the empty state and keep イベント accessible.
- Hiding prices affects only the comparison columns. Retain all projects, the full
  breakdown, subtotal, difference and ratio denominators. If a sorted price disappears,
  clear that sort, announce the change and return to snapshot order unless the user
  chose a new sort. Keep a valid active sort through filtering.

### Header and cells

Each project shows the per-price values on the first line and the corresponding
ratio distribution immediately below. The display selector has two choices:
支援数 with 支援数比, and 金額（千円） with 金額比. The sort controls separately
choose whether price arrows rank by the values or their ratios.

| Shared metric | Value per project at one exact price                                          |
| ------------- | ----------------------------------------------------------------------------- |
| 支援数        | Default. Sum the recorded counts for this price.                              |
| 金額（千円）  | Unit price times count, displayed in thousands of yen. Use exact yen in 内訳. |
| 支援数比（%） | The bar paired with 支援数: count divided by all reward counts.               |
| 金額比（%）   | The bar paired with 金額: amount divided by the full リターン合計.            |

#### Reward counts and supporters

- A reward's 支援数 is the number recorded for that reward, treated as a count of
  reward selections. It is not necessarily a count of distinct people. Show the
  value without 人 or 件 in the 内訳 table. Its headings remain 支援数 and 支援数比.
- 支援数比 divides that reward count by the sum of all reward counts for the
  project, including prices hidden from the table. It does not use the project's
  supporter count as its denominator.
- The overall supporter count is the separate project-level `rest` value, exposed
  as `totalpatrons`. It is displayed with 人 and is the denominator for 平均支援額.
  Do not assume it equals the sum of reward counts.
- Internal reward metric keys are `支援数` and `支援数比`, separate from
  the project-level supporter count. Previously saved preferences using the
  legacy keys `人数` and `人数比` must be migrated when read.

- Provide a question-mark control in the reward header for the percentage denominators,
  zero support and unavailable reward prices.
  Counts across rewards can include the same person more than once. Keep the reported
  supporter figure in the funding cell. Omit 延べ支援数 as a separate headline.
- In the 支援数 and 金額 views, show a light ／ for 設定なし with an accessible label and a literal 0 for 支援なし.
  For an undefined percentage, distinguish 算出不可 from a missing offer.
  Explain these symbols through the header control. Leave the row striping visible
  without heatmap fills.
- For 支援数 and 金額, show one 並べ替え control. Activating it animates arrows into
  place beside all available visible prices. Respect reduced motion. A selection closes
  the controls and leaves a single direction marker on the active price. Reopening and
  choosing the same price cycles descending, ascending, then snapshot order.
  Escape cancels and returns focus. Use accent text for the active price and values.
- Changing the metric keeps the selected price and direction and reranks using
  unrounded values. Missing or undefined values stay last in both directions.
  Use the shared tie-breaking and numbering rules.
- The separate 比較バー for comparing each value against the highest value was removed
  from the design and settings. The proportional distribution bar remains.
- On mobile include price, direction, リターン合計, 差額 and year in the sort picker.

### Ratio display

- Show the matching 支援数比 or 金額比 as one 100% stacked bar below the price values.
  Use the question-mark control to describe the denominator. In ascending price order,
  give each segment its exact proportional width and a consistent colour for its price.
  Label each segment where the text fits with its price and percentage, for example `1万 38.6%`.
- For a six-price bar, use `#a8cbdc` for the third-lowest price and its legend label.
- Show visible prices and percentages in a color-matched list below the bar,
  distributed evenly across its width with separators. Hide in-bar text when it
  cannot fit. Keep thin segments proportional. Never widen them for text.
  Include offered zeros as 0% in the list, omit absent prices and show 算出不可 for
  a zero denominator. Use the same fallback on phones. Provide a text alternative
  for the full distribution without requiring hover or relying on colour.
- Combine manually hidden prices into a final neutral 非表示分 segment labelled with
  their combined share. The displayed percentages keep the same denominators.
  内訳 still shows every price. 並べ替え chooses the value or ratio as the sort basis;
  on phones it also provides a price picker.

## Event menu

One イベント trigger opens a small panel for year ordering (newest or oldest),
開催年 and 種類. Each filter defaults to すべて. Allow either alone or both together
using AND. Share year and type state with the main filters. Apply the chosen event
criteria together, leaving unrelated draft edits untouched. Synchronize the event
fields of the draft after an explicit apply or clear. Display active criteria and
year direction in the heading. 条件をクリア clears the event criteria and any year
sort. Escape or dismissal discards menu edits. Applying returns to page 1.

## Reward total, difference and project breakdown

- Immediately after the reward comparison, right-align the bold リターン合計 on
  the first line and a smaller, lighter 差額 on the second. Match the left funding
  cell. Mirror the two lines in the header with independent sort arrows. Example
  for [あいす](https://camp-fire.jp/projects/806829/view) is **11,954,000円**
  over 差額 11,123円. Do not attach a disclosure to either amount.
- Calculate CAMPFIRE 総支援額 minus the sum of all reward prices times their counts.
  Additional support can contribute to this difference. Avoid treating it as a verified
  tip amount. Omit the leading plus everywhere. Preserve zero and the minus sign
  for negative values. Three current heroines/imaginate
  records have negative differences and warrant separate source checks.
- Open 内訳 with the rightmost button and align the expanded breakdown to the right. Lead with
  総支援額, リターン合計 and 差額. For [白空こあい](https://camp-fire.jp/projects/977796/view)
  these are 10,774,035円, 10,733,000円 and 41,035円. Show each price, count,
  subtotal and both shares, including hidden prices. Emphasize an active price.
  Allow several rows to stay expanded as sorting changes. Keep each disclosure
  associated with its original agency and project.
- The [current scraper](../../scrape_data/scraper.py) already sums counts by price,
  so the bundled price/count pairs alone cannot establish item identity. Review
  same-price listings against the source before deciding whether to split them. Keep unresolved cases in the review
  queue and avoid speculative item labels or automatic duplicate markers in the catalogue.
- For additional allocations of one benefit, combine the counts once and display one
  line. The two 30万円 listings on 白空こあい's page represent 7 + 11 = 18.
  Ignore repeated copies of a single source listing. Only confirmed distinct rewards
  at one price are eligible for separate named lines inside 内訳. Keep their
  combined value in the grid. Until reviewed item data is available, show only
  the verified price aggregate. Item-level storage is outside the milestone database scope.
- Corrected reference case for [あいす](https://camp-fire.jp/projects/806829/view).
  CAMPFIRE shows 12 + 0 at 10万円 and 3 + 10 at 30万円. Show 12 and 13 at the
  respective prices. The reported funding stays at 11,965,123円.

### Milestones inside 内訳

Render the funding comparison and reward rows immediately from the agency snapshot.
Add a section titled 目標と達成内容 only for a project with a published milestone list.
Use one line per threshold and unlock, with the amount in yen and the organizer’s
description alongside it. Allow long descriptions to wrap. Preserve distinct unlocks
at the same amount. Omit the repeated explanation of how excess funding will be used.
Keep the list inside the expanded panel on desktop and mobile.

Follow the [static detail loading contract](2026-12-25-spec-project_data_architecture.md#browser-behaviour).
Show 目標を読み込んでいます… while loading. On failure, show
目標を読み込めませんでした。 and 再試行 beside the affected section.
A retry leaves funding, rewards, the active sort and other open rows intact.
A project without a published list still supports 内訳.

## Phone interaction

The [mobile catalogue specification](2026-12-26-spec-mobile_catalogue.md) defines
the approved layouts and interactions below 960 px. Default to ランキング一覧.
詳細設定 also offers PC表示 with a warning before forcing
the desktop table. Keep one active presentation and reuse the same filtered,
sorted page across layout changes.

- Put クラファ記録 and the selected agency's Japan content date above the full-width 事務所
  selector. Keep the agency in the document title. Retain both heroines/imaginate source links,
  the agency-specific footer links and the separate サイト更新 date in the footer.
- Keep a compact result count, sort picker and 絞り込み button visible during vertical scrolling.
  Default to 掲載順. Offer the desktop sort keys in both directions, including the goal and
  per-price measures. Show applied
  filters under the toolbar. Keep the first complete project visible without scrolling.
- Preserve full yen amounts, wrap long names and use an em dash for an undefined
  average or missing goal. The ranking list keeps duration and achievement visible.
  Its subcard adds event information, dates, the proportional bar and reward details.
- Expand individual projects with the chevron or the current page with 全て開く.
  Only the external-link icon opens the CAMPFIRE project.
  Give each action at least 44 px of height. Announce expansion and retain keyboard focus.
- Open 絞り込み in a bottom sheet. Show member, event year and event type first, then numeric minimum
  and maximum in yen with a 1,000円 increment. Convert to the existing thousands-of-yen
  filter units. Keep group checkboxes in a disclosure with counts, select all and clear all.
  Restrict member choices to selected groups. Keep the action row visible above the keyboard.
- Closing the sheet or pressing Escape preserves the draft, leaves results unchanged and
  restores focus. Applying valid filters or resetting goes to page 1 and preserves sort and
  page size. Offer 条件をリセット on zero results. Keep the current page size options,
  default 20, and 前へ / 次へ controls at the end of the list.
- Preserve independent per-agency session settings and current Japanese loading, retry,
  empty and error states. Refresh starts over.

## Deferred analysis

Weighted ranking is optional and lowest priority. The earlier prototype includes
an experiment. The initial comparison uses direct sorts and ordered tie-breakers.
Also defer 指定額以上を合算. All initial reward columns represent exact prices.

## Checks before implementation sign-off

- Compare snapshot order, valid and invalid filters, filter reset, page sizes and
  agency restoration with the existing behaviour. Test a draft member change followed
  by applying an event filter. The draft member change must remain unapplied.
- Verify that 生誕祭 removes 2万 and 3万 in the current heroines/imaginate data.
  Check that paging preserves the set of prices. Hide a sorted price and confirm
  the announced fallback. An offered zero and an absent reward must sort differently.
- For 百宮みも (988646), verify 5,505,130円 reported, 5,476,000円 from rewards
  and 差額 29,130円. The 1万 支援数比 is 136 / 201, while 平均 uses the reported
  194 supporters. Hiding a column must leave both denominators unchanged.
- Test narrow segments, offered zeros, a zero denominator, long unlock text,
  a missing goal, negative differences and failure to load a milestone file.
  Confirm that sorting with multiple open rows preserves their identities and
  that activating 内訳 never opens an external page.

Verify at 320, 390, 768, 1,000, 1,366 and 1,920 px widths, including long collaboration names,
eight-digit totals, keyboard navigation, large text and switching agencies with an unapplied draft.
Check the on-screen keyboard on iOS and Android, screen reader labels and focus return. Confirm
that no horizontal swipe is needed for the phone ranking list or its reward details. Compare result order,
counts and pagination across layouts using the same inputs.
