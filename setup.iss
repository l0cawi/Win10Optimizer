; Inno Setup Script for Win10Optimizer Pro
#define MyAppName "Win10Optimizer Pro"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Antigravity Systems"
#define MyAppExeName "Win10Optimizer.exe"

[Setup]
AppId={{D1A39C9B-987F-4B1C-B7D4-E715A817E111}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Win10Optimizer
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=C:\Users\stani\Documents\Antigravity\Projects\Win10Optimizer\installer_output
OutputBaseFilename=Win10Optimizer_Setup_v1.0.0
Compression=lzma2/ultra64
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "C:\Users\stani\Documents\Antigravity\Projects\Win10Optimizer\dist\Win10Optimizer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
