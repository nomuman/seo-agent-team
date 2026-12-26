# seo-agent-team

Claude Code で記事の調査、執筆、校正を分担します。原稿から根拠と修正理由をたどれます。公開は手動です。

[キッチンの見積もりを比べる例](examples/example-run.md)では、3万円安く見えた会社が、撤去費を含めると2万円高くなります。

## どちらの端末でも改善したのに、なぜ全体のクリック率が落ちた？

```sh
python3 scripts/ctr_mix.py --demo
```

架空の2区分でクリック率が10％から11％、1％から2％に上がりました。全体は9.1％から2.9％に下がっています。前週の表示回数の比率を固定すると今週は10.1％。各区分での改善が合計で1ポイントあり、表示の構成変化が7.2ポイント分を押し下げました。タイトルを変える前に、どの区分で表示が増えたかを確かめられます。

手元の2期間を比べるには、ヘッダーを含む次の形式で `python3 scripts/ctr_mix.py < counts.csv` を実行します。導入先では `.claude/skills/seo-agent-team/scripts/ctr_mix.py` にあります。

```csv
segment,old_clicks,old_impressions,new_clicks,new_impressions
A,90,900,11,100
B,1,100,18,900
```

期間の長さ、抽出条件、区分をそろえ、全体を重複なく覆う2〜200行を用意してください。区分は仮名で十分です。UTF-8で64KiB以内、件数は16桁以内の非負整数を使います。欠損や表示回数ゼロがあれば、行を削らず比較を保留します。表示は小数4桁で、丸めるとゼロになる微小な値は指数表記にします。判定には丸め前の値を使います。

**Try it offline.** Python 3.10+ with no extra packages. Pipe the CSV above into the script. Use two comparable periods and disjoint groups covering the same audience. The current rates are first weighted by previous impression shares, then by current shares. The two changes in percentage points add up to the observed shift before rounding. This is a descriptive comparison. It cannot establish why the audience changed or whether an edit helped.

### 「前週の比率を使う」という仮定も疑う

前週と今週、どちらの表示構成にそろえるかで結論が逆転する例です。

```sh
printf '%s\n' 'segment,old_clicks,old_impressions,new_clicks,new_impressions' 'A,0,80,4,40' 'B,2,20,0,60' | python3 scripts/ctr_mix.py
```

前週の比率では +6 ポイント、今週では −2 ポイント。構成を前週から今週へ直線的に75%動かすと、AとBが半々になり、改善分と悪化分が打ち消し合います。どの読者を対象にするか決めるまで、両方の数字を残します。時期や因果の推定には使えません。

**Which audience?** The example above changes sign when both periods use the current mix. The break-even percentage describes a blend of impression shares, not elapsed time. A stable direction only covers mixtures between these two endpoints.

## 1本試す

Python 3.10 以上を使います。`../my-site` を記事を書くプロジェクトの場所に置き換え、このリポジトリで実行します。

```sh
python3 install.py ../my-site --check
python3 install.py ../my-site
```

1行目で15ファイルの一覧を確認し、2行目で `.claude/` に配置します。
`Different` は手元と配布版の内容が違うファイル、`Missing` は一部しか導入されていないときに足りないファイルです。どちらも上書きせずに止まります。

導入に失敗すると、今回作成したファイルのうち配布版と一致するものを取り除きます。書きかけや編集中のファイルは残ります。表示されたファイルを確認して退避し、`--check` で `Ready to install` が出たら再実行できます。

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

取り外しには `--remove` と最後まで入力します。削除対象は導入した15ファイルです。記事、サイト情報、他のエージェントは残ります。変更を加えたファイルがあれば、差分を控えてから扱いを決めてください。
取り外しが途中で止まると、削除済みのファイルを復元します。復元できなかったファイルは名前を表示します。`--check` で状態を確かめてください。

導入と取り外しのテストは `python3 -m unittest discover -s tests -v` で実行できます。

[MIT License](LICENSE)
