[Setup]
AppId=CungHocCungVui
AppName=Cung Hoc Cung Vui
AppVersion={#AppVersion}
DefaultDirName={code:ExistingDirectory}
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=CungHocCungVui-Update-{#BaseVersion}-to-{#AppVersion}
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
UninstallLogMode=append

@FILES@

[Code]
const
  InstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\CungHocCungVui_is1';
var
  InstallDirectory: String;

function ExistingDirectory(Param: String): String;
begin
  Result := InstallDirectory;
end;

function HasHash(Path, Expected: String): Boolean;
begin
  Result := False;
  if FileExists(Path) then
    Result := CompareText(GetSHA256OfFile(Path), Expected) = 0;
end;

@CHECKS@

function InitializeSetup(): Boolean;
var
  InstalledVersion: String;
begin
  Result := False;
  if not RegQueryStringValue(HKCU, InstallKey, 'DisplayVersion', InstalledVersion) or
     not RegQueryStringValue(HKCU, InstallKey, 'InstallLocation', InstallDirectory) or
     (InstallDirectory = '') or (InstalledVersion <> '{#BaseVersion}') then
  begin
    MsgBox('This update requires an installed version {#BaseVersion}.', mbError, MB_OK);
    Exit;
  end;
  InstallDirectory := RemoveBackslashUnlessRoot(InstallDirectory);
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if CompareText(RemoveBackslashUnlessRoot(WizardDirValue), InstallDirectory) <> 0 then
    Result := 'The update must target the existing installation directory.'
  else if not CheckBase(InstallDirectory) then
    Result := 'The installed files differ from the original build. Use the full setup.';
end;
