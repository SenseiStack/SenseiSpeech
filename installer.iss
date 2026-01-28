; SenseiSpeech Installer Script
; Requires Inno Setup 6.x (free download from jrsoftware.org)

#define MyAppName "SenseiSpeech"
#define MyAppVersion "1.0"
#define MyAppPublisher "Some Dude Who Couldn't Stop Talking"
#define MyAppURL "https://github.com/sensispeech"
#define MyAppExeName "SenseiSpeech.exe"

[Setup]
AppId={{8F4E9A3B-C5D2-4E7F-B1A8-9D6C2E5F3A4B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=installer_output
OutputBaseFilename=SenseiSpeech_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
LicenseFile=
InfoBeforeFile=

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
WelcomeLabel1=Welcome to the Speech-to-Text Revolution
WelcomeLabel2=This wizard will install [name] on your computer.%n%nWARNING: Once installed, you may never type again. Your keyboard will collect dust. Your fingers will become soft and useless. You'll start talking to your computer in public and people will judge you.%n%nClick Next to accept your fate.
FinishedHeadingLabel=Installation Complete. Your Keyboard is Now Obsolete.
FinishedLabelNoIcons=Setup has finished installing [name] on your computer.%n%nYour journey to becoming "that person who talks to their computer" begins now.%n%nRemember: Mumbling counts as input. Choose your words wisely.
ClickFinish=Click Finish to exit Setup and start pretending you're in a sci-fi movie.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startupicon"; Description: "Start with Windows (recommended for maximum laziness)"; GroupDescription: "Startup Options:"

[Files]
Source: "dist\SenseiSpeech.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall (Betrayal)"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SenseiSpeech"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpWelcome then
  begin
    // Easter egg: Show a message when proceeding from welcome
    // MsgBox('Bold choice. Let''s do this.', mbInformation, MB_OK);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // Installation complete
  end;
end;
