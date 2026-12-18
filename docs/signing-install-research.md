# 署名・実機インストールの調査メモ（次期バージョン向け・実装前）

調査日: 2026-12-18  
対象: `dsap` v0.14.0 開発版  
方針: **この文書は調査のみ**。v0.14.0 では署名・プロビジョニング・実機転送・
デバイスインストールは実装しない。実装は次のバージョン以降で、ユーザーが用意した
`.p12` と `.mobileprovision` を使う方式から始める。

## 1. 現状の確認済み範囲と境界

- Windows + LLVM（`clang` + `ld64.lld`）で、生成 TBD スタブを使って未署名 IPA を
  作るところまで動作確認済み（`examples/hello-ios`、GUI Build ページも同じ共有
  パイプラインを使用）。
- `dsap build` は未署名 IPA を生成し、構造検証まで行う。
- `dsap inspect` は **構造検証のみ**。ZIP レイアウト、パス、重複、シンボリック
  リンク、`Payload/<App>.app`、`Info.plist`、`PkgInfo`、実行ファイルの有無を見る。
  コード署名、プロビジョニングプロファイル、エンタイトルメント、公証、実機での
  動作は検証しない。
- 署名と実機転送（インストール）は **別工程**。実機でのインストール・起動・動作は
  このリポジトリの自動テストでは未確認。

## 2. 無料 Apple ID の制限（目安）

一般に知られている無料プロビジョニングの制限:

- 同時にインストールできるアプリは 3 アプリまで
- App ID の作成は 1 週間あたり 10 件まで
- 無料プロビジョニングの署名・プロファイルは有効期限が短く、再署名が必要
  （7 日という記述が一般的だが、最新の公式条件は **未確認**）

**Apple の最新の公式規約・上限は未確認**。実装時に公式ドキュメントで再確認すること。
有料の Apple Developer Program では制限が異なる。

## 3. 署名ツール候補

| 候補 | 役割 | ライセンス（確認方法） | GPL-3.0-only との関係 | 備考 |
|---|---|---|---|---|
| **zsign** (`zhlynn/zsign`) | Mach-O / IPA 署名。`.p12` + `.mobileprovision`、entitlements、プロファイル埋め込み | MIT（GitHub API のライセンス情報で確認、2026-12-18） | 互換。バンドル可（MIT 表記とライセンス全文を同梱）。別プロセス呼び出しも可 | C++ 製。Windows 向けビルド・配布バイナリの有無、arm64/x64 対応、CLI オプションの詳細は **未確認** |
| **rcodesign**（apple-codesign, Rust） | Mach-O / IPA 署名の代替候補 | **未確認** | ライセンス確認後に判断 | 実装候補としての比較のみ。今回は調査対象外 |

設計上の注意:

- zsign をバンドルする場合は MIT ライセンス全文と著作権表示を
  `THIRD_PARTY_NOTICES.md` / `THIRD_PARTY_LICENSES/` に追加する。
- 外部コマンドとして呼ぶ場合も、ユーザーに導入方法とライセンスを明示する。
- パスワードをコマンドライン引数で渡すとプロセス一覧やログに残る可能性がある。
  zsign が stdin / ファイル / 環境変数のいずれでパスワードを受け取れるかは
  **未確認**。実装時は引数に載せない方法を優先し、ログ・エラー表示からも伏せる。
- 署名後に `dsap inspect` だけで署名の正当性を主張しない。可能なら
  署名ツールの検証機能や Apple の仕組みを別途使う（方法は **未確認**）。

## 4. 実機インストール候補

| 候補 | 役割 | ライセンス（確認方法） | GPL-3.0-only との関係 | 備考 |
|---|---|---|---|---|
| **pymobiledevice3** (`doronz88/pymobiledevice3`) | Python 製の iOS デバイス通信・アプリインストール | GPL-3.0（GitHub API のライセンス情報で確認、2026-12-18。only/later の別は **未確認**） | GPL-3.0 系として互換。バンドルする場合は対応するソース提供・ライセンス同梱などの GPL 義務を満たす | Windows での対応バージョン、必要なドライバ、コマンド体系、Developer Mode やペアリング要件は **未確認** |
| **libimobiledevice** (`libimobiledevice/libimobiledevice`) | デバイス通信用ライブラリ | LGPL-2.1（GitHub API で確認） | LGPL-2.1 は条件付きで互換。バンドル時は LGPL の義務（ライセンス・ソース入手・再リンク可能性等）に注意 | Windows では別途ドライバや usbmuxd 相当が必要になる可能性が高い（**未確認**） |
| **ideviceinstaller** (`libimobiledevice/ideviceinstaller`) | `.ipa` を接続端末へインストール | GPL-2.0（GitHub API で確認） | **GPL-2.0-only は GPL-3.0-only と非互換**。dsap にリンク・同梱しない | 外部ツールとしてユーザーが別途導入する形にするか、採用を見送る |
| **usbmuxd** (`libimobiledevice/usbmuxd`) | USB 多重化デーモン | GPL-2.0（GitHub API で確認） | **GPL-2.0-only は GPL-3.0-only と非互換**。同梱・結合しない | Windows では Apple Mobile Device Support 側のサービスを使う可能性がある（**未確認**） |

