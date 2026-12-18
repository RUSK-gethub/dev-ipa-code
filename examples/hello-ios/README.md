# hello-ios

最小構成の SDK なし（LLVM stub）ビルド例です。Windows + LLVM
（`clang.exe` と `ld64.lld.exe`）だけで、未署名 IPA を生成し
`dsap inspect` で構造検証できます。Apple の iPhoneOS SDK は使いません。

## 再現手順（PowerShell）

リポジトリのルートで:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
cd examples\hello-ios
..\..\.venv\Scripts\dsap.exe doctor
..\..\.venv\Scripts\dsap.exe build --analyze
..\..\.venv\Scripts\dsap.exe build
..\..\.venv\Scripts\dsap.exe inspect dist\HelloIos.ipa
..\..\.venv\Scripts\dsap.exe hash dist\HelloIos.ipa --algorithm sha256
```

`dsap build` はカレントディレクトリ（または親）の `dsap.toml` を使います。

`dsap doctor` が `LLVM stub toolchain (clang + ld64.lld)` を利用可能と報告し、
`C:\Program Files\LLVM\bin` などに両方があることが前提です。Apple SDK が見つかる
環境では SDK が優先されます。生成物は `build/` と `dist/` に作られ、どちらも
Git の管理対象外です。

## 生成されるもの

- `build/toolchain/stubs/include/` — 最小ヘッダー（`Foundation/Foundation.h`, `UIKit/UIKit.h`）
- `build/toolchain/stubs/sdk/` — 生成 TBD スタブ 4 本
  （`UIKit.tbd`, `Foundation.tbd`, `libobjc.tbd`, `libSystem.tbd`）
- `build/objects/` — オブジェクトファイル
- `build/HelloIos.app/` — `Info.plist` と `PkgInfo`、`LaunchScreen.storyboard`、
  リンク済み実行ファイルを含む `.app`
- `dist/HelloIos.ipa` — `Payload/HelloIos.app/` を格納した未署名 IPA

TBD スタブの完全な一覧、必要なシンボル、`Info.plist` のキー、検証範囲は
[`docs/sdk-free-build.md`](../../docs/sdk-free-build.md) を参照してください。
`docs/sdk-free-build.md` に記載したサンプル TBD と `Info.plist` は
`reference/` 以下にも置いてあります。

## 重要な注意

- この IPA は **未署名** です。`dsap inspect` は ZIP 構造と最低限の
  `Info.plist` を検証するだけで、署名・プロビジョニング・実機動作は検証しません。
- 署名（`.p12` + `.mobileprovision`）と実機への転送は別工程です。
- 無料 Apple ID の署名には Apple 側の制限（3 apps / 10 App IDs per week など。
  最新の公式条件は未確認）があります。
- 実機でのインストール・起動・動作は、署名と転送を行ったうえで別途確認してください。
