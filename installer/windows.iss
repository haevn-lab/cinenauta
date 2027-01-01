[Setup]
AppId={{401D963D-081C-41F0-AD95-4A395F86E74F}
AppName=Cinenauta
AppVersion={#AppVersion}
AppPublisher=Cinenauta
AppPublisherURL=https://github.com/haevn-lab/cinenauta
AppUpdatesURL=https://github.com/haevn-lab/cinenauta/releases/latest
AppSupportURL=https://github.com/haevn-lab/cinenauta/issues
DefaultDirName={localappdata}\Programs\Cinenauta
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern
SetupIconFile=..\interface\cinenauta.ico
UninstallDisplayIcon={app}\Cinenauta.exe
AppMutex=Local\Cinenauta.Desktop
OutputDir={#OutputDirectory}
OutputBaseFilename=Cinenauta-v{#AppVersion}-Windows-Setup
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"

[CustomMessages]
ptbr.WebViewError=O instalador não conseguiu configurar o Microsoft Edge WebView2. Verifique a conexão com a internet e tente novamente.
en.WebViewError=Setup could not install Microsoft Edge WebView2. Check your internet connection and try again.
es.WebViewError=No se pudo instalar Microsoft Edge WebView2. Comprueba la conexión a Internet y vuelve a intentarlo.
fr.WebViewError=L’installation de Microsoft Edge WebView2 a échoué. Vérifiez votre connexion Internet et réessayez.
de.WebViewError=Microsoft Edge WebView2 konnte nicht installiert werden. Prüfe die Internetverbindung und versuche es erneut.
it.WebViewError=Impossibile installare Microsoft Edge WebView2. Controlla la connessione a Internet e riprova.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#WebViewBootstrapper}"; DestName: "MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy noencryption

[Icons]
Name: "{userprograms}\Cinenauta"; Filename: "{app}\Cinenauta.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Cinenauta"; Filename: "{app}\Cinenauta.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; Index the installed VLC modules using their final paths and timestamps.
Filename: "{app}\runtime\vlc\vlc-cache-gen.exe"; Parameters: """{app}\runtime\vlc\plugins"""; WorkingDir: "{app}\runtime\vlc"; Flags: runhidden waituntilterminated
Filename: "{app}\Cinenauta.exe"; Description: "{cm:LaunchProgram,Cinenauta}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\updated-version.txt"

[Code]
const
  WebViewKey = 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{401D963D-081C-41F0-AD95-4A395F86E74F}_is1';

var
  IsUpgrade: Boolean;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Previous: String;
  OldVersion, NewVersion: Int64;
begin
  if CurStep = ssInstall then
    IsUpgrade := RegQueryStringValue(HKCU, UninstallKey, 'DisplayVersion', Previous) and
      StrToVersion(Previous, OldVersion) and StrToVersion('{#AppVersion}', NewVersion) and
      (ComparePackedVersion(OldVersion, NewVersion) < 0);
  if (CurStep = ssPostInstall) and IsUpgrade then
    SaveStringToFile(ExpandConstant('{app}\updated-version.txt'), '{#AppVersion}', False);
end;

function HasRuntime(Root: Integer): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(Root, WebViewKey, 'pv', Version) and
    (Trim(Version) <> '') and (Trim(Version) <> '0.0.0.0');
end;

function WebViewInstalled: Boolean;
begin
  Result := HasRuntime(HKLM32) or HasRuntime(HKCU);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ExitCode: Integer;
begin
  Result := '';
  if WebViewInstalled then
  begin
    Log('Microsoft Edge WebView2 Runtime is already installed.');
    Exit;
  end;

  ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
  if Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install',
      ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, ExitCode) then
    Log(Format('Microsoft Edge WebView2 installer returned %d.', [ExitCode]))
  else
    Log(Format('Microsoft Edge WebView2 installer could not start (%d).', [ExitCode]));

  if not WebViewInstalled then
    Result := CustomMessage('WebViewError');
end;
