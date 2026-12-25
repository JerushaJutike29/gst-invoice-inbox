#define MyAppName "GST Invoice Box"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "GST Invoice Box"
#define MyAppExeName "GSTInvoiceBox.exe"

[Setup]
AppId={{A19C7E32-2F4B-4C71-9D51-8A6B3E5F1200}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\GST Invoice Box
DefaultGroupName=GST Invoice Box
OutputDir=.
OutputBaseFilename=GST-Invoice-Box-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "..\dist\GSTInvoiceBox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GST Invoice Box"; Filename: "{app}\GSTInvoiceBox.exe"
Name: "{autodesktop}\GST Invoice Box"; Filename: "{app}\GSTInvoiceBox.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GSTInvoiceBox.exe"; Description: "Launch GST Invoice Box"; Flags: postinstall nowait skipifsilent
