# Catalogue migration history

This is an archived snapshot of the former README. It records the migration and its
technical procedures. For current instructions and remaining work, use the
[README](../README.md) and [agent handover](agent_handover.md).

CAMPFIRE の終了済みプロジェクトを事務所別に閲覧する日本語の静的 SPA です。
`heroines/imaginate` と `MAD’S iNK` に対応しています。現在の公開版は事務所別 JSON を読み込み、
サーバーや実行時 API は使いません。

## ロードマップ

[カタログとデータテーブルの仕様](../docs/specs/2026-12-24-spec-responsive_catalogue.md)、
[モバイル表示の仕様](../docs/specs/2026-12-26-spec-mobile_catalogue.md)、
[データ構成の仕様](../docs/specs/2026-12-25-spec-project_data_architecture.md)と合わせて進捗を管理します。
詳細な表示・計算・例外処理は各仕様を参照してください。

**PC 版・モバイル版と D1 の連携は公開済みです。実機での操作確認と、本番の手動データ更新の確認が残っています。**
既存の複数事務所対応と手動更新フローは稼働中です。以下のチェックは今回の改修を対象とし、
試作画面の作成だけでは実装・統合を完了扱いにしません。
列見出しの絞り込みは公開済みです。
公開時の事務所別 JSON は HEROINES 353 件、MAD’S iNK 27 件です。
最新の 13 件の目標・マイルストーンは未収集で、確認済みの既存データは維持しています。
内訳は D1 と照合した静的ファイルを開いたときに読み込みます。

- **設計**は仕様が合意済みであることを示します。
- **実装**は対象のコンポーネントやデータ処理を作成し、その機能を検証したことを示します。
- **統合**は既存の画面・事務所別データ・更新フローへ接続し、アプリ全体で動作を検証したことを示します。
- 統合と本番公開は別に管理します。完了した段階だけをチェックします。

### 最近完了した作業

- [x] **公開** — 機能ブランチを main に統合し、[GitHub Pages に公開](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/52056927555)した。
      本番で両事務所の一覧と MAD’S iNK のマイルストーン読み込みを確認した。
- [x] **事務所別の色設定** — 総支援額、リターン単価、目標達成率の色を事務所ごとに設定できるようにした。
      MAD’S iNK の支援額は 160 万円・300 万円・1,000 万円、達成率は 100%・140%・250% で区分する。
- [x] **色設定を含む GitHub 検証** — テスト、Pages 用ビルド、D1 の読み取りと出力を
      [確認した](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/52055757931)。
      スマートフォン幅でのメンバー絞り込み、内訳、事務所切替後の設定復元も確認した。

- [x] **D1 の隔離された書き込み・復元検証** — GitHub Actions で一時 D1 を作り、本番のバックアップから
      2,892 行を復元した。確認済み目標の更新・再実行・静的出力を確認し、一時 D1 を削除した。
      [実行結果](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/52051648528)。
- [x] **画面幅の部分確認** — 320、390、768、959、960 px で表示と切替を確認した。
      両事務所の内訳、年フィルター、事務所切替時の並べ替え復元も確認した。実機での操作確認は残る。
- [x] **デプロイを伴わない GitHub 検証** — feature branch で Pages サブパスのビルドと D1 の読み取り専用出力・バックアップを確認した。
      旧版の復元、マイルストーンのみの更新はローカルの一時データで確認した。
      [実行結果](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/52050524940)。
- [x] **Pages サブパスの画面確認** — 両事務所の一覧と目標の読み込みをローカルの本番形式ビルドで確認した。
- [x] **main のデータを統合** — HEROINES の新しい 13 件と進捗を取り込み、
      既存の確認済み目標額と案件内容を照合した。新しい案件の目標は未確認として表示する。
- [x] **PC 版の未使用 CSS を整理** — 表示に使われていないセレクターを削除した。
- [x] **マイルストーン更新と復旧の実装** — マイルストーンだけの変更も更新日時と再ビルドの対象にし、
      更新前に D1 全体をバックアップする。ローカルで旧版を含む 2,921 行の復元と 365 件の出力を照合した。
      後に GitHub の一時 D1 でも復旧・更新を確認した。
