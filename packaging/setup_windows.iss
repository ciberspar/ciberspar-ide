[Setup]
AppName=Ciberspar IDE
AppVersion=1.0.0
AppPublisher=Ciberspar
DefaultDirName={autopf}\Ciberspar IDE
DefaultGroupName=Ciberspar IDE
DisableDirPage=no
OutputBaseFilename=Ciberspar-IDE-Windows-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "..\dist\CibersparIDE\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Ciberspar IDE"; Filename: "{app}\CibersparIDE.exe"
Name: "{autodesktop}\Ciberspar IDE"; Filename: "{app}\CibersparIDE.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CibersparIDE.exe"; Description: "Ejecutar Ciberspar IDE ahora"; Flags: nowait postinstall skipifsilent
