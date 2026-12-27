; Instalador do FotoBlitz (Inno Setup 6). Gerado por packaging\build.ps1.
#define AppName "FotoBlitz"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6F1B0C52-7A1E-4C2B-9E0D-5B1F0A7C3D11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Fernando Claro
AppPublisherURL=https://github.com/fernandoclaaro/fotoblitz
AppSupportURL=https://github.com/fernandoclaaro/fotoblitz/issues
DefaultDirName={localappdata}\Programs\FotoBlitz
DefaultGroupName=FotoBlitz
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=FotoBlitz-Setup-{#AppVersion}
SetupIconFile=..\src\fotoblitz\assets\icon.ico
UninstallDisplayIcon={app}\FotoBlitz.exe
LicenseFile=..\LICENSE
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "..\dist\FotoBlitz\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\FotoBlitz"; Filename: "{app}\FotoBlitz.exe"
Name: "{group}\Desinstalar o FotoBlitz"; Filename: "{uninstallexe}"
Name: "{autodesktop}\FotoBlitz"; Filename: "{app}\FotoBlitz.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\FotoBlitz.exe"; Description: "Abrir o FotoBlitz agora"; Flags: nowait postinstall skipifsilent