- [x] **Pages ビルド時の D1 出力** — 一覧と版の対応表に基づき、D1 から静的内訳を生成する処理を追加した。
      ローカルのデータで 365 件を照合し、欠損・改変時に出力が失敗することを確認した。
      GitHub の機能ブランチでも読み取りと出力を確認した。
- [x] **確認済みマイルストーンの更新処理** — 手動スクレイプ時に事務所別の確認済みファイルがあれば、
      D1 に新しい版を保存して読み戻し、一致した版だけを一覧・内訳に反映する。
      未確認の抽出候補はこれまで通りレポートに残し、ドライランでは D1 を変更しない。
- [x] **マイルストーンの読み込み確認** — 両事務所の内訳で目標を表示し、未収集案件の表示、
      一時的なファイル欠損時のエラーと再試行をローカル画面で確認した。
- [x] **モバイル版 UI/UX の確認** — ランキング一覧、内訳、絞り込みとスマホ用・PC 用の表示切替を調整した。
      モバイル PC 表示では固定列をスクロールに合わせて縮め、メンバー名を縦表示する。
- [x] **モバイル表示の実装** — ランキング一覧、内訳の割合バー、一括開閉、表示形式と警告、
      並べ替え・絞り込みを接続した。両事務所と画面幅を含む受入確認は継続する。
- [x] **D1 への初回取り込みと出力照合** — 確認済み 2,892 行を `idol-crowdfund` に保存し、
      D1 から読み戻した全行と 365 件の静的ファイルをローカルの確認済みデータと照合した。
      [GitHub Actions の実行結果](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/51973203165)。
- [x] **移行対象の確定** — 保存済みの CAMPFIRE ページ 365 件と目標額・達成内容を照合した。
      百宮みもの末尾の用途説明を除き、空詩かれんの 2 件は最終段階に原文の注記を追加した。
      達成内容 2,893 件を同額ごとにまとめ、移行対象は 2,892 行。削除済みの 2 件は対象外。
- [x] **D1 接続確認** — [GitHub Actions](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/51955386169)
      から両方のキーで `idol-crowdfund` に接続し、読み取り用キーで空のテーブルを確認した。書き込みは後に一時 D1 で検証した。
- [x] **ローカル移行と静的出力** — 目標額 365 件を事務所別 JSON のコピーに反映した。
      同額の達成内容を原文順に ` + ` で結合し、SQLite に 2,892 行を保存して内訳用 JSON を 365 件出力した。
- [x] **PC 版 UI/UX の最終確認** — ユーザーの確認により、現在の PC 版の表示と操作を確定した。
- [x] **移行前のデータ照合** — 両事務所の 367 件をプロジェクト ID で照合した。取得済みの
      365 件は目標候補を円に換算した値が一覧用サンプルと一致し、初回抽出時のマイルストーン候補は計 2,894 件。
      元ページが削除された 2 件は未収集のままとする。
- [x] **2026-12-26 モバイル表示の設計確定** — 960 px 未満ではランキング一覧を標準とし、
      詳細設定から PC 用テーブルも選べる。プロジェクトカードはレイアウト再設計のため選択肢から外した。内訳の割合バーとページ単位の一括開閉を含め、
      [実装目標](../docs/specs/2026-12-26-spec-mobile_catalogue.md)を記録した。
- [x] **PC 版の UI 調整** — リターン表示と並べ替え、達成率ソート、詳細設定、ページ送り、
      固定列に合わせた横スクロールと外部リンクの操作を調整した。
- [x] **絞り込みを列見出しへ移動** — グループ・メンバーの絞り込みをメンバー列に、
      総支援額の範囲指定を総支援額列に移す。既存の絞り込み条件、適用・リセット、
      事務所別の状態保持とモバイル操作に対応した。

### 次の作業

