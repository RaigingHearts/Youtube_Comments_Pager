# PagerTemplateMaker (移行スナップショット)

このディレクトリは、独立リポジトリ `PagerTemplateMaker` の初期化用スナップショットです。

## 移行元

- Repository: `RaigingHearts/Youtube_Comments_Pager`
- Reference commit: `cd0dc71fb85d0e9fc8653f8633351d7c97489a55`
- Source path: `pager_template_maker/`
- Migration type: file snapshot (source commit history is not imported)

## Contents

- `main.py`: 現行メーカー実装のスナップショット
- `config.json`: プレビュー表示設定
- `default/`: 通常プレビュー用の同梱ダミーデータとテンプレート
- `dev/`: 開発者向けのダミーケース
- `docs/reference/images/`: UI検討・実稼働画面の参考画像
- `tests/`: プレビューサンプルの整合性テスト

## Migration notes

このスナップショットは独立移行の足場であり、単独リポジトリとしての動作確認済みリリースではありません。

- `main.py` のHTML/CSS保存処理には、旧Pagerとの自動コピー処理が残っています。独立したMakerの保存・手動受け渡し仕様に切り替える必要があります。
- `requirements.txt` はMakerが直接importするパッケージを記載しています。Windows 7 / Python 3.8.10での依存バージョン確定は別途検証します。
- 実データは含めません。開発者用の実データケースは個別に手動配置し、Git管理対象外とします。
- リリース配布用ではなく、開発者個人の作業用リポジトリとして扱います。

## Initial source files

各ファイルの移行元は上記参照コミットに固定されています。今後の独立開発では、このスナップショットを初期状態としてMaker側で変更します。
