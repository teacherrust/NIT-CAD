; Inno-Setup-Skript für NIT-CAD. Aufruf über  python installer/build.py  (setzt Version und Pfade).
;
; Für die Schul-IT – stille Installation für alle Benutzer (Administratorrechte nötig):
;   NIT-CAD-Setup-<version>.exe /VERYSILENT /ALLUSERS /NORESTART
; Ohne Administratorrechte, nur für das angemeldete Konto:
;   NIT-CAD-Setup-<version>.exe /VERYSILENT /CURRENTUSER
; Optional /TASKS="desktopicon" für ein Symbol auf dem Desktop, /DIR="…" für einen anderen Ordner,
; /VERTEILT=1 wenn die Schul-IT neue Versionen verteilt (NIT-CAD sucht dann nicht selbst nach Updates).
; Dazu gibt es ein MSI (nitcad.wxs) und ein opsi-Paket (opsi_paket.py).
; Vorgaben für alle Benutzer: config.json in den Programmordner legen (siehe docs/anleitung/einrichtung.md).

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\NIT-CAD"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif

[Setup]
AppId={{8E0B7C52-4F6A-4C1E-9A57-2D1F3B6C9E41}
AppName=NIT-CAD
AppVersion={#Version}
AppVerName=NIT-CAD {#Version}
AppPublisher=Volker Rust
AppPublisherURL=https://github.com/teacherrust/NIT-CAD
AppSupportURL=https://github.com/teacherrust/NIT-CAD/issues
AppUpdatesURL=https://github.com/teacherrust/NIT-CAD/releases
AppCopyright=© 2026 Volker Rust · MIT-Lizenz
VersionInfoVersion={#Version}
DefaultDirName={autopf}\NIT-CAD
DefaultGroupName=NIT-CAD
DisableProgramGroupPage=yes
; ohne Administratorrechte installierbar („nur für mich“); die Schul-IT wählt „für alle Benutzer“ oder /ALLUSERS
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline dialog
UsePreviousPrivileges=yes
OutputDir={#OutputDir}
OutputBaseFilename=NIT-CAD-Setup-{#Version}
SetupIconFile=..\app\icons\nitcad.ico
UninstallDisplayIcon={app}\NIT-CAD.exe
UninstallDisplayName=NIT-CAD {#Version}
LicenseFile=..\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Update: laufendes NIT-CAD schließen (Neustart übernimmt [Run] mit /NITCADSTART=1)
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Programmdateien der alten Version entfernen; config.json (Vorgaben) und tools\ neben NIT-CAD.exe bleiben
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "verteilung.txt"; DestDir: "{app}"; Flags: ignoreversion; Check: IstVerteilt

[Icons]
Name: "{autoprograms}\NIT-CAD"; Filename: "{app}\NIT-CAD.exe"
Name: "{autodesktop}\NIT-CAD"; Filename: "{app}\NIT-CAD.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NIT-CAD.exe"; Description: "{cm:LaunchProgram,NIT-CAD}"; Flags: nowait postinstall skipifsilent
; nach einem Update aus NIT-CAD heraus (still) wieder starten – als angemeldeter Benutzer, nicht als Administrator
Filename: "{app}\NIT-CAD.exe"; Flags: nowait runasoriginaluser; Check: NachUpdateStarten

[Code]
function IstVerteilt: Boolean;
begin
  Result := ExpandConstant('{param:VERTEILT|0}') = '1';
end;

function NachUpdateStarten: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:NITCADSTART|0}') = '1');
end;