- [ ] **本番の手動更新** — 次回の更新時に、一覧更新から確認済みマイルストーンの D1 保存・再公開まで確認する。
- [ ] **実機とアクセシビリティの確認** — スマートフォンのタッチ操作、キーボード、読み上げを確認する。
- [ ] **残りの操作確認** — 両事務所でページ送り、絞り込みや並べ替えの組み合わせ、表示切替と順位の維持を確認する。
- [ ] **未収集の目標** — 新しい HEROINES 13 件の目標・マイルストーンを収集して確認する。

### 1. 設計

- [x] **独自テーブルと一覧操作** — 列構成、並べ替え、絞り込み、ページ送り、事務所別の状態管理。
- [x] **メンバーセルと内訳** — グループロゴ、プロジェクトリンク、右端の内訳アイコン。
- [x] **支援額・最終目標額・期間** — 総額と平均・人数の集約、二段見出し、主催者が記載した最終目標。
- [x] **リターン比較** — 指標切替、単価列の表示管理、共通の並べ替え操作、割合の区分バー。
- [x] **リターン合計と内訳** — 合計と差額の二段表示、展開する明細、目標と達成内容。
- [x] **イベント操作** — 年による並べ替え、年・種類による絞り込みを一つのメニューに集約。
- [x] **表示設定と順位** — 行番号、交互の背景色、ロゴ表示、詳細設定、並べ替えの優先順。
- [x] **モバイル表示** — ランキング一覧、PC 表示への切替、操作パネルと内訳。プロジェクトカードは再設計待ち。

### 2. 実装

- [x] **独自テーブルの土台** — 並べ替え・ページ送りとイベント条件を持つ独立した Svelte コンポーネントを作成した。
      受け取る値と使用方法は [ProjectDataTable.md](../src/lib/ProjectDataTable.md) を参照する。
- [x] **メンバーセルと内訳** — ロゴ・リンクと右端の独立した内訳アイコンを実装した。
- [x] **支援額・最終目標額・期間のセル** — 表示と個別ソートを実装し、目標額がない場合は不明として表示する。
- [x] **リターン比較の基本表示** — 人数・金額・割合、単価列の選択と並べ替えを実装した。
- [x] **リターン合計と内訳の基本表示** — 合計・差額と明細の展開、マイルストーンを受け取るインターフェースを実装した。
- [x] **イベント操作の基本機能** — 年・種類の選択、適用・クリアと年順ソートを実装した。
- [x] **表示設定と順位の基本機能** — 行番号、背景色、ロゴの切替と優先順設定を実装した。
- [x] **列見出しの絞り込み** — グループ・メンバー・支援額を独立したパネルで適用・解除する。
- [x] **モバイル表示の基本実装** — ランキング一覧と内訳、表示形式、並べ替え・絞り込みパネルを接続した。
- [x] **モバイル版 UI/UX の仕上げ** — 一覧とモバイル PC 表示の調整を完了した。
- [x] **PC 版 UI/UX の仕上げ** — 一覧の表示と操作の最終確認を完了した。

### 3. プロジェクトへの統合・検証

- [x] **独自テーブルの接続** — `AgencyProjects` に組み込み、`@vincjo/datatables` を置き換えた。
- [ ] **一覧操作の受入確認** — 両事務所のフィルター、ページ送り、切替時の状態復元を幅広く検証する。
- [x] **メンバーセルの接続** — グループロゴとプロジェクトへのリンクを表示する。
- [ ] **メンバーセルの追加確認** — ロゴの欠損・長い名前・リンク操作を確認する。
- [x] **支援額・最終目標額・期間** — 確認済みの目標を実データで表示する。未確認の目標は不明として扱う。
- [ ] **リターン比較** — 実データで指標・単価列・並べ替えを接続し、絞り込みやページ変更との整合性を確認する。
- [x] **リターン合計と内訳の接続** — プロジェクト ID によるマイルストーンの読み込み、失敗表示と再試行を確認した。
- [ ] **内訳の追加確認** — 並べ替え中の展開状態を確認する。
- [ ] **イベント操作** — 既存フィルターと状態を共有し、未適用の他の条件を保ったまま操作できることを確認する。
- [ ] **表示設定と順位** — 一覧全体と事務所別セッションに接続し、ページをまたぐ順位・背景色と設定復元を確認する。
- [ ] **モバイル表示** — 960 px 前後と手動の表示切替で検索結果・順位・ページ・内訳の開閉状態を維持する。
      各画面幅、キーボード、読み上げ、タッチ操作で仕様の受入確認を行う。

