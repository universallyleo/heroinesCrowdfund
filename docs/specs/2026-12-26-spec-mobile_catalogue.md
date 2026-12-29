# Mobile catalogue display modes

**Status** `spec` · **Feature** `mobile_catalogue`

Created and finalized 2026-12-26 in Japan. Implementation and validation are pending.

This is the approved mobile implementation target for the
[responsive catalogue](2026-12-24-spec-responsive_catalogue.md#phone-interaction).
It defines the phone layouts and takes precedence over earlier mobile previews.
Use the desktop table at widths of 960 px and above. On smaller screens start with
ランキング一覧. The project-card option is currently withdrawn because its layout
needs redesign. The ranking view fits without horizontal scrolling.

## Ranking list (B, default)

Keep rank, optional logo, member and group at left. Place the external-link icon
below the member name, before the group name, as on PC. Only the icon opens the
project page. Place a small chevron below the rank. It points right when folded and
rotates down when expanded. The rank and chevron form one touch target. Leave a little
space before the member information. Right-align three lines of figures beside the identity. Always
show funding and achievement together, without a display toggle. Start with the
subcards collapsed.

1. 総支援額 in the existing funding tier colour.
2. Average support, reported supporter count and campaign duration in smaller
   type, e.g. 平均 28,377円 / 194人 │ 18日間. Use a light divider before the duration.
3. 目標 and the full goal in yen, followed by 差, calculated as total funding
   minus the final goal. Show + for a positive difference and − for a negative difference.
   Use 目標 —　差 — for missing goals. Wrap between fields if necessary.

Put the result count, 並べ替え, 絞り込み and 全て開く in one sticky row. 全て開く
expands the current page, including every filtered project when 全件 is selected.
Switch to 全て閉じる when all projects on the page are open. Preserve individual
chevrons, the visible project and the expansion state on other pages.

In the mobile 絞り込み sheet, place 開催年 and イベント side by side. Then show the
グループ accordion and 表示するメンバー selector, followed by 除外するメンバー and its
exclusion list, then the funding range controls. Separate these four sections
with thin horizontal rules.

Start the subcard with event year and type.
Place a proportional reward bar between this line and the itemized rewards. Label
it 支援数比 by default or 金額比 when comparing amounts. Keep the desktop price
colours and match each segment to a small colour marker beside the price in the
breakdown. Label segments with price in yen and percentage only where they fit.
Keep narrow segments proportional and unlabelled. Include every offered price,
including zero counts, even if hidden in the other views. Use the following column order.

| 単価 | 支援数 | 支援数比 | 小計 | 金額比 |
| ---: | ---: | ---: | ---: | ---: |
| 10,000円 | 136 | 67.7% | 1,360,000円 | 24.8% |

This example is the 1万円 row for 百宮みも. Use the full reward list to calculate
each percentage. Show 算出不可 when the denominator is zero.
Follow the table with two rows for リターン合計 and 最終目標額. Align their labels,
amounts and differences in three columns. Put the achievement percentage below the
goal difference. Below those rows, use the same three columns for クラファ期間,
the start and end dates on separate lines, and the number of days. Separate these
rows from the milestone list.
Omit the repeated identity and duration in days. Only the external-link icon opens CAMPFIRE.

Keep reward comparisons in 並べ替え. Choose the price, count, amount or either
share, and direction. When sorted by a price, show the chosen measure and its
value on collapsed rows and highlight the corresponding item in open rows.
Distinguish 設定なし from zero. Sorting by 達成率 preserves the same three lines.

## Project cards (A, deferred for redesign)

Use a single column of projects separated by light rules. Keep the following positions
consistent so the eye can follow amounts down the page.

- Put rank, optional logo, member and group on the left. Put the external-link icon,
  event year and type, and the 内訳 chevron on the right. Only the external-link icon
  opens CAMPFIRE. Names wrap and remain selectable.
- Pair the tier-coloured 総支援額 with 平均 and the reported supporter count underneath.
  Put 最終目標額, the achievement percentage and duration opposite them. Keep full yen
  amounts and the desktop achievement colours. Show an em dash for unknown goals.
- Show the project's offered prices in ascending order, with the selected value and a
  smaller share under each price. In the current HEROINES snapshot 329 of 340 projects
  use the same six prices. Fit six across when legible and wrap longer sets to two
  lines of up to four. At narrow widths or large text, wrap earlier. Never move
  an unlabelled value into a different price's position.
- Use a single proportional colour bar below the values. Label only segments wide
  enough to fit the price in yen and percentage. Finish with リターン合計 and 差.
  Choose 支援数 or 支援金額 for the entire list. Identify thousand-yen units when
  compact amounts are shown. 表示列 affects the grid and bar, never the denominators.

Keep the first complete project visible on the initial phone screen.

## 詳細設定 → 表示形式

Offer a two-option toggle labelled スマホ用一覧 and PC用テーブル. Explain that the
PC table shows all columns with horizontal scrolling. Apply the chosen view to
the same results, preserving filters, sorting, page size, page and expanded projects.
Keep the display preference across agencies for the current session. Refresh restores
the automatic layout. Keep agency-specific data and conditions separate.

When PC用テーブル is selected on a phone, show this warning before switching.

> PC表示では横スクロールが必要です。画面の幅によっては、表示が崩れたり、一部の操作がしづらくなったりします。

Use PC表示に切り替える as the explicit action. Dismissing the sheet cancels the change.
Keep スマホ表示に戻す outside the horizontally scrolling table so it is always reachable.
It restores the mobile ranking view. The warning and return control apply only to forced PC mode.

In the phone's PC table, group logos default to off and can be enabled in 詳細設定.
Keep the row numbers fixed in a narrow, unpadded column. As the table scrolls
horizontally, progressively reduce the visible width of the frozen member column.
Hide its logo, external-link icon and group name while scrolling, leaving the member
name vertically displayed once the column has reached its compact width. Restore
the full member cell when the table returns to the left edge.

## Shared interaction

- Keep the agency, data date, theme and settings at the page top. Pin the filtered
  count, current order and 絞り込み while scrolling. Show removable applied conditions.
  Preserve the desktop agency label heroines/imaginate and the existing source links.
- Open sorting and filtering in separate bottom sheets. Keep the actions reachable
  above the keyboard. Support all desktop sort keys, including exact price, metric,
  share and direction. Reset a column to the configured priorities, or snapshot order
  when none exist. Explicit 掲載順 always restores snapshot order.
- Retain group multi-selection, dependent member choices, event year and type,
  and yen bounds. Closing keeps an unapplied draft. Apply or clear returns to page 1.
  Retain per-agency state, global rank across pages, 20 rows by default and 全件.
  The group disclosure uses the same expandable 兼任 member rows as PC.
  The member selector also uses the same show-only and removable exclusion list as PC.
- Expand 内訳 inline by project ID. Pair each count and subtotal with its share.
  Keep project notes when relevant and support published milestones when available.
  Use the existing [detail loading contract](2026-12-25-spec-project_data_architecture.md#browser-behaviour).
- Use the desktop data calculations. For 百宮みも the average uses 194 supporters,
  while the 1万円 count share is 136 / 201. The difference is 29,130円.

## Validation before implementation sign-off

Check the first 百宮みも row against the three lines above. Expand it and verify the
1万円 segment, matching price marker and example row. Switch to amount comparison
and verify the bar changes to 金額比. Check single and page-wide expansion,
including 全件, and confirm that returning to a page restores its open projects.
Verify group multi-selection, advanced priorities, footer attribution and milestone
retrieval against their respective specifications.

Compare finding a member, ranking by 1万円 share, and reading a project's funding
difference. Verify 320, 390, 768 and 959 px widths, transition to the table at 960 px,
both themes and agencies, long names, large text and touch targets of at least 44 px.
Preserve applied conditions, order, page and expanded projects across that transition.
Check that cancelling the PC warning leaves the layout unchanged and that the
return control works from the far right of the table.
