# PagerTemplateMaker 移行・開発履歴

## 1. 文書の目的と対象範囲

本書は、統合リポジトリ `RaigingHearts/Youtube_Comments_Pager` 内で開発されていたページテンプレートメーカー（以下、PagerTemplateMaker）について、独立リポジトリへの移行にあたり、歴史的起源、関連作業履歴、移行方法、移行時点の確認状況を記録するものです。

本書は移行元リポジトリの全コミットを列挙するものではありません。PagerTemplateMaker本体、同梱サンプル、開発者向けプレビュー、移行準備に直接関係する履歴を選択して整理しています。Pager本体側の変更は、具体的な依存関係が確認できる場合に限り、統合・連携上の参考として扱います。

## 2. リポジトリと開発・リリース方針

- PagerTemplateMaker と Youtube_Comments_Pager は、独立したGitリポジトリとして開発・テスト・バージョン管理・リリース管理を行います。
- 両者の開発完了後に得られるリリース成果物を、開発者ユーザーが個人的に利用する環境で組み合わせる「同梱セット」として運用する想定です。
- リポジトリ同士を統合する方針ではありません。
- 一般向け公開、自主配布、Vector・窓の杜等への登録は目的に含みません。
- 移行先ではファイルスナップショットを起点に新しいGit履歴を開始します。移行元のGitオブジェクト、ブランチ、タグ履歴を移行先へ引き継ぐ方式ではありません。移行元の関連履歴は本書に記録します。

## 3. 起源・作業開始点

### 3.1 PagerTemplateMakerの歴史的起源

- Commit: `60f2e5b88ec23019072ec8581fc1b7af22af6e44`
- 日時: 2026-11-26 22:32:15 +09:00
- Author: `RaigingHearts`
- Subject: `実稼働プログラムの初期コミット（Version 1.0）`

このコミットで、統合リポジトリ内に当初の `pager-template-maker/` ディレクトリと実稼働プログラムが作成されました。これはPagerTemplateMakerの歴史的起源であり、独立リポジトリの初回コミットではありません。

### 3.2 現在の移行・改修作業におけるユーザーの作業開始点

- Commit: `82e286b8f89f36ee94a02d816801ce7c8726c75d`
- 日時: 2026-11-30 16:33:10 +09:00
- Author: `RaigingHearts`
- Subject: `#11：ページャーテンプレートメーカーのディレクトリ名を修正`

ユーザー自身が、現在の取り組みで最初に着手した作業として示したコミットです。旧ディレクトリ `pager-template-maker/` から `pager_template_maker/` への名称変更を行い、対象ファイルは移動（R100）として記録されています。歴史的起源とは区別します。

### 3.3 GUI資料取得のための起動不具合修正

- Commit: `50c61f3cf3de8a8a25fdd77ecdb0a452e77681d2`
- 日時: 2026-11-30 20:54:21 +09:00
- Author: `RaigingHearts`
- Subject: `実稼働実装版GUIスクリーンショット取得のための起動不具合修正と画像資料を追加`

このコミットでは `pager_template_maker/main.py` の起動不具合を修正し、実稼働実装版GUIウィンドウのスクリーンショット資料 `WS020.bmp` と、改修実装版UIワイヤーフレーム検討案 `改修実装版ページテンプレートメーカーUIワイヤーフレームイメージ検討案.png` を追加しました。

Author表記について、`RaigingHearts` はユーザーのローカルGitからGitHubへ接続した操作、`レイジングハート` はGPTのGitHub連携によるGitHubOwnerとしての操作を示す、というユーザーの説明に従って整理しています。Author表記だけでは承諾や作業手順の全経緯までは証明できないため、必要に応じて会話記録と併せて確認します。

## 4. Issue #22：開発者向けプレビューの固定サンプル

Issue #22に関連する変更では、開発者向けプレビューで使用するサンプルデータを、同梱された固定ダミーデータに統一しました。表示内容を安定させ、回帰テストで確認できるようにすることが目的です。

主な対応：
- プレビューのサンプルデータを固定の同梱ダミーデータにする。
- ダミー動画・チャンネル・コメントのRaw IDを整合させる。
- ダミー動画説明の改行変換を維持する。
- 固定プレビューサンプルの回帰テストを追加し、テスト内のGUIクラス名を修正する。
- 固定サンプルの利用方針と、プレビューケース選択UIの対象範囲をREADMEに記録する。
- 更新された `DummyProfile.txt` に合わせてダミーチャンネルプロフィールを更新する。
- 新しいプロフィールに合わせてダミー動画説明を更新し、説明文をより自然な投稿者の文章に整える。

