# seo-agent-team

Claude Code で SEO 記事の調査、構成、執筆、レビューを分担するための、7つのエージェント定義とスキルです。記事ごとに下書きとレビューをファイルで渡し、合格した記事には公開前チェックリストを付けます。CMS への投稿は人が行います。

[架空の工務店の例](examples/example-run.md) では、費用相場の出典と内部リンクが欠けていた記事を差し戻し、見積もりの根拠を補ってから再レビューする流れを追えます。

## 既存プロジェクトに導入する

このリポジトリのルートで実行します。Python 3.10 以上を使い、`../my-site` は記事を作るプロジェクトのディレクトリに置き換えます。

```sh
python3 install.py ../my-site --check
python3 install.py ../my-site
```

`--check` は導入予定の14ファイルを相対パスで表示します。書き込みは行いません。内容が異なるファイル（`Different`）や不足しているファイル（`Missing`）がある場合は一覧を確認し、手元のファイルと配布版を比較してください。

| 配置先 | 内容 |
|---|---|
| `.claude/agents/` | [7つの役割](agents) |
| `.claude/skills/seo-agent-team/` | [SKILL.md](SKILL.md)、導入記録、ライセンス |
| `.claude/skills/seo-agent-team/templates/` | [サイト情報](templates/site-profile.md)、[記事設計](templates/article-brief.md)、[週次レポート](templates/weekly-report.md) |
| `.claude/skills/seo-agent-team/docs/` | [工程と成果物の対応表](docs/architecture.md) |

## 1記事を試す

導入先のプロジェクトに `site-profile.md` を作り、[サイト情報のひな形](templates/site-profile.md) を参考に、想定読者、扱う商品、利用できる一次資料を書きます。顧客名や個人の連絡先は削り、公開許可のある事例だけを使ってください。

導入先で Claude Code を開き、次のように依頼します。

```text
/seo-agent-team site-profile.md を使って「キッチン リフォーム 費用」の記事を1本作ってください。見積もりの実例が足りない場合は、必要な項目を一覧にして止めてください。
```

| 担当 | 確認するファイル |
|---|---|
| `seo-keyword` | `output/keywords/keyword-map.md` で対象と優先順位を決めます。 |
| `seo-research` | `output/research/` に参照したページと調査時点を記録します。 |
| `seo-architect` | `output/briefs/` に構成、必要な資料、内部リンクをまとめます。 |
| `seo-writer` | `output/articles/` に記事を書きます。 |
| `seo-reviewer` | `output/reviews/` に採点理由、修正点、再審査の結果を残します。 |
| `seo-publisher` | `output/publish/` にタイトル、説明文、構造化データ案と確認事項をまとめます。 |
| `seo-tracker` | 公開後のデータを渡した場合に `output/reports/` に変化と改善候補をまとめます。 |

## 公開前に確認すること

[レビュー基準](agents/seo-reviewer.md) は合計80点以上、検索意図が25点中15点以上、信頼性が20点中12点以上です。根拠のない数値や他記事からの流用があれば得点にかかわらず差し戻します。2回の書き直し後も基準に届かなければ保留です。一次資料が不足している場合は提供を待ちます。

点数は編集作業の目安です。公開前に出典、引用の範囲、事例の掲載許可を確認します。検索順位と流入の推移は、提供された Search Console などのデータを使います。

## テストと取り外し

```sh
python3 -m unittest discover -s tests -v
python3 install.py ../my-site --remove --check
python3 install.py ../my-site --remove
```

`--remove --check` で削除対象だけを確認できます。`--remove` は導入時と同じ版で実行してください。導入ファイルに変更がある場合は削除を止めます。記事、サイト情報、他のエージェントは残ります。

[MIT License](LICENSE)
