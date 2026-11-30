[Setup]
AppId=CungHocCungVui
AppName=Cung Hoc Cung Vui
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\CungHocCungVui
DefaultGroupName=Cung Hoc Cung Vui
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=CungHocCungVui-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Cung Hoc Cung Vui"; Filename: "{app}\CungHocCungVui.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\CungHocCungVui.exe"; Description: "Mo Cung Hoc Cung Vui"; Flags: nowait postinstall skipifsilent
