; Instagram Koleksiyon Yöneticisi - Inno Setup kurulum betiği
; Derleme: python build_installer.py (sürüm /DAppVersion ile gelir)

#ifndef AppVersion
  #error AppVersion tanımlı değil: python build_installer.py ile derle
#endif

#define MyAppName "Instagram Koleksiyon Yöneticisi"
#define MyAppExeName "InstagramKoleksiyonYoneticisi.exe"
#define MyAppDir "..\dist\InstagramKoleksiyonYoneticisi"
#define MyAppUrl "https://github.com/Yusufygc/Instagram_Koleksiyon_Yonetimi"

[Setup]
; AppId SABİT: değişirse sonraki sürüm üstüne yazmaz, ikinci kurulum olur
AppId={{6F1B7C0E-6D9E-4E3E-9C3B-6C4B3B5A9F21}
AppName={#MyAppName}
AppVersion={#AppVersion}
AppVerName={#MyAppName} {#AppVersion}
AppPublisherURL={#MyAppUrl}
AppSupportURL={#MyAppUrl}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Yönetici izni istemez: güncelleme sessiz çalışır ve derleme denemesi yapılabilir
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
; Güncellemede çalışan uygulama kapatılır; yeniden açmayı [Run] yapar
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
; Sürümlü ad: güncelleyici bu deseni arar
OutputBaseFilename=InstagramKoleksiyonYoneticisi-Setup-{#AppVersion}
SetupIconFile=..\assets\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; GroupDescription: "Ek simgeler:"; Flags: unchecked

[InstallDelete]
; Inno yalnızca üzerine yazar. Silinmezse yeni sürümde olmayan modüller ve eski
; paket klasörleri kalır; uygulama yanlış sürümü okuyabilir.
Type: filesandordirs; Name: "{app}\_internal"; Check: IsPreviousInstall
; Eski sürümlerin QML önbelleği (uygulama artık önbellek yazmaz)
Type: filesandordirs; Name: "{localappdata}\InstagramKoleksiyonYoneticisi\cache\qmlcache"

[Files]
Source: "{#MyAppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Lisans metinleri ve bildirimler (Qt/LGPL)
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\lgpl-3.0.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "..\licenses\gpl-3.0.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
; Uygulama içi güncelleme (/SILENT) sonrası uygulama kendiliğinden açılır
Filename: "{app}\{#MyAppExeName}"; Flags: nowait; Check: RelaunchAfterUpdate

; Kullanıcı verisi (%LOCALAPPDATA%\InstagramKoleksiyonYoneticisi) kaldırıcıyla SİLİNMEZ.

[Code]
{ Seçilen klasör bizim kurulumumuz değilse içindeki hiçbir şey silinmez. }
function IsPreviousInstall: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\{#MyAppExeName}'));
end;

function HasParam(const Name: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), Name) = 0 then
    begin
      Result := True;
      Exit;
    end;
end;

{ /SILENT (güncelleme) yeniden açar; /VERYSILENT (derleme denemesi) açmaz. }
function RelaunchAfterUpdate: Boolean;
begin
  Result := WizardSilent and not HasParam('/VERYSILENT');
end;

var
  DepsPage: TWizardPage;
  DepsInfoLabel: TNewStaticText;
  CBTesseract, CBFFmpeg: TNewCheckBox;

function IsWinGetAvailable(): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec('cmd.exe', '/c where winget >nul 2>nul', '', SW_HIDE,
    ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

procedure InitializeWizard;
begin
  DepsPage := CreateCustomPage(wpSelectTasks, 'Ek Bileşenler (İsteğe Bağlı)',
    'Metin tanıma (OCR) özelliği için gerekli programlar');

  DepsInfoLabel := TNewStaticText.Create(DepsPage);
  DepsInfoLabel.Parent := DepsPage.Surface;
  DepsInfoLabel.AutoSize := False;
  DepsInfoLabel.WordWrap := True;
  DepsInfoLabel.Width := DepsPage.SurfaceWidth;
  DepsInfoLabel.Height := ScaleY(70);
  DepsInfoLabel.Caption :=
    'Uygulama bu ikisi olmadan da tam çalışır; yalnızca gönderi/video ' +
    'içindeki yazıyı tanıma (OCR) özelliği için gereklidirler. ' +
    'winget üzerinden otomatik kurulmalarını isteyebilir ya da daha sonra ' +
    'kendiniz kurabilirsiniz.';

  CBTesseract := TNewCheckBox.Create(DepsPage);
  CBTesseract.Parent := DepsPage.Surface;
  CBTesseract.Caption := 'Tesseract OCR''i şimdi kur (görsellerden metin tanımak için)';
  CBTesseract.Top := DepsInfoLabel.Top + DepsInfoLabel.Height + ScaleY(8);
  CBTesseract.Width := DepsPage.SurfaceWidth;
  CBTesseract.Checked := True;

  CBFFmpeg := TNewCheckBox.Create(DepsPage);
  CBFFmpeg.Parent := DepsPage.Surface;
  CBFFmpeg.Caption := 'ffmpeg''i şimdi kur (videodan kare yakalamak için)';
  CBFFmpeg.Top := CBTesseract.Top + CBTesseract.Height + ScaleY(8);
  CBFFmpeg.Width := DepsPage.SurfaceWidth;
  CBFFmpeg.Checked := True;

  if not IsWinGetAvailable() then
  begin
    CBTesseract.Enabled := False;
    CBFFmpeg.Enabled := False;
    CBTesseract.Caption := CBTesseract.Caption + ' (winget bulunamadı)';
    CBFFmpeg.Caption := CBFFmpeg.Caption + ' (winget bulunamadı)';
  end;
end;

procedure InstallOptionalDependency(const PackageId, DisplayName: String);
var
  ResultCode: Integer;
begin
  if not Exec('winget',
    'install --id ' + PackageId + ' -e --accept-package-agreements --accept-source-agreements',
    '', SW_SHOWNORMAL, ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
    MsgBox(DisplayName + ' kurulumu tamamlanamadı. Daha sonra elle kurabilirsiniz.',
      mbInformation, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  { Sessiz kurulumda (güncelleme, deneme) başka program kurulmaz. }
  if (CurStep = ssPostInstall) and not WizardSilent then
  begin
    if CBTesseract.Enabled and CBTesseract.Checked then
      InstallOptionalDependency('UB-Mannheim.TesseractOCR', 'Tesseract OCR');
    if CBFFmpeg.Enabled and CBFFmpeg.Checked then
      InstallOptionalDependency('Gyan.FFmpeg', 'ffmpeg');
  end;
end;