独自テーブルを両事務所の一覧画面と既存フィルターに接続し、
`@vincjo/datatables` を除去して本番に反映しました。上記の追加確認は引き続き行います。
最終目標が未収集の段階でも一覧は動作し、内訳には既存 JSON から計算できる情報を表示できます。

### 4. 公開

- [x] 統合後のテスト、Svelte チェック、Pages 用ビルドを完了した。
- [x] 本番公開を行い、両事務所の一覧とマイルストーンを含む内訳の読み込みを確認した。

### データ構成の変更

[データ構成の仕様](../docs/specs/2026-12-25-spec-project_data_architecture.md)に基づく
別の作業項目です。D1 への初回保存と静的エクスポートの照合は完了しました。
手動更新フローと Pages ビルドへの接続は公開済みです。GitHub で Pages 用の読み取りと
一時 D1 に対する更新・復旧を確認しました。実際の手動更新フロー全体の確認は残っています。
確認済みの目標額を一覧 JSON に保存し、D1 と照合済みの静的ファイルを内訳に接続しています。
ローカル開発では初回取込時の静的ファイルを使います。Pages ビルドでは同梱ファイルを
D1 の確認済み出力に置き換えます。

```text
手動スクレイプ
  ├─ 一覧データ・最終目標額 → 事務所別 JSON → 一覧表示
  └─ マイルストーン → Cloudflare D1 → 静的 JSON に出力
                                         ↓
                            GitHub Pages の内訳で読み込み
```

#### 設計

- [x] 一覧用のデータと主催者の最終目標額を事務所別 JSON に保持する。
      マイルストーンはプロジェクト ID で紐づけて D1 に保存し、内訳を開いたときに静的ファイルから読み込む。
      CAMPFIRE の 100% 目標は使用しない。
- [x] 既存の GitHub Pages と手動更新を維持し、ブラウザーから D1 への直接接続は行わない。
- [x] [D1 スキーマ](../docs/specs/2026-12-26-spec-d1_milestones.md)を確定した。
      マイルストーンをプロジェクトごとに版管理し、公開する版を Git に記録する。

#### 実装

- [x] 独立したテーブルに、マイルストーンを受け取る任意の読み込みインターフェースと表示・再試行機能を用意した。
- [x] 新規取得ページから最終目標・マイルストーンの候補を抽出し、レビュー用 JSON に出力する。
      金額の単位は千円、達成内容はページの日本語を使用する。候補は自動公開しない。
