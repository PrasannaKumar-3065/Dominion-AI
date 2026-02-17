; ============================================================
;  PlaywrightApp  —  Inno Setup Installer Script
;  Generated for Windows x64
;  Compile with: Inno Setup Compiler (https://jrsoftware.org)
; ============================================================

#define MyAppName      "PlaywrightApp"
#define MyAppVersion   "1.0.0"
#define MyAppPublisher "PlaywrightApp"
#define MyAppURL       "https://github.com/your-repo/playwright-app"
#define MyAppExeName   "PlaywrightApp.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=installer_output
OutputBaseFilename=PlaywrightApp_Setup_v{#MyAppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0.17763
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
DisableProgramGroupPage=yes
ChangesEnvironment=yes

; nice wizard pages
WizardImageFile=assets\wizard_large.bmp
WizardSmallImageFile=assets\wizard_small.bmp

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon";  Description: "{cm:CreateDesktopIcon}";       GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunch"; Description: "Add to Quick Launch bar";       GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Main application (PyInstaller one-dir build)
Source: "dist\PlaywrightApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; Python installer (bundled for offline machines)
Source: "redist\python-3.12.4-amd64.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: NeedsPython

; Chromium for Playwright (pre-downloaded)
Source: "playwright_browsers\*"; DestDir: "{localappdata}\.playwright"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}";            Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}";  Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}";    Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunch

[Run]
; Install Python if missing
Filename: "{tmp}\python-3.12.4-amd64.exe"; \
  Parameters: "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0"; \
  StatusMsg: "Installing Python 3.12…"; \
  Check: NeedsPython; Flags: waituntilterminated

; Launch app after install
Filename: "{app}\{#MyAppExeName}"; \
  Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; \
  Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\PlaywrightApp"

[Code]
// ──────────────────────────────────────────────────────────────
//  Check whether Python 3.x is installed
// ──────────────────────────────────────────────────────────────
function NeedsPython: Boolean;
var
  PythonPath: string;
begin
  Result := not RegQueryStringValue(
    HKLM, 'SOFTWARE\Python\PythonCore\3.12\InstallPath', '', PythonPath
  );
  if Result then
    Result := not RegQueryStringValue(
      HKCU, 'SOFTWARE\Python\PythonCore\3.12\InstallPath', '', PythonPath
    );
end;

// ──────────────────────────────────────────────────────────────
//  Custom welcome message
// ──────────────────────────────────────────────────────────────
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
