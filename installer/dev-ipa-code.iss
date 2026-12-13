; Inno Setup script for the per-user Windows installer.
;
; Build with scripts/build_windows_distribution.py, which passes SourceDir,
; OutputDir, and MyAppVersion. Do not compile this file against a source
; checkout: the installer must contain the frozen PyInstaller distribution.

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\build\windows\stage\Dev-ipa-code"
#endif
#ifndef OutputDir
  #define OutputDir "..\release"
#endif

#define MyAppName "Dev ipa code"
#define MyAppPublisher "RUSK"
#define MyAppURL "https://github.com/RUSK-gethub/dev-ipa-code"
#define MyAppExeName "dsap.exe"
#define GuiExeName "Dev-ipa-code.exe"

[Setup]
AppId={{B43D0008-B0A9-4437-B9A1-A01640CEC49C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={localappdata}\Programs\Dev ipa code
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir={#OutputDir}
OutputBaseFilename=Dev-ipa-code-Setup
SetupIconFile=..\ide\resources\app.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
LanguageDetectionMethod=uilanguage
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
ChangesEnvironment=yes
SetupLogging=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} installer
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=Copyright (C) 2026 RUSK

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[CustomMessages]
english.AddToPath=Add dsap to the user PATH
english.EnvironmentGroup=Environment:
english.OpenEditorComment=Open the Dev ipa code editor
english.CommandPromptComment=Open a command prompt with dsap available
english.LaunchApp=Launch Dev ipa code
japanese.AddToPath=dsap をユーザーの PATH に追加
japanese.EnvironmentGroup=環境:
japanese.OpenEditorComment=Dev ipa code エディタを開く
japanese.CommandPromptComment=dsap を利用できるコマンドプロンプトを開く
japanese.LaunchApp=Dev ipa code を起動

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "addtopath"; Description: "{cm:AddToPath}"; GroupDescription: "{cm:EnvironmentGroup}"; Flags: checkedonce

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#GuiExeName}"; WorkingDir: "{app}"; Comment: "{cm:OpenEditorComment}"
Name: "{group}\dsap Command Prompt"; Filename: "{cmd}"; Parameters: "/k ""{app}\{#MyAppExeName}"""; WorkingDir: "{app}"; Comment: "{cm:CommandPromptComment}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#GuiExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#GuiExeName}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[Code]
const
  EnvironmentKey = 'Environment';

procedure EnvAddPath(Path: string);
var
  Paths: string;
begin
  if Path = '' then
    exit;

  if not RegQueryStringValue(HKCU, EnvironmentKey, 'Path', Paths) then
    Paths := '';

  if Pos(';' + Uppercase(Path) + ';', ';' + Uppercase(Paths) + ';') > 0 then
    exit;

  { Prepend so the installed dsap wins over an older copy already on PATH. }
  if Paths = '' then
    Paths := Path
  else
    Paths := Path + ';' + Paths;
  RegWriteExpandStringValue(HKCU, EnvironmentKey, 'Path', Paths);
end;

procedure EnvRemovePath(Path: string);
var
  Paths: string;
  Position: Integer;
begin
  if Path = '' then
    exit;

  if not RegQueryStringValue(HKCU, EnvironmentKey, 'Path', Paths) then
    exit;

  { Positions come from a sentinel-wrapped copy, so the separator before a
    middle entry is at Position - 1 in the real value. }
  Position := Pos(';' + Uppercase(Path) + ';', ';' + Uppercase(Paths) + ';');
  if Position = 0 then
    exit;

  if Position = 1 then
  begin
    if Copy(Paths, Length(Path) + 1, 1) = ';' then
      Delete(Paths, 1, Length(Path) + 1)
    else
      Delete(Paths, 1, Length(Path));
  end
  else
    Delete(Paths, Position - 1, Length(Path) + 1);

  if Paths = '' then
    RegDeleteValue(HKCU, EnvironmentKey, 'Path')
  else
    RegWriteExpandStringValue(HKCU, EnvironmentKey, 'Path', Paths);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    EnvAddPath(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    EnvRemovePath(ExpandConstant('{app}'));
end;