## 5. 開発者向けプレビュー用RAWサンプルケース

開発者向けプレビュー検証用に、次の4ケースを整備しました。通常のプレビュー既定値は通常ケースとし、通常ケース以外の想定は開発者が選択して確認するためのものです。

| ケース | 動画情報SHA | チャンネル情報SHA | コメント情報SHA |
|---|---|---|---|
| empty-comments | `7c9149fb8a7eefd73ef15a7b33a24e6615c6e9db` | `93eab2a626a172ea64419819862b4d69408cdce9` | `93916de942034c458fc99510565799a78b05c62d` |
| long-comment | `7c03092f6d94ca07ba6ad428d12ff468ce86b15c` | `7f546734b9c6d536524f291c6c6fd18d6cb9c4ee` | `03e793158d36acee9968ba177b364b2f4ef975f5` |
| special-characters | `1bea6ca36332048b13a532b55fbb2368586b427b` | `6c47c3837d8a81a5a7f42dc4fdc9e05fba1e3140` | `15eb6af4bd480fb6061098e4180f9fb1de7712fe` |
| multiple-replies | `b68fe7645337deadf132135e9efb0c3486955a37` | `afcaf39673c44f98fe548ef4b86f8f7f3d599380` | `9215bc0da33047e2f27a6c287c720a6b97140ef5` |

## 6. 移行スナップショット

- 移行元リポジトリ: `RaigingHearts/Youtube_Comments_Pager`
- 移行元基準コミット: `cd0dc71fb85d0e9fc8653f8633351d7c97489a55`
- スナップショット作成コミット: `4ea9fe7e9869f006471bd45971bfd2a3903705c5`
- スナップショット作成コミットメッセージ: `migration: add standalone PagerTemplateMaker snapshot`
- 移行元ディレクトリ: `pager_template_maker/`
- スナップショット配置先: `PagerTemplateMaker/`
- スナップショット内の項目数: 37

これはファイル内容を移行先ディレクトリへ複製したスナップショットであり、移行元の履歴を保ったディレクトリ履歴抽出ではありません。移行元のファイルを削除・移動するものではなく、Pager v1.2.0の既存ファイルも変更していません。

## 7. 移行時点の未検証事項・注意点

- スナップショットの独立実行・独立テストは、移行時点で完了していません。
- GPT側の実行環境上の問題により、移行時点でテストを実行できていません。
- `requirements.txt` は暫定構成（Jinja2、PyQt5、PyQtWebEngine）です。Windows 7 / Python 3.8.10での依存関係・実行互換性は未確認です。
- `main.py` には統合リポジトリ内のPager相対配置を前提とした自動コピー処理が残っており、独立構成への適応が必要です。
- 実データはスナップショットに含めていません。開発者用の実データプレビューは、ユーザーの個人環境で手動配置する方針です。
- 実データを用いたプレビュー確認、独立リポジトリでのテスト、Windows 7環境での動作確認、独立リリースは未完了です。
- 本書の履歴一覧は、移行元リポジトリの全コミットを網羅するものではありません。

## 8. 関連履歴一覧（選択したMaker関連コミット）

以下は、PagerTemplateMaker本体・サンプル・プレビュー・移行準備に直接関連するコミットの選択一覧です。日付・Author・Subjectは、移行元履歴に記録された値を保持しています。

* 元リポジトリ：RaigingHearts/Youtube_Comments_Pager
* 移行元の基準コミット：cd0dc71fb85d0e9fc8653f8633351d7c97489a55
* 移行スナップショット作成コミット：4ea9fe7e9869f006471bd45971bfd2a3903705c5

cd0dc71fb85d0e9fc8653f8633351d7c97489a55
2026-12-01T00:10:45+09:00
レイジングハート
docs: link developer preview case selector issue

---
b701acc69768de978ea09fe85071a9a821608f73
2026-12-01T00:08:34+09:00
レイジングハート
docs: clarify developer preview case UI scope

---
a6381b5ad3c960a89c9655682ec2618766747e1a
2026-11-30T23:56:13+09:00
レイジングハート
Document developer preview RAW sample cases

---
9215bc0da33047e2f27a6c287c720a6b97140ef5
2026-11-30T23:55:51+09:00
レイジングハート
Add developer preview RAW case: multiple-replies

