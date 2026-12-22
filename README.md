# seo-agent-team

Claude Code で記事の調査、執筆、校正を分担します。原稿から根拠と修正理由をたどれます。公開は手動です。

[キッチンの見積もりを比べる例](examples/example-run.md)では、3万円安く見えた会社が、撤去費を含めると2万円高くなります。

## 1本試す

Python 3.10 以上を使います。`../my-site` を記事を書くプロジェクトの場所に置き換え、このリポジトリで実行します。

```sh
python3 install.py ../my-site --check
python3 install.py ../my-site
```

1行目で14ファイルの一覧を確認し、2行目で `.claude/` に配置します。
`Different` は手元と配布版の内容が違うファイル、`Missing` は一部しか導入されていないときに足りないファイルです。どちらも上書きせずに止まります。

導入先で Claude Code を開き、読者の疑問と使える資料を渡します。

```text
/seo-agent-team キッチンの見積もりを2社から取った人に向けて、合計金額を比べるときの注意点を1本書いてください。掲載してよい資料は estimates.md です。条件がそろわなければ、比較に足りない項目を教えてください。
```

`estimates.md` は手元の資料に置き換えてください。氏名、住所、連絡先は事前に取り除きます。何度も使う情報は [site-profile.md](templates/site-profile.md) にまとめられます。

<details>
<summary>出力先とレビュー基準</summary>

| 確認したいこと | 導入先で開く場所 |
|---|---|
| 原稿がない。何の資料が必要か | `output/briefs/` |
| どの資料を根拠にしたか | `output/research/` |
| 本文と、修正を求められた箇所 | `output/articles/` と `output/reviews/` |
| 合格した原稿のタイトル・説明文・人が確認する項目 | `output/publish/` |

[レビュー基準](agents/seo-reviewer.md)は合計80点以上、検索意図15/25点以上、信頼性12/20点以上。根拠のない数字や流用など重大な指摘があれば得点にかかわらず差し戻します。書き直しは2回まで。公開前には出典と掲載許可を確認してください。

テーマの選定や、提供した週次データの集計だけを頼むこともできます。[役割ごとの出力先](docs/architecture.md)と[依頼の分け方](SKILL.md)を参照してください。

</details>

## 更新・取り外し

導入時と同じ版で実行します。更新するときは旧版で取り外した後、新しい版で導入します。

```sh
python3 install.py ../my-site --remove --check
python3 install.py ../my-site --remove
```

取り外しには `--remove` と最後まで入力します。削除対象は導入した14ファイルです。記事、サイト情報、他のエージェントは残ります。変更を加えたファイルがあれば、差分を控えてから扱いを決めてください。
取り外しが途中で止まると、削除済みのファイルを復元します。復元できなかったファイルは名前を表示します。`--check` で状態を確かめてください。

導入と取り外しのテストは `python3 -m unittest discover -s tests -v` で実行できます。

[MIT License](LICENSE)
