# Dev ipa code (`dsap`)

> Project: IPA packaging on Windows, built for devs.

**Development tool for creating IPA files on Windows**

[English](#english) | [日本語](#日本語)

---

## English

### Overview
`dsap` (**Dev ipa code** / **Development tool for creating IPA files on Windows**) is an experimental project exploring Windows-native tooling for IPA packaging, structural validation, and build pipeline checks without pretending that Windows alone replaces Apple's official build environment.

### Download & Installation (v0.13.0)

Windows builds are available from the [GitHub Releases](https://github.com/RUSK-gethub/dev-ipa-code/releases) page:

- `Dev-ipa-code-Setup.exe` — per-user installer; administrator rights are not required
- `Dev-ipa-code-Portable.zip` — extract-and-run portable build
- `checksums.txt` — SHA-256 digests for the release artifacts

#### SmartScreen warning

The Windows builds are not code-signed, so Windows may show "Windows protected your PC" on first launch. If you downloaded the file from the official release and its SHA-256 digest matches `checksums.txt`, choose **More info** > **Run anyway** (Japanese UI: **詳細情報** > **実行**). Do not disable SmartScreen or Microsoft Defender.

Verify the download in PowerShell:

```powershell
Get-FileHash .\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\checksums.txt
```

A matching digest proves integrity only; it does not prove who built the artifact.

### Current Status & Expectations
- **v0.13.0 released:** The source code is public on GitHub, and v0.13.0 is the current Windows release.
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

### ダウンロードとインストール（v0.13.0）

Windows 向けビルドは [GitHub Releases](https://github.com/RUSK-gethub/dev-ipa-code/releases) で配布している。

- `Dev-ipa-code-Setup.exe` — ユーザー単位のインストーラー（管理者権限不要）
- `Dev-ipa-code-Portable.zip` — 展開して実行するポータブル版
- `checksums.txt` — 配布物の SHA-256 一覧

#### SmartScreen の警告

Windows 向けビルドはコード署名していないため、初回起動時に「Windows によって PC が保護されました」と表示されることがある。公式リリースからダウンロードし、SHA-256 が `checksums.txt` と一致することを確認したうえで、**詳細情報** > **実行** を選ぶ。SmartScreen や Microsoft Defender は無効化しないこと。

PowerShell での確認:

```powershell
Get-FileHash .\Dev-ipa-code-Setup.exe -Algorithm SHA256
Get-Content .\checksums.txt
```

ハッシュの一致は改ざんされていないことの確認であり、作成者の証明ではない。

### 現在の状況とお願い（必ず読んでほしいこと）
- **v0.13.0 公開済み：** ソースコードは GitHub で公開しており、v0.13.0 が現在の Windows 向けリリースだ。
- **開発中：** UI や機能、挙動は今後のリリースで大きく変更される可能性がある。
- **個人プロジェクト・諦める可能性あり：** あくまで個人の趣味・実験プロジェクトだから、モチベーションや技術的な壁、他の優先事項次第では途中で止まったり、そのまま諦めるかもしれない。その点だけは理解してほしい。

### AIとの向き合い方
- **「AIじゃね？」ではなくAIで攻める：** ちょっと補助してもらうレベルじゃなく、AIをガッツリ使ってテンポと試行回数を稼ぐ前提で作っている。
- **嘘をつかない・シラを切らない：** AIを使うこと自体は全然悪くない。ただ、AIで作ったものを全部自分の手で作ったと言い張って、指摘された時に否定するのは反対だ。そこは誤魔化さずにいく。

### ライセンス・クレジットについて
- **GNU General Public License v3.0（GPL-3.0）** に基づいて扱う。
- 改変したり使ったりして公開・配布する場合は、ソースコードを公開し、クレジット表記を必ず入れること。
