[Setup]
AppName=Parcel Tracker
AppVersion=1.0
DefaultDirName={autopf}\ParcelTracker
DefaultGroupName=Parcel Tracker
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=ParcelTracker_Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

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
