# seo-agent-team

> A team of 7 role-specialized AI agents that research, write, review, and prepare SEO articles in parallel — orchestrated for Claude Code.

SEO記事の制作工程（リサーチ／キーワード／設計／ライター／チェック／公開／追跡）を、役割を決めた7つの専門エージェントに割り当て、オーケストレータが依存関係に沿って並列実行する仕組みです。Instagramで話題になった「SEO会社をAIエージェントチームに置き換える」構成を、Claude Code のサブエージェント形式で実際に使える形に実装しました。

## 7つの役割

| # | エージェント | 役割 | 成果物 |
|---|---|---|---|
| 1 | `seo-research` | 競合・SERP調査。上位記事の構成、検索意図、不足トピックの抽出 | リサーチレポート |
| 2 | `seo-keyword` | キーワード選定。候補収集、意図分類、クラスタリング、優先順位づけ | キーワードマップ |
| 3 | `seo-architect` | 記事設計。タイトル案、見出し構成、内部リンク設計 | 記事ブリーフ |
| 4 | `seo-writer` | 執筆。ブリーフに沿った本文作成と、差し戻し時の書き直し | 記事本文 |
| 5 | `seo-reviewer` | チェック。意図一致・網羅性・E-E-A-T等を100点満点で採点し合否判定 | レビュー結果 |
| 6 | `seo-publisher` | 公開準備。メタ、slug、OGP、構造化データ、公開チェックリスト | 公開パッケージ |
| 7 | `seo-tracker` | 追跡。順位・流入の記録、落ちた記事のリライトブリーフ作成 | 週次レポート |

## 並列実行モデル

```
Phase 0  キーワード選定 ── キーワードマップ
              │
Phase 1  リサーチ ×N（クラスタ並列）
              │  ← 終わったクラスタから次へ流す（パイプライン）
Phase 2  設計 ×N（クラスタ並列）
              │
Phase 3  執筆 ×N（記事並列）→ チェック ×N（記事ごと）
              │        合格 → Phase 4 へ
              │        差し戻し → 書き直し（最大2回、それでも不合格なら保留）
Phase 4  公開準備 ×N → 公開パッケージ（公開操作は人間が最終確認）
              │
Phase 5  追跡（週次）→ リライトブリーフを Phase 2〜4 に再投入
```

詳しくは [docs/architecture.md](docs/architecture.md) を参照してください。

## 使い方

### 1. エージェントを配置する

`agents/` 配下の7ファイルを、使いたいプロジェクトの `.claude/agents/` にコピーします。

```bash
cp agents/*.md <your-project>/.claude/agents/
```

### 2. オーケストレータスキルを配置する

`SKILL.md` を、プロジェクトの `.claude/skills/seo-agent-team/SKILL.md` として置きます（Claude Code のスキル形式）。

```bash
mkdir -p <your-project>/.claude/skills/seo-agent-team
cp SKILL.md <your-project>/.claude/skills/seo-agent-team/
```

### 3. サイトプロファイルを書く

`templates/site-profile.md` をコピーして、対象サイトの情報（事業ゴール、読者、トーン、競合、提供できる一次情報）を記入します。これが全エージェント共通の前提になります。

### 4. 起動する

Claude Code で、サイトプロファイルとテーマ（またはキーワード群）を渡して依頼します。

```
seo-agent-team で、このサイトプロファイルをもとに
「キッチン リフォーム」のテーマで記事制作を回して
```

オーケストレータがフェーズごとに進捗と品質ゲートの結果を報告し、成果物はプロジェクト内の `output/` 配下に集約されます。具体的な流れは [examples/example-run.md](examples/example-run.md) に実行例があります。

## 構成

```
.
├── README.md
├── SKILL.md                  # オーケストレータスキル
├── agents/                   # 専門エージェント定義（Claude Code subagent形式）
│   ├── seo-research.md
│   ├── seo-keyword.md
│   ├── seo-architect.md
│   ├── seo-writer.md
│   ├── seo-reviewer.md
│   ├── seo-publisher.md
│   └── seo-tracker.md
├── templates/                # 入力・成果物のテンプレート
│   ├── site-profile.md
│   ├── article-brief.md
│   └── weekly-report.md
├── docs/
│   └── architecture.md       # 並列実行モデルの詳細
└── examples/
    └── example-run.md        # 架空サイトでの実行例
```

## 設計上の約束

- **品質ゲート**: レビュアーの合格（80点以上＋必須観点の足切り）を通らない記事は公開準備に進みません。書き直しは最大2回で、それでも通らなければ保留にして人間に報告します。
- **誇張しない**: 各エージェントには、根拠のない数値・誇大表現・他記事の流用を禁止するルールを明記しています。
- **スパム的手法は禁止**: 隠しテキスト、キーワード詰め込み、リンク購入など、検索エンジンのガイドラインに反する手法は推奨も実行もしません。

## 制限

- **順位を保証するものではありません。** 本リポジトリは記事制作の並列化と品質管理の仕組みであり、検索順位や流入の成果はサイトの状況・競合・コンテンツの質に依存します。
- **実データ接続は任意です。** 順位・流入の追跡（seo-tracker）は、人間が用意したデータファイル（Search Console のエクスポート等）を受け取る形が基本です。外部ツールと連携する場合は、利用する環境に合わせて接続してください。
- **公開前に人間の最終確認を推奨します。** 公開パッケージまでが自動化の範囲で、実際の公開操作と事実関係の最終責任は人間が担う設計です。特に一次情報（事例・数値）は、人間の提供と確認が前提です。

## ライセンス

MIT