---
afcaf39673c44f98fe548ef4b86f8f7f3d599380
2026-11-30T23:55:48+09:00
レイジングハート
Add developer preview RAW case: multiple-replies

---
b68fe7645337deadf132135e9efb0c3486955a37
2026-11-30T23:55:46+09:00
レイジングハート
Add developer preview RAW case: multiple-replies

---
15eb6af4bd480fb6061098e4180f9fb1de7712fe
2026-11-30T23:55:43+09:00
レイジングハート
Add developer preview RAW case: special-characters

---
6c47c3837d8a81a5a7f42dc4fdc9e05fba1e3140
2026-11-30T23:55:40+09:00
レイジングハート
Add developer preview RAW case: special-characters

---
1bea6ca36332048b13a532b55fbb2368586b427b
2026-11-30T23:55:37+09:00
レイジングハート
Add developer preview RAW case: special-characters

---
03e793158d36acee9968ba177b364b2f4ef975f5
2026-11-30T23:55:35+09:00
レイジングハート
Add developer preview RAW case: long-comment

---
7f546734b9c6d536524f291c6c6fd18d6cb9c4ee
2026-11-30T23:55:32+09:00
レイジングハート
Add developer preview RAW case: long-comment

---
7c03092f6d94ca07ba6ad428d12ff468ce86b15c
2026-11-30T23:55:30+09:00
レイジングハート
Add developer preview RAW case: long-comment

---
93916de942034c458fc99510565799a78b05c62d
2026-11-30T23:55:27+09:00
レイジングハート
Add developer preview RAW case: empty-comments

---
93eab2a626a172ea64419819862b4d69408cdce9
2026-11-30T23:55:24+09:00
レイジングハート
Add developer preview RAW case: empty-comments

---
7c9149fb8a7eefd73ef15a7b33a24e6615c6e9db
2026-11-30T23:55:22+09:00
レイジングハート
Add developer preview RAW case: empty-comments

---
3153e91b120c103e580d5cef16f93434319e6e0d
2026-11-30T23:08:33+09:00
レイジングハート
Issue #22: make dummy video description more creator-like

---
5c1feeb066a9860aef77c65e39ceed29274fab01
2026-11-30T23:01:32+09:00
レイジングハート
#22: ダミー動画説明を新プロフィールに合わせて更新

---
ced55dbae51cc6009283e5bb655ec8cb217a83e5
2026-11-30T22:45:12+09:00
レイジングハート
Issue #22: align dummy channel profile with updated DummyProfile

---
214c901032e894789b88483b5ae7765536b67704
2026-11-30T22:09:09+09:00
レイジングハート
Issue #22: correct GUI class name in sample regression test

---
f368442d15ba072949a83a969bf403b59cf8ad58
2026-11-30T22:08:59+09:00
レイジングハート
Issue #22: document fixed maker preview sample policy

---
1999ab1662826b1d455f24bcc699171fa390b867
2026-11-30T22:08:56+09:00
レイジングハート
Issue #22: add fixed preview sample regression tests

---
248473b65711903fb71a51c70fec8396b485abb3
2026-11-30T22:08:32+09:00
レイジングハート
Issue #22: preserve dummy description newline conversion

---
15c9ca775ebd6f08eaee02f0437793a83b411d48
2026-11-30T22:07:57+09:00
レイジングハート
Issue #22: align bundled channel sample IDs

---
6f84fb5d863dfc784a0eac530647785d1f7af58e
2026-11-30T22:07:54+09:00
レイジングハート
Issue #22: align bundled comment Raw IDs

---
764c6a7974015bfae148e2c4e1b08c29955251c3
2026-11-30T22:07:52+09:00
レイジングハート
Issue #22: align bundled video and channel IDs

---
0d2e331f81d2e83f69266be8aed7e9ae4c42f279
2026-11-30T22:07:49+09:00
レイジングハート
Issue #22: preview uses fixed bundled dummy data

---
50c61f3cf3de8a8a25fdd77ecdb0a452e77681d2
2026-11-30T20:54:21+09:00
RaigingHearts
実稼働実装版GUIスクリーンショット取得のための起動不具合修正と画像資料を追加

---
82e286b8f89f36ee94a02d816801ce7c8726c75d
2026-11-30T16:33:10+09:00
RaigingHearts
#11：ページャーテンプレートメーカーのディレクトリ名を修正

---