- [x] 主催者の最終目標を収集・確認し、事務所別 JSON に `finalGoalYen` を保存する処理を作成した。
- [x] SQLite へのローカル移行、目標額入りの JSON コピー、プロジェクト別の静的 JSON 出力を実装した。
- [x] Cloudflare D1 にテーブルを作成し、GitHub Actions からの接続と読み取りを確認した。
- [x] 確認済みデータを D1 に取り込み、全行と 365 件の静的出力を照合した。
- [x] 内訳でプロジェクト別の静的 JSON を読み込む処理を作る。
- [x] 内訳を開いたときだけ詳細を取得し、事務所を切り替えても同じセッションでは取得結果と進行中の通信を共有する。失敗時は再試行できる。
- [x] 既存 367 プロジェクトのページを遡及取得し、取得できた 365 件から候補を収集する。
- [x] 取得できなかった 2 件は目標額を不明とし、マイルストーンの移行対象から外す。
- [x] 取得済み 365 件の候補をレビューし、[初回の移行対象](../docs/specs/2026-12-26-spec-d1_milestones.md#migration-and-acceptance-cases)を確定した。

#### プロジェクトへの統合・検証

- [x] 最終目標額を既存の処理からテーブルに渡し、不明な目標を不明として表示する。
- [x] 手動更新フローに確認済みマイルストーンの D1 更新処理を追加した。
- [x] 確認済みの最終目標を JSON に反映し、実データで表示した。
- [ ] 最終目標額と達成率の並べ替えを実データで確認する。
- [x] D1 と静的エクスポートを手動更新フロー・Pages ビルドに接続し、GitHub と公開ビルドで読み取りと出力を確認した。
- [x] プロジェクト ID で内訳と静的ファイルを結び、内訳を開いたときの読み込み・欠損・再試行をローカルで確認した。
- [x] マイルストーンのみの変更時の更新日時・再ビルド判定と D1 バックアップ・復旧を実装し、ローカルで検証した。
- [x] GitHub 上の一時 D1 で復元・更新・出力を確認した。
- [ ] 実際の手動更新ワークフローと本番公開の連携を確認する。
- [x] GitHub Pages のサブパスで両事務所の目標表示を確認した。
- [ ] 初回表示時の通信量を確認する。

#### 確認済みマイルストーンの更新

スクレイプの `candidate_milestones.json` は自動公開されない。原文を確認し、
`scrape_data/reviewed-milestones/<事務所ID>.json` を Git に保存してから手動更新を実行する。
ファイルには今回確認したプロジェクトを記載する。形式は次の通りで、金額は千円。

```json
{
  "schemaVersion": 1,
  "agencyId": "heroines",
  "projects": [{
    "projectId": "123456",
    "reviewed": true,
    "finalGoalThousandYen": 1000,
    "milestones": [
      { "amountThousandYen": 100, "unlock": "開催決定" },
      { "amountThousandYen": 1000, "unlock": "衣装制作" }
    ]
  }]
}
```

手動更新では登録済みプロジェクトとの一致と金額・順序を確認し、D1 の新しい版を読み戻してから
最終目標額、版の対応表、内訳ファイルと更新日時を同じコミットに反映する。
同じ内容を再実行しても更新しない。ファイルがない場合は通常のスクレイプだけを行う。
更新ワークフローは `main` の確認済みファイルを使用する。
Pages ビルドは読み取り専用キーで D1 から出力する。確認済みデータの更新前には D1 全体のバックアップを作成する。

#### D1 のバックアップと復旧

- 確認済みマイルストーンのファイルがある通常更新では、D1 を変更する前に全事務所・全バージョンを
  `d1-milestones-実行ID-試行番号` という GitHub Actions の成果物に保存する。失敗すると更新は止まる。
- 手動バックアップは Actions の **Back up or restore D1 milestones** を選び、`backup` で実行する。
  成果物の `d1-backup.json` にはデータと、その時点の Git コミットが入る。
- GitHub の成果物は最大 90 日で期限切れになる。必要なバックアップは期限前に Actions の実行画面から
  ダウンロードして保管する。[GitHub の案内](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)
- 復元は同じ Actions を `restore` で実行し、バックアップ元の実行 ID と成果物名を指定する。
  欠けた行を追加し、内容が異なる既存行は上書きせずエラーにする。破損した行が残る場合は、
  適切な空の D1 データベースを用意してテーブルを作り、接続先を変更してから復元する。
- 復元後、必要な公開時点の事務所別 JSON・metadata・版の対応表を同じ Git コミットから一緒に戻し、
  現在の `main` を対象に Pages ビルドを実行する。確認済みの D1 版が不足するとビルドは失敗する。
  ローカルバックアップには `.milestones.json` が含まれる。D1 の復元だけではサイトは再公開されない。
- Cloudflare の [Time Travel](https://developers.cloudflare.com/d1/reference/time-travel/) も利用できる。
  Free プランの復旧期間は 7 日。戻す前に現在の状態と復元対象を確認する。

これらの Actions は main に反映済み。一時 D1 を用いた GitHub 上の復旧演習も完了した。

#### ローカル移行と静的出力

[移行スクリプト](../scrape_data/migrate_milestones.py)は Python 標準ライブラリだけで動作する。
未確認の候補を含むローカル確認用で、既存の事務所別 JSON・Cloudflare・公開サイトは変更しない。

```sh
# 両事務所の過去データを移行し、内訳を出力
python scrape_data/migrate_milestones.py

# 新しいスクレイプ結果を追加（同じフォルダーの candidate_database.json と candidate_milestones.json を使用）
python scrape_data/migrate_milestones.py --stage <スクレイプ出力先>

# 保存済みの版を使い、内訳だけを再出力
python scrape_data/migrate_milestones.py --export-only
```

出力先は Git 管理外の `scrape_data/milestone-local/`。変更する場合は各コマンドに
`--output-dir <出力先>` を指定する。

- `milestones.sqlite` — [テーブル定義](../scrape_data/milestones.sql)に従い、金額を千円単位で保存する。
- `<事務所ID>/projects.json` — 各プロジェクトに `finalGoalYen`（円、不明は `null`）を追加したコピー。
- `<事務所ID>/milestone-revisions.json` — 出力対象のプロジェクト ID と版の対応表。
- `details/<事務所ID>/<プロジェクトID>.<版>.json` — 内訳用の静的ファイル。旧版も残るため、対応表の版を使う。

取得失敗や未解決の警告はプロジェクト ID とともに表示し、その候補をスキップする。
保存した版と内容が一致しない場合はエラーで停止する。

**遡及収集データの保存先:**

- [HEROINES 候補](../scrape_data/milestone-research/heroines.json) と
  [MAD’S iNK 候補](../scrape_data/milestone-research/madsink.json) は、プロジェクト ID・URL、
  目標候補、各マイルストーン、元の見出しや金額行、警告を保持する。金額は千円単位。
- [確認済み修正](../scrape_data/milestone-research/reviewed-corrections.json) は、原文とユーザーが確認した修正を記録する。
  [要確認一覧](../scrape_data/milestone-research/review-needed.md) には未解決の項目とリンクを記載する。
- [旧・一覧表示用の目標額サンプル](../src/lib/data/goal-samples/) は、候補から作成した事務所別の
  `projectId → 金額（円）` マップ。現在の画面では使わない。
- [プロジェクト注記](../src/lib/data/project-notes/heroines.json) は、ユーザー確認済みの開催中止理由を
  プロジェクト ID ごとに別保存し、対象の内訳に表示する。

`python scrape_data/backfill_milestones.py` は取得済みの候補を保持し、未取得分を再試行する。
一時 HTML キャッシュが残っていれば `--reparse` で再抽出でき、
`python scrape_data/build_goal_samples.py` で表示サンプルと要確認一覧を再生成する。
元の事務所別 JSON と更新日時は変更しない。取得できなかった
[はまちひよ](https://camp-fire.jp/projects/979262/view) と
[小鈴もゆ](https://camp-fire.jp/projects/956389/view) のページは利用できないため未解決とする。

通常スクレイプの `candidate_milestones.json` も新規プロジェクトの確認用候補であり、
GitHub Actions のレポートから取得できる。確認済み候補を保存すると、次回の手動更新で
D1 と一覧・内訳に反映できる。

加重ランキングと「指定額以上を合算」は初回実装の対象外です。
仕様の [Deferred analysis](../docs/specs/2026-12-24-spec-responsive_catalogue.md#deferred-analysis) に従い、後から検討します。

## 開発・検証

```sh
bun install
bun run dev
bun test
bun run check
bun run build
python -m unittest discover -s scrape_data -p 'test_*.py' -v
```

Python の依存関係は `requests` と `beautifulsoup4` です。
GitHub Pages のサブパスを検証するときは `BASE_PATH=/heroinesCrowdfund` を設定してビルドします。

## データの更新

### Updating the project list

1. Open the repository on GitHub and select **Actions**.
2. On the left, select **Update scraped crowdfunding data**.
3. Select **Run workflow**. Leave the branch as **main** and choose the agency under **更新する事務所**.
   Choose **heroines** for heroines/imaginate or **madsink** for MAD’S iNK.
4. Leave **dry_run** and **full_scan** unchecked for a normal update, then select **Run workflow**.
5. Open the new run and wait for it to finish. A green check means it finished. Open its summary and read any warnings.
   If it failed or reports missing projects, share the run link with the project agent for review.
6. When project information changes, the site updates automatically. Check the site after the update finishes.

To check first without publishing, tick **dry_run**. Once the report looks right, run it again with **dry_run** unchecked.
Use **full_scan** only when you want to search all listing pages. Repeat the process separately for the other agency.

### Adding new goals and milestones to D1

1. After updating the project list, tell the project agent which run you used. Ask it to review the new projects'
   goals and milestones. The collected details are in the run's **scrape-report** download.
2. Answer any questions the agent raises about uncertain information. Unknown MAD’S iNK members also need review.
3. Ask the agent to save the confirmed details to the repository's **main** branch, then run
   **Update scraped crowdfunding data** again for the same agency with **dry_run** unchecked.
4. Open the new run and check for a green check and any warnings. The run saves the confirmed details to D1
   and updates the site when needed. Open a project's **内訳** on the site to check the result.

The first run updates the project list and collects possible milestone details. It does not add those new
details to D1 until they have been reviewed and the second run has been completed.

GitHub Actions の **Update scraped crowdfunding data** で `agency` を選択します。
`dry_run` は候補ファイルとレポートの作成のみ、`full_scan` は全掲載ページの探索です。
保存済みプロジェクトの詳細ページは再取得しません。

ローカルでの確認：

```sh
python scrape_data/scraper.py --agency madsink --output-dir /path/to/stage
python scrape_data/apply_update.py --agency madsink --output-dir /path/to/stage
```

前者はステージ作成のみ、後者は選択事務所のファイル適用とバックアップのみです。
Git 操作は `--publish` を指定した場合に限り、変更のない `main` チェックアウトから実行します。
レコードが変わると事務所のデータ更新日時も変わります。確認のみ・進捗のみの更新では変わりません。
ページ下部の「サイト更新」はビルド日時です。時刻は日本時間で表示します。

一部の掲載元・プロジェクトで取得に失敗しても、有効な結果は適用できます。
GitHub の警告・サマリー・レポートで未取得分を確認してください。全処理失敗時は適用しません。

## MAD’S iNK の所属情報

CAMPFIRE がグループを記載しないため、[Jpop Wiki](https://jpop.fandom.com/wiki/MAD%27S_iNK) を参照した
`scrape_data/madsink_members.json` の確認済み対応表を使います。
ユーザー指定により、過去のイベントも **最新の所属** を表示します。形式は既存データと同じ
`メイングループ/コラボグループ` です。`ちちゃめど`・`まっずぷりんす` はコラボグループです。
不明なメンバー・別名は推測せず確認してください。対応表の変更は、次回の有効なステージで保存済み
レコードにも反映されます。対応表だけ変更しても公開データは変わりません。

## 事務所の追加・復旧

`src/lib/data/agencies.json` に登録し、独立した空の JSON 配列、`updatedAt: null` のメタデータ、
掲載元ごとの `checkpointUrl: null` と空の `pending` を持つ進捗ファイルを用意します。
`update-data.yml` の選択肢も更新します。HTML・タイトル・イベント年の互換性を確認し、必要なら
既知の scraper ID に対応するパーサーを追加してください。欠けたファイルを heroines のデータで代用しません。

復旧時は `src/lib/data/old/<agency>/` の同一バックアップ名の JSON と `.metadata.json` を一緒に戻し、
コミットしてビルドします。必要なら同時点の進捗を Git から戻すか全探索で確認してください。
push 後にデプロイが失敗した場合は、データコミットを含む現在の `main` で **Build on change to src** を
再実行します。`checkout-ref` も指定できますが、公開時点で `main` と一致しない古いビルドは拒否します。
再スクレイピングで新規データが見つかることを復旧条件にしないでください。

詳細は [AGENTS.md](../AGENTS.md) と
[複数事務所の仕様](../docs/specs/2026-09-10-implemented-multiple_agency.md) を参照してください。