Windows での実機転送は、Apple のドライバ（Apple Mobile Device Support /
Apple Devices 等）やペアリング、Developer Mode の状態に依存する可能性が高い。
どのドライバが必須で、どの候補がどの Windows バージョンで動くかは **未確認**。

## 5. Apple ID + anisette 方式（AltStore / SideStore 風）の調査

参考実装:

| 実装 | ライセンス（GitHub API 確認、2026-12-18） | GPL-3.0-only との関係・注意 |
|---|---|---|
| **AltStore** (`altstoreio/AltStore`) | AGPL-3.0 | GPLv3 との組合せは技術的に可能だが、AGPL のネットワーク公開条項（第 13 条）が結合した成果物に及び得る。dsap の `GPL-3.0-only` 表記と義務が食い違わないよう、**バンドルせず参考設計に留める**のが安全 |
| **SideStore** (`SideStore/SideStore`) | AGPL-3.0 | 同上。AGPL コードを同梱すると配布条件が複雑になるため、参考実装・外部ツール扱いにする |
| **iloader** (`nab138/iloader`) | MIT（GitHub のリポジトリ情報で確認。個別の同梱物・依存ライセンスは **未確認**） | MIT は互換。ただし内部の anisette / Apple ID 処理、Windows 対応、依存ライブラリのライセンスは未確認 |
| anisette サーバー（`SideStore/omnisette-server`, `Dadoum/anisette-v3-server` 等） | ライセンス情報が取得できず **未確認** | 利用・同梱前に個別確認が必要。外部サービス利用はプライバシー・可用性・規約の確認が必要 |

Apple ID ログイン方式の設計方針:

- **Apple ID のパスワードを `dsap` 内に保存しない**（ファイル、設定、ログ、
  クラッシュダンプ、環境変数、コマンドライン引数に残さない）。
- Apple ID パスワードはログイン操作時のみメモリ上で扱い、操作後は破棄する。
  2 要素認証コードも保存しない。
- anisette データは端末固有の識別情報を含むため、取得・送信先・保存の可否を
  ユーザーに明示する。外部 anisette サーバーへ送る方式はプライバシーと規約の
  確認が必須（**未確認**）。
- セッションや証明書などの秘密情報を永続化する場合は、Windows DPAPI 等で保護し、
  ユーザーの明示同意と削除・失効手段を用意する（保存トークンの形式は **未確認**）。
- Apple ID 方式は Apple の規約・認証仕様の変更で壊れやすい。無料 Apple ID の
  制限（3 apps / 10 App IDs per week）も適用されるため、補助機能として扱う。

## 6. 推奨する次の実装ステップ

1. **ユーザー提供の `.p12` + `.mobileprovision` による署名**
   - 証明書・プロファイルのパスを指定する署名コマンド（またはビルドオプション）を追加。
   - `.mobileprovision` は plist として読み、`application-identifier` /
     `TeamIdentifier` / `ExpirationDate` / `ProvisionedDevices` と
     `dsap.toml` の `bundle_id` の整合を診断する。署名検証そのものは
     Apple 由来の仕組みに依存するため範囲を明記する。
   - `.p12` パスワードは実行時にプロンプトまたは stdin で受け取り、保存しない。
   - 署名ツールはまず zsign を別プロセスまたはバンドルで利用する案を検討。
     Windows ビルド・ライセンス表示・失敗時の元 IPA 保護を検証する。
   - `dsap inspect` は署名を検証しないという表示を維持する。新しい署名コマンドの
     結果も「署名ツールが成功した」以上のことを主張しない。
2. **接続端末へのインストール**
   - まずは外部の `pymobiledevice3` などをユーザーが導入した前提の補助機能として
     検討する（GPL-3.0 互換）。`dsap doctor` で検出状況と前提条件を表示する。
   - `ideviceinstaller` / `usbmuxd`（GPL-2.0）は同梱・リンクしない。
   - 端末のペアリング、Developer Mode、ドライバ要件、Windows での動作可否を
     実機で検証するまで「対応済み」と表示しない。
3. **Apple ID + anisette 方式（将来）**
   - AltStore / SideStore / iloader は設計参考に留め、AGPL コードの同梱は避ける。
   - パスワード非保存、二要素認証、利用規約・プライバシーを確認してから別フェーズで
     扱う。実機・資格情報のテスト環境が整うまで実装しない。

## 7. 未確認事項まとめ

- Apple の最新の無料プロビジョニング制限・有効期限の公式値
- zsign の Windows 向けビルド/配布状況、CLI のパスワード受け渡し方式、
  IPA 署名後の検証方法
- pymobiledevice3 / libimobiledevice の Windows 対応、必要なドライバ・サービス、
  実機インストール手順
- iloader の内部実装、依存ライセンス、anisette サーバーのライセンスと運用条件
- AGPL コードを同梱しない方針の最終確認（法務判断は行っていない）
- 署名済み IPA の実機での動作確認（本リポジトリでは未実施）
