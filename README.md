# Dev ipa code (`dsap`)

> Project: IPA packaging on Windows, built for devs.

**Windows-native CLI & IDE tool for packaging, inspecting, and validating iOS `.ipa` files.**<br>
Windows 環境で IPA のパッケージング・構造検証・ビルドパイプラインを完結させる開発ツール

[![Release](https://img.shields.io/github/v/release/RUSK-gethub/dev-ipa-code?label=release)](https://github.com/RUSK-gethub/dev-ipa-code/releases/latest)
[![License: GPL v3](https://img.shields.io/github/license/RUSK-gethub/dev-ipa-code?label=license)](https://github.com/RUSK-gethub/dev-ipa-code/blob/main/LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D4)](https://github.com/RUSK-gethub/dev-ipa-code/releases)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-3776AB)](https://github.com/RUSK-gethub/dev-ipa-code/blob/main/pyproject.toml)
[![Tests](https://img.shields.io/github/actions/workflow/status/RUSK-gethub/dev-ipa-code/ci.yml?label=tests)](https://github.com/RUSK-gethub/dev-ipa-code/actions/workflows/ci.yml)

[English](#english) | [日本語](#日本語)

---

## Scope at a glance / ひと目でわかる範囲

| Workflow / 工程 | `dsap` (Windows) | macOS / Xcode |
| :--- | :---: | :---: |
| **IPA packaging & repackaging** (パッケージング・再梱包) | ✅ Supported | ✅ |
| **Structure & bundle validation** (構成・構造の静的検証) | ✅ Supported | ✅ |
| **Build pipeline & CLI diagnostics** (パイプライン診断・CLI実行) | ✅ Supported | ✅ |
| **Local GUI / IDE inspection** (GUIでのファイル・問題箇所確認) | ✅ Supported | — |
| **Bundled Obj-C sample build with LLVM** (同梱Obj-CサンプルのLLVMビルド) | ✅ Verified | ✅ |
| **Full native iOS app / Swift / Apple SDK builds** (本格的なネイティブビルド) | ❌ Not supported | ✅ Required |
| **Official Apple code signing / App Store submission** (公式本署名・提出) | ❌ Not supported | ✅ Required |
| **Real-device install with a signed build** (署名済みビルドの実機導入) | ⚠️ Not verified | ✅ |

`dsap` does **not** pretend that Windows alone replaces Apple's official toolchain. `dsap inspect` is **structural only**; it does not verify signatures, provisioning profiles, entitlements, notarization, or device behavior. Signing, provisioning, and device transfer are separate steps, and the IPA produced locally is **unsigned**.<br>
`dsap` は「Windows単体でApple公式環境を完全に代替できる」とは謳いません。`dsap inspect` は**構造検証のみ**で、署名・プロビジョニング・entitlements・公証・実機動作は検証しません。署名・プロビジョニング・実機転送は別工程で、ローカルで生成される IPA は**未署名**です。

---

## English

### Overview
`dsap` (**Dev ipa code** / **Development tool for creating IPA files on Windows**) is an experimental project exploring Windows-native tooling for IPA packaging, structural validation, and build pipeline checks without pretending that Windows alone replaces Apple's official build environment.

### Verified scope on Windows

The v0.14.0 Windows build was verified on Windows 11 with LLVM (`clang` + `ld64.lld`) and no Apple iPhoneOS SDK:

- A build from the GUI Build page or `dsap build` compiles and links the bundled Objective-C sample against generated TBD stubs, assembles `.app`, and produces an **unsigned** IPA.
- `dsap inspect` checks the IPA layout (`Payload/<App>.app`, `Info.plist`, `PkgInfo`, executable). It is **structural only** and does not verify code signatures, provisioning profiles, entitlements, notarization, or behavior on a device.
- Verified end-to-end result: GUI build → unsigned IPA → `dsap inspect` reports `IPA structure is valid`.

**Code signing and device transfer are separate steps.** The IPA is unsigned and is not installable on a device as-is. Signing, provisioning, notarization, App Store validation, and device installation are not implemented, and real-device behavior with a signed build has not been verified in this repository.

Free Apple ID provisioning is commonly limited to 3 apps at a time and 10 App IDs per week (Apple's latest official terms are unverified / 未確認). Free provisioning profiles expire and need re-signing.

### Development build additions (v0.14.0, unreleased)

The latest public release is v0.13.0. The current source tree is v0.14.0; its
Windows artifacts are built and verified locally but not yet published.
Development additions include:

- `dsap update`: checks the latest GitHub Release, asks for user confirmation, downloads the release asset plus `checksums.txt`, verifies SHA-256, then applies `Dev-ipa-code-Portable.zip` with a backup and rollback on failure, or launches the verified `Dev-ipa-code-Setup.exe`. It does not download or install without confirmation (`--yes` is required in non-interactive use). See [docs/update.md](docs/update.md) and [docs/installation.md](docs/installation.md).
- Reproducible SDK-free build steps: [docs/sdk-free-build.md](docs/sdk-free-build.md) and [`examples/hello-ios/`](examples/hello-ios/).
- Signing and device-install research memo: [docs/signing-install-research.md](docs/signing-install-research.md).

### Download & Installation (v0.13.0)

Windows builds are available from the [GitHub Releases](https://github.com/RUSK-gethub/dev-ipa-code/releases) page:

- `Dev-ipa-code-Setup.exe` — per-user installer; administrator rights are not required
- `Dev-ipa-code-Portable.zip` — extract-and-run portable build
- `checksums.txt` — SHA-256 digests for the release artifacts

SHA-256 for the prepared (unpublished) v0.14.0 Windows artifacts, from the local
`release/checksums.txt`:

| File | SHA-256 |
|---|---|
| `Dev-ipa-code-Setup.exe` | `340659cc19792d6d0d09b51f12290cb994b3dc24e77c2fda2560ce771606fdeb` |
| `Dev-ipa-code-Portable.zip` | `2b51bcdae05514569162c7e887778803bd3f145043903c05e0fb498d074aa995` |

`checksums.txt` also lists the Python wheel, sdist, and release documents.

#### SmartScreen warning

The Windows builds are not code-signed, so Windows may show "Windows protected your PC" on first launch. If you downloaded the file from the official release and its SHA-256 digest matches `checksums.txt`, choose **More info** > **Run anyway** (Japanese UI: **詳細情報** > **実行**). Do not disable SmartScreen or Microsoft Defender.

Verify the download in PowerShell:

```powershell
Get-FileHash .\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\checksums.txt
```

A matching digest proves integrity only; it does not prove who built the artifact.

### Current Status & Expectations
- **v0.13.0 released:** The source code is public on GitHub, and v0.13.0 is the current Windows release. The v0.14.0 build is prepared and verified locally, pending publication.
- **Early development:** The UI, features, and behavior may change significantly in later releases.
- **No promises / May be dropped:** This is a personal project. Depending on time, technical hurdles, or priorities, development may pause or be abandoned altogether. Please keep that in mind before relying on it.

### Stance on AI & Development
- **Built with AI:** Built with AI—not merely "assisted" by it. The goal is to move fast and explore ideas aggressively using AI.
- **No fake solo claims:** Using AI isn't bad, but pretending AI-built work is purely hand-crafted—and denying AI when called out—is a hard no. Honesty comes first.
- **Clear technical boundaries:** Separating what can be done locally on Windows (CLI, bundle checks, packaging, diagnostics) from what requires Apple's official toolchain/SDK keeps expectations realistic.

### License & Credits
- Licensed under **GNU General Public License v3.0 (GPL-3.0)**.
- If you modify, redistribute, or build upon this work, keep the source code open under compatible terms and include proper credit.

---

## 日本語

### 概要
`dsap`（通称：**Dev ipa code** / 正式名称：**Development tool for creating IPA files on Windows**）は、Windows環境でIPAパッケージングや構成検証・ビルドパイプラインの仕組みを形にするための実験的プロジェクトだ。Windows単体でできることと、Apple公式環境が必要なことの境界線を最初からはっきり分けるスタンスで進めている。

### Windows だけで確認できている範囲

v0.14.0 は、Apple の iPhoneOS SDK を使わず、Windows 11 + LLVM（`clang` + `ld64.lld`）で次を確認済み:

- GUI の Build ページ、または `dsap build` で、同梱の Objective-C サンプルを生成 TBD スタブに対してコンパイル・リンクし、`.app` を組み立てて **未署名** IPA を生成できる。
- `dsap inspect` は IPA の構造（`Payload/<App>.app`、`Info.plist`、`PkgInfo`、実行ファイル）を検証する。**構造検証のみ**であり、コード署名、プロビジョニングプロファイル、エンタイトルメント、公証、実機での動作は検証しない。
- 確認済みの一連の結果: GUI ビルド → 未署名 IPA → `dsap inspect` で `IPA structure is valid`。

**署名と実機転送は別工程。** 生成された IPA は未署名で、そのままでは実機にインストールできない。コード署名、プロビジョニング、公証、App Store 検証、実機へのインストールは未実装であり、署名済み IPA の実機での動作もこのリポジトリの検証環境では未確認。

無料 Apple ID のプロビジョニングは、一般に同時 3 アプリ・1 週間あたり 10 App ID が上限とされる（Apple の最新公式条件は未確認）。無料プロファイルは有効期限が短く、再署名が必要。

### 開発版での追加（v0.14.0・未リリース）

最新の公開リリースは v0.13.0。現在のソースツリーは v0.14.0 で、Windows 向け成果物はローカルでビルド・検証済みだが未公開。開発版では次を追加した:

- `dsap update`: 最新の GitHub Release を確認し、ユーザー確認のうえで配布物と `checksums.txt` をダウンロードして SHA-256 を検証する。その後 `Dev-ipa-code-Portable.zip` はバックアップと失敗時ロールバック付きで適用し、`Dev-ipa-code-Setup.exe` は検証後に起動する。確認なしのダウンロード・インストールは行わない（非対話では `--yes` が必要）。詳細は [docs/update.md](docs/update.md) と [docs/installation.md](docs/installation.md)。
- SDK なしビルドの再現手順: [docs/sdk-free-build.md](docs/sdk-free-build.md) と [`examples/hello-ios/`](examples/hello-ios/)。
- 署名・実機インストールの調査メモ: [docs/signing-install-research.md](docs/signing-install-research.md)。

### ダウンロードとインストール（v0.13.0）

Windows 向けビルドは [GitHub Releases](https://github.com/RUSK-gethub/dev-ipa-code/releases) で配布している。

- `Dev-ipa-code-Setup.exe` — ユーザー単位のインストーラー（管理者権限不要）
- `Dev-ipa-code-Portable.zip` — 展開して実行するポータブル版
- `checksums.txt` — 配布物の SHA-256 一覧

準備済み（未公開）の v0.14.0 Windows 向け成果物の SHA-256（ローカルの `release/checksums.txt` より）:

| ファイル | SHA-256 |
|---|---|
| `Dev-ipa-code-Setup.exe` | `340659cc19792d6d0d09b51f12290cb994b3dc24e77c2fda2560ce771606fdeb` |
| `Dev-ipa-code-Portable.zip` | `2b51bcdae05514569162c7e887778803bd3f145043903c05e0fb498d074aa995` |

`checksums.txt` には Python wheel、sdist、リリース文書も含まれる。

#### SmartScreen の警告

Windows 向けビルドはコード署名していないため、初回起動時に「Windows によって PC が保護されました」と表示されることがある。公式リリースからダウンロードし、SHA-256 が `checksums.txt` と一致することを確認したうえで、**詳細情報** > **実行** を選ぶ。SmartScreen や Microsoft Defender は無効化しないこと。

PowerShell での確認:

```powershell
Get-FileHash .\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\checksums.txt
```

ハッシュの一致は改ざんされていないことの確認であり、作成者の証明ではない。

### 現在の状況とお願い（必ず読んでほしいこと）
- **v0.13.0 公開済み：** ソースコードは GitHub で公開しており、v0.13.0 が現在の Windows 向け公開リリースだ。v0.14.0 はローカルで準備・検証済みで、公開待ち。
- **開発中：** UI や機能、挙動は今後のリリースで大きく変更される可能性がある。
- **個人プロジェクト・諦める可能性あり：** あくまで個人の趣味・実験プロジェクトだから、モチベーションや技術的な壁、他の優先事項次第では途中で止まったり、そのまま諦めるかもしれない。その点だけは理解してほしい。

### AIとの向き合い方
- **「AIじゃね？」ではなくAIで攻める：** ちょっと補助してもらうレベルじゃなく、AIをガッツリ使ってテンポと試行回数を稼ぐ前提で作っている。
- **嘘をつかない・シラを切らない：** AIを使うこと自体は全然悪くない。ただ、AIで作ったものを全部自分の手で作ったと言い張って、指摘された時に否定するのは反対だ。そこは誤魔化さずにいく。

### ライセンス・クレジットについて
- **GNU General Public License v3.0（GPL-3.0）** に基づいて扱う。
- 改変したり使ったりして公開・配布する場合は、ソースコードを公開し、クレジット表記を必ず入れること。
