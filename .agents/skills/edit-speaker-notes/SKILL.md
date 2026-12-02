---
name: edit-speaker-notes
description: このリポジトリで発表者ノートや読み上げ原稿を、ローカルの編集画面でプレビューしながら編集・確認するときに使う。編集サーバーの起動、保存先の確認、Flutter プレビューの生成を扱う。
---

# 発表者ノートを編集する

## 編集画面を開く

同じチェックアウトの編集画面が起動済みなら、既存の URL を使う。新たに起動する場合は、Git リポジトリのルートで実行する。編集ツールに必要な Python だけを導入する場合は `mise install python` を実行する。

```sh
mise exec -- python -B -m tool.speaker_notes_editor.server
```

サーバーは `127.0.0.1` にバインドし、既定ポートは `8768`。ポートが衝突する場合は `--port 0` を付けて空きポートを割り当て、ターミナルに表示された実際の URL を開く。ユーザーが編集画面を使う間は起動を維持し、終了時は自分で起動したプロセスを `Ctrl+C` で止める。

## 編集して確認する

1. 「デッキ」と対象スライドを選び、タイトルとプレビューで対象を確認する。画像があるページは画像を表示する。画像がないページは既存の Flutter Web ビルドを使い、未ビルドなら「プレビューを生成」を選ぶ。生成には Flutter SDK とワークスペースの依存解決が必要。ルートの README の「セットアップ」と、対象デッキのアセット要件を確認する。生成先は `.dart_tool/speaker_notes_editor/`。
2. 本文を編集し、「保存」か `⌘S` / `Ctrl+S` を使う。「保存済み」を確認し、ページを読み直して編集結果が残っていることを確かめる。競合時は画面の最新版と下書きを比較して変更を取り込む。
3. `git diff -- slides/<デッキ>` で対象のノート本文が更新され、見出し・時間配分・Dart の参照が保たれたことを確認する。通常は対象の Dart ソースに保存する。`20260919_flutterkaigi_mini_lt` と `202609_technologychoice_reasons` は `SCRIPT.md` の対応する本文にも保存する。両者の本文がずれて読み取り専用の場合は、デッキの README と原稿を確認して同期を直す。発表者ビューで確認するときは、対象デッキを Flutter で起動し直すか Web を再ビルドする。

## 編集ツールの変更を検証する

リポジトリのルートから、保存処理のテストとブラウザ側 JavaScript の構文確認を実行する。

```sh
mise exec -- python -B -m unittest tool.speaker_notes_editor.test_editor
node --check tool/speaker_notes_editor/web/app.js
```
