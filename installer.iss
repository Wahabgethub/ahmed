[Setup]
AppName=Parcel Tracker
AppVersion=1.1
DefaultDirName={autopf}\ParcelTracker
DefaultGroupName=Parcel Tracker
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=ParcelTracker_Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

; Clear the old version's program files (the client's data is stored elsewhere)
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\ParcelTracker\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Dirs]
Name: "{userdocs}\ParcelMatcher Reports"; Flags: uninsneveruninstall

[Icons]
Name: "{autodesktop}\Parcel Tracker"; Filename: "{app}\ParcelTracker.exe"
Name: "{group}\Parcel Tracker"; Filename: "{app}\ParcelTracker.exe"
Name: "{autodesktop}\Parcel Reports"; Filename: "{userdocs}\ParcelMatcher Reports"

[Run]
Filename: "{app}\ParcelTracker.exe"; Description: "Launch Parcel Tracker"; Flags: nowait postinstall skipifsilent
