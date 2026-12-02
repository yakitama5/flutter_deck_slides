# リスくんのスーパーてんこもりカー

リスくんが森のレースに挑む10ページの絵本と、そのモチーフになったYAGNI原則を紹介するLTです。

## ページ構成

絵本の順番は `lib/main.dart` の `risukunPages`、各ページで読む原稿は `lib/speaker_notes.dart` にあります。画像は `assets/risukun_super_tenkomori_car/` に収録しています。

| パート | 場面 | ルート |
| --- | --- | --- |
| 表紙 | 本を開く | `/front-cover` |
| 1 | タイトル | `/01-title` |
| 2 | 森のレース大会を知る | `/01a-race-announcement` |
| 3 | レースの夢 | `/02-race-dream` |
| 4 | 車をつくる | `/03-building` |
| 5 | てんこもりカー完成 | `/04-super-tenkomori-car` |
| 6 | レースで故障 | `/05-race-breakdown` |
| 7 | フクロウ博士 | `/06-owl-doctor` |
| 8 | 新しい車 | `/07-new-car` |
| 9 | ゴール | `/08-goal` |
| 10 | おしまい | `/10-ending` |
| 裏表紙 | 本を閉じる | `/back-cover` |
| 解説 | YAGNI原則（3段階で表示） | `/after-story/yagni-principle` |
| 解説 | リスくんの2台の車を見比べる | `/09-yagni-comparison` |
| まとめ | すぐ作れる時代も、YAGNIに立ち返る | `/after-story/ai-yagni` |
| 締め | 原画に「おしまい」を重ねる | `/after-story/ending-art` |

タイトルページの題字はイラストに描き込まれています。看板、YAGNIの説明、おしまいの文字は `lib/artwork_lettering.dart` で原画に重ねています。重ね文字の書体は同梱の Kiwi Maru Medium です（[ライセンス](assets/fonts/OFL.txt)）。

矢印キーの右で表紙を開き、本文を1ページずつめくります。新しいページでは、リスくんや車のまわりから線画が広がり、水彩が重なります。左で前のページへ戻り、最後のページで右を押すと裏表紙が閉じます。

裏表紙から右へ進むと、明るい無地のスライドに切り替わります。右を1回押すと中央の「YAGNI」がフェードインし、もう1回押すと、その下の「You Aren’t Gonna Need It」と「必要になったときに作る」が一緒にフェードインします。左で戻ると逆の順番でフェードアウトします。続く比較イラストでリスくんの2台の車を振り返り、AI時代のYAGNIを一言で伝えます。最後は絵本の原画に「おしまい」を重ねて映します。

『リスくんと ひとつのどんぐり』と同じ `flutter_deck_storybook` の演出と効果音を使っています。投影時はライトテーマに固定し、進捗バーを隠して絵を全面に表示します。
