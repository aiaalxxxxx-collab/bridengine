""""Windows Build — flet build + Inno Setup installer."""
import subprocess, os, shutil

class WindowsBuilder:
    def __init__(self, app_name="BridNet", version="1.0.0"):
        self.app_name = app_name
        self.version = version

    def build_exe(self):
        cmd = ["flet", "build", "windows", "--product", self.app_name, "--build-version", self.version]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0

    def create_installer_script(self):
        iss = f"""
[Setup]
AppName={self.app_name}
AppVersion={self.version}
DefaultDirName={{autopf}}\{self.app_name}
DefaultGroupName={self.app_name}
OutputBaseFilename={self.app_name}Setup-{self.version}
Compression=lzma
SolidCompression=yes

[Files]
Source: "build\windows\*"; DestDir: "{{app}}"; Flags: recursesubdirs

[Icons]
Name: "{{group}}\{self.app_name}"; Filename: "{{app}}\{self.app_name}.exe"
Name: "{{commondesktop}}\{self.app_name}"; Filename: "{{app}}\{self.app_name}.exe"
"""
        with open("installer.iss", "w") as f:
            f.write(iss)
        return "installer.iss"
