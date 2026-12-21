# どのファイルを開くか

例として、見積書を比べる記事の識別子を `kitchen-estimates` とする。同じ記事の調査、原稿、判定は同じ名前で探せる。
表の `<cluster-slug>` をこの識別子に置き換える。依頼と関係のある行だけを使う。

| 読みたいもの | ファイル | 担当 |
|---|---|---|
| テーマの候補と既存記事との重なり | `output/keywords/keyword-map.md` | seo-keyword |
| 参照先、確認日、どの主張を支えるか | `output/research/<cluster-slug>.md` | seo-research |
| 最初に答える疑問と不足資料 | `output/briefs/<cluster-slug>.md` | seo-architect |
| 読者に見せる原稿 | `output/articles/<cluster-slug>.md` | seo-writer |
| どの版に対する判定か、どこを直すか | `output/reviews/<cluster-slug>.md` | seo-reviewer |
| 合格後のページ情報と人が確認する点 | `output/publish/<cluster-slug>.md` | seo-publisher |
| 計測した週と比較対象 | `output/reports/weekly-<YYYY-MM-DD>.md` | seo-tracker |
| 変更を検討する箇所と理由 | `output/briefs/rewrite-<cluster-slug>.md` | seo-tracker |

## 作業を再開する

- 資料が届いたら、該当する設計メモに使える範囲を記録し、根拠がそろった箇所から書く。
- 差し戻し後は原稿と指摘を一緒に開く。レビューには対象の版、書き直した回数、解消した指摘を残す。判定はその版だけに有効。
- 既存ページの改訂を依頼されたら、計測結果から変更したい箇所を絞る。出典を確かめ、設計、執筆、審査、公開準備の順に進める。公開中のページは変更しない。
