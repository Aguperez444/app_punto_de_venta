; Script de Inno Setup 6 para generar el instalador Windows (Setup_APP_FARMACIA.exe)
; Permite instalar:
;   - Cliente de Escritorio (Tkinter) en las 4 PCs (Windows 10 / Windows 11)
;   - Opcionalmente el Servidor API REST (FastAPI) + scripts PowerShell en la PC Principal
; Además solicita la IP fija de la PC Principal durante la instalación y genera client_defaults.json.

#define MyAppName "APP_FARMACIA"
#define MyAppVersion "2.1.0"
#define MyAppPublisher "APP_FARMACIA"
#define MyAppExeName "APP_FARMACIA.exe"

[Setup]
AppId={{8E9B7F42-5C31-4B61-9B9A-6E1A2F4D9C10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist\installer
OutputBaseFilename=Setup_APP_FARMACIA_{#MyAppVersion}
SetupIconFile=..\app\infrastructure\resources\static\program_icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Types]
Name: "client"; Description: "PC Cliente (Solo aplicación de escritorio Tkinter)"
Name: "server"; Description: "PC Principal / Servidor (Cliente + API FastAPI + Scripts PowerShell)"
Name: "custom"; Description: "Instalación personalizada"; Flags: iscustom

[Components]
Name: "client"; Description: "Aplicación de Escritorio (Cliente Tkinter)"; Types: client server custom; Flags: fixed
Name: "server"; Description: "Servidor API REST (FastAPI) + Scripts de Red/Backup Windows 10"; Types: server

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Cliente Tkinter compilado por PyInstaller
Source: "..\dist\APP_FARMACIA\*"; DestDir: "{app}\client"; Components: client; Flags: ignoreversion recursesubdirs createallsubdirs

; Servidor API REST compilado por PyInstaller + scripts PowerShell (solo en PC Principal)
Source: "..\dist\APP_FARMACIA_API\*"; DestDir: "{app}\api"; Components: server; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\scripts\windows\*"; DestDir: "{app}\scripts\windows"; Components: server; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\.env.example"; DestDir: "{app}\api"; Components: server; Flags: ignoreversion
Source: "..\docs\INSTALACION_WINDOWS_LAN.md"; DestDir: "{app}\docs"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\client\{#MyAppExeName}"; WorkingDir: "{app}\client"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\client\{#MyAppExeName}"; WorkingDir: "{app}\client"; Tasks: desktopicon

[Run]
Filename: "{app}\client\{#MyAppExeName}"; WorkingDir: "{app}\client"; Description: "Abrir {#MyAppName} ahora"; Flags: nowait postinstall skipifsilent

[Code]
var
  NetworkPage: TInputQueryWizardPage;

procedure InitializeWizard;
begin
  NetworkPage := CreateInputQueryPage(
    wpSelectTasks,
    'Conexión a la PC Principal (Red Local)',
    'Configure la IP de la PC que aloja PostgreSQL y FastAPI en el local.',
    'Si esta es una PC Cliente, ingrese la IP fija de la PC Principal (ej: 192.168.1.100). ' +
    'Si esta es la PC Principal, puede escribir localhost o su IP fija. ' +
    'Estos datos se precargarán al abrir la aplicación por primera vez.'
  );
  NetworkPage.Add('IP de la PC Principal:', False);
  NetworkPage.Add('Puerto PostgreSQL:', False);
  NetworkPage.Add('Nombre de la Base de Datos:', False);
  NetworkPage.Add('Usuario PostgreSQL:', False);
  NetworkPage.Add('Puerto API FastAPI:', False);

  NetworkPage.Values[0] := '192.168.1.100';
  NetworkPage.Values[1] := '5432';
  NetworkPage.Values[2] := 'farmacia';
  NetworkPage.Values[3] := 'farmacia';
  NetworkPage.Values[4] := '8000';
end;

function EscapeJsonString(const S: string): string;
begin
  Result := S;
  StringChangeEx(Result, '\', '\\', True);
  StringChangeEx(Result, '"', '\"', True);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  JsonContent: string;
  TargetFile: string;
begin
  if CurStep = ssPostInstall then
  begin
    JsonContent :=
      '{' + #13#10 +
      '  "pg_host": "' + EscapeJsonString(Trim(NetworkPage.Values[0])) + '",' + #13#10 +
      '  "pg_port": "' + EscapeJsonString(Trim(NetworkPage.Values[1])) + '",' + #13#10 +
      '  "pg_db": "' + EscapeJsonString(Trim(NetworkPage.Values[2])) + '",' + #13#10 +
      '  "pg_user": "' + EscapeJsonString(Trim(NetworkPage.Values[3])) + '",' + #13#10 +
      '  "api_port": "' + EscapeJsonString(Trim(NetworkPage.Values[4])) + '"' + #13#10 +
      '}' + #13#10;
    TargetFile := ExpandConstant('{app}\client\client_defaults.json');
    SaveStringToFile(TargetFile, JsonContent, False);
  end;
end;
