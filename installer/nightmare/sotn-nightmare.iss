; Instalador Windows do SOTN Online Nightmare, derivado de installer/sotn-coop.iss do upstream.
; (Arquivo em UTF-8 com BOM, para o ISCC ler os acentos.)
;   ISCC /DVersion=x.y.z /DStage=<stage do release> /DOut=<saída> [/DIcon=<ícone .ico do fork>] sotn-nightmare.iss
; O que muda em relação ao original:
; - AppId e pasta padrão próprios: nunca atualiza, move nem desinstala o SOTN Co-op do upstream,
;   e recusa uma pasta que já tenha outra instalação (PrepareToInstall, vale também em /VERYSILENT).
; - Interface em português do Brasil (BrazilianPortuguese.isl vem com o Inno Setup 6).
; - Uma atualização apaga e reinstala app\ e python\ inteiros; data\ (castelos, saves, discos)
;   nunca é tocada, como no original (D196).
; - Grava nightmare-install.json, o mesmo registro do instalador multiplataforma
;   (nightmare_install.py): os dois podem atualizar a mesma pasta.
; - Nenhuma marca gráfica embutida: o ícone só entra se o build passar /DIcon.
#ifndef Version
  #define Version "0.0.0"
#endif
; (um teste pode instalar uma cópia com outro nome, ao lado da do jogador)
#ifndef AppId
  #define AppId "SOTN Online Nightmare"
#endif

[Setup]
AppId={#AppId}
AppName=SOTN Online Nightmare
AppVersion={#Version}
AppPublisher=SOTN Online Nightmare
; (uma atualização vai para a pasta da instalação anterior: UsePreviousAppDir, o padrão do Inno)
DefaultDirName={sd}\Games\sotn-nightmare
DefaultGroupName={#AppId}
PrivilegesRequired=lowest
OutputDir={#Out}
OutputBaseFilename=SOTN-Nightmare-setup-{#Version}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
UninstallDisplayName=SOTN Online Nightmare
#ifdef Icon
SetupIconFile={#Icon}
#endif
InfoBeforeFile={#Stage}\app\LICENSES\README.txt
DisableDirPage=no
DisableReadyPage=yes
ShowLanguageDialog=no

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[InstallDelete]
; O programa sai inteiro antes, para outra versão (mais nova ou mais antiga) não deixar restos.
; data\ fica.
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#Stage}\app\*"; DestDir: "{app}\app"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Stage}\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{app}\SOTN Online Nightmare"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launcher\app.py"""; WorkingDir: "{app}"
Name: "{group}\SOTN Online Nightmare"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launcher\app.py"""; WorkingDir: "{app}"
Name: "{userdesktop}\SOTN Online Nightmare"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launcher\app.py"""; WorkingDir: "{app}"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launcher\app.py"""; WorkingDir: "{app}"; Description: "Abrir o SOTN Online Nightmare"; Flags: postinstall nowait skipifsilent
; Uma atualização silenciosa iniciada pelo launcher: ele abre de novo ao terminar (/NOLAUNCH=1 nos testes)
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launcher\app.py"""; WorkingDir: "{app}"; Flags: nowait skipifnotsilent; Check: Abrir

[UninstallDelete]
; O que rodar o jogo criou dentro do programa (caches do Python). data\ fica, a menos que o
; jogador diga o contrário (abaixo).
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"
Type: files; Name: "{app}\nightmare-install.json"
Type: files; Name: "{app}\Jogar SOTN Nightmare.bat"

[Code]
function Abrir: Boolean;
begin
  Result := ExpandConstant('{param:NOLAUNCH|0}') <> '1';
end;

// Outra instalação nesta pasta (o SOTN Co-op do upstream ou outro programa): o Nightmare não se mistura.
function OutraInstalacao(Dir: String): Boolean;
var
  Registro: AnsiString;
begin
  Dir := AddBackslash(Dir);
  Result := DirExists(Dir + 'app') or DirExists(Dir + 'python') or FileExists(Dir + 'unins000.exe');
  if LoadStringFromFile(Dir + 'nightmare-install.json', Registro) then
    Result := (Pos('"produto": "sotn-online-nightmare"', String(Registro)) = 0) and
              (Pos('"produto":"sotn-online-nightmare"', String(Registro)) = 0);
end;

// A pasta precisa ser uma em que o jogador pode gravar: nenhum direito de administrador é pedido.
function NextButtonClick(CurPageID: Integer): Boolean;
var
  Teste: String;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    if OutraInstalacao(WizardDirValue) then
    begin
      MsgBox('A pasta ' + WizardDirValue + ' já tem outra instalação (provavelmente o SOTN Co-op original). ' +
             'O SOTN Online Nightmare não se mistura com ela: escolha outra pasta.', mbError, MB_OK);
      Result := False;
      exit;
    end;
    Teste := AddBackslash(WizardDirValue) + '.sotn-nightmare-teste-de-gravacao';
    if FileExists(Teste) then
    begin
      Result := False;
      exit;
    end;
    if not (ForceDirectories(WizardDirValue) and SaveStringToFile(Teste, 'ok', False)) then
    begin
      MsgBox('Não é possível gravar em ' + WizardDirValue + '. Escolha uma pasta sua, como C:\Games.', mbError, MB_OK);
      Result := False;
    end
    else
      DeleteFile(Teste);
  end;
end;

// Vale também para instalações silenciosas (/DIR=...), em que a página da pasta não aparece.
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if OutraInstalacao(ExpandConstant('{app}')) then
    Result := 'A pasta ' + ExpandConstant('{app}') + ' já tem outra instalação (provavelmente o SOTN Co-op ' +
              'original). Escolha outra pasta: nada foi alterado.';
end;

// O mesmo registro que o instalador multiplataforma grava (nightmare_install.py).
procedure GravarRegistro;
begin
  SaveStringToFile(ExpandConstant('{app}\nightmare-install.json'),
    '{' + #13#10 +
    '  "produto": "sotn-online-nightmare",' + #13#10 +
    '  "formato": 1,' + #13#10 +
    '  "versao": "{#Version}",' + #13#10 +
    '  "plataforma": "windows",' + #13#10 +
    '  "instalador": "inno"' + #13#10 +
    '}' + #13#10, False);
end;

// Um novo destino nunca apaga uma instalação anterior.
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    GravarRegistro;
end;
