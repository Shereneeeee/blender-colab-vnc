#@title 🧊 Blender GUI + RealVNC + Pinggy Free (One-Shot) { display-mode: "form" }
VNC_PASSWORD = "colab123" #@param {type:"string"}
RESOLUTION = "1280x720" #@param ["1024x768", "1280x720", "1600x900", "1920x1080"]
BLENDER_VERSION = "5.2.6 (LTS - Recommended)" #@param ["5.2.6 (LTS - Recommended)", "5.3.1 (Latest)"]
MOUNT_DRIVE = True #@param {type:"boolean"}
AUTO_OPEN_BLENDER = True #@param {type:"boolean"}
AUTO_RECONNECT_PINGGY = True #@param {type:"boolean"}

import os
import re
import time
import shutil
import subprocess
from pathlib import Path

# ------------------------------------------------------------
# 1. Validate VNC password (VncAuth supports up to 8 characters)
# ------------------------------------------------------------
effective_pw = VNC_PASSWORD.strip()[:8]
if len(effective_pw) < 6:
    raise ValueError("VNC password must be at least 6 characters (maximum 8 characters).")
if len(VNC_PASSWORD.strip()) > 8:
    print(f"[INFO] VncAuth uses only the first 8 characters. Effective password: '{effective_pw}'")

# ------------------------------------------------------------
# 2. Optional: Mount Google Drive to keep .blend files safe
# ------------------------------------------------------------
project_dir = "/content/BlenderProjects"
if MOUNT_DRIVE:
    try:
        from google.colab import drive
        if not os.path.ismount("/content/drive"):
            print("[1/6] Mounting Google Drive...")
            drive.mount("/content/drive")
        project_dir = "/content/drive/MyDrive/BlenderProjects"
    except Exception as e:
        print(f"[WARNING] Failed to mount Drive ({e}). Using local directory instead.")
os.makedirs(project_dir, exist_ok=True)

# ------------------------------------------------------------
# 3. Check Colab GPU availability
# ------------------------------------------------------------
print("[2/6] Checking GPU...")
gpu_check = subprocess.run(
    ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
    capture_output=True,
    text=True,
)
if gpu_check.returncode == 0 and gpu_check.stdout.strip():
    print(f"      GPU detected: {gpu_check.stdout.strip()} (available for Cycles rendering)")
else:
    print("      No GPU detected (CPU mode). Switch Runtime to T4 GPU for faster rendering.")

# ------------------------------------------------------------
# 4. Install XFCE4 GUI, TigerVNC, OpenSSH & Blender dependencies
# ------------------------------------------------------------
print("[3/6] Installing XFCE4 desktop, TigerVNC, and Blender libraries (~2-3 minutes)...")
env = os.environ.copy()
env["DEBIAN_FRONTEND"] = "noninteractive"
env["USER"] = "root"
env["HOME"] = "/root"
env["LOGNAME"] = "root"

packages = [
    "xfce4", "xfce4-terminal", "xfce4-whiskermenu-plugin", "thunar", "mousepad",
    "dbus-x11", "x11-xserver-utils", "tango-icon-theme", "autocutsel",
    "tigervnc-standalone-server", "tigervnc-tools", "openssh-client",
    "libgl1", "libegl1", "libglu1-mesa", "libxi6", "libxrender1",
    "libxxf86vm1", "libxfixes3", "libsm6", "libice6", "libxkbcommon0",
    "libfontconfig1", "mesa-utils", "wget", "xz-utils",
]
subprocess.run(["apt-get", "update", "-qq"], check=True, env=env)
subprocess.run(["apt-get", "install", "-y", "-qq"] + packages, check=True, env=env)

# ------------------------------------------------------------
# 5. Download & install official Blender release from blender.org
# ------------------------------------------------------------
ver = "5.2.6" if BLENDER_VERSION.startswith("5.2.6") else "5.3.1"
branch = "Blender5.2" if ver.startswith("5.2") else "Blender5.3"
blender_url = f"https://download.blender.org/release/{branch}/blender-{ver}-linux-x64.tar.xz"
blender_dir = "/opt/blender"

if not os.path.exists(f"{blender_dir}/blender") or not os.path.exists(f"{blender_dir}/.ver_{ver}"):
    print(f"[4/6] Downloading & extracting Blender {ver} (~385 MB)...")
    archive_path = f"/tmp/blender-{ver}.tar.xz"
    subprocess.run(["wget", "-q", "--show-progress", "-O", archive_path, blender_url], check=True)
    shutil.rmtree(blender_dir, ignore_errors=True)
    os.makedirs(blender_dir, exist_ok=True)
    subprocess.run(["tar", "-xf", archive_path, "--strip-components=1", "-C", blender_dir], check=True)
    os.remove(archive_path)
    Path(f"{blender_dir}/.ver_{ver}").touch()
else:
    print(f"[4/6] Blender {ver} is already installed, skipping download.")

# GUI wrapper (software OpenGL + OpenGL backend + disable audio)
blender_gui_sh = "/usr/local/bin/blender-gui"
with open(blender_gui_sh, "w") as f:
    f.write(f"""#!/bin/bash
export LIBGL_ALWAYS_SOFTWARE=1
exec {blender_dir}/blender --gpu-backend opengl -noaudio "$@"
""")
os.chmod(blender_gui_sh, 0o755)
subprocess.run(["ln", "-sf", f"{blender_dir}/blender", "/usr/local/bin/blender"], check=True)

# ------------------------------------------------------------
# 6. Configure TigerVNC (RealVNC compatible) & desktop shortcuts
# ------------------------------------------------------------
print("[5/6] Configuring XFCE4 desktop, shortcuts, and VNC server...")
vnc_dir = "/root/.vnc"
os.makedirs(vnc_dir, exist_ok=True)

# Set VNC password
passwd_tool = shutil.which("tigervncpasswd") or shutil.which("vncpasswd")
res = subprocess.run([passwd_tool, "-f"], input=f"{effective_pw}\n".encode(), capture_output=True, check=True)
passwd_file = f"{vnc_dir}/passwd"
with open(passwd_file, "wb") as f:
    f.write(res.stdout)
os.chmod(passwd_file, 0o600)

# XFCE4 startup script
xstartup_file = f"{vnc_dir}/xstartup"
with open(xstartup_file, "w") as f:
    f.write("""#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
export XDG_CURRENT_DESKTOP=XFCE
export XDG_SESSION_TYPE=x11
[ -r "$HOME/.Xresources" ] && xrdb "$HOME/.Xresources"
xsetroot -solid "#1e1e2e"
autocutsel -fork &
exec dbus-launch --exit-with-session startxfce4
""")
os.chmod(xstartup_file, 0o755)

# Desktop shortcuts for easier navigation
desktop_dir = "/root/Desktop"
autostart_dir = "/root/.config/autostart"
os.makedirs(desktop_dir, exist_ok=True)
os.makedirs(autostart_dir, exist_ok=True)

blender_icon = f"{blender_dir}/blender.svg" if os.path.exists(f"{blender_dir}/blender.svg") else "applications-graphics"
shortcuts = {
    f"{desktop_dir}/Blender.desktop": f"""[Desktop Entry]
Type=Application
Name=Blender {ver}
Comment=Launch Blender GUI
Exec=/usr/local/bin/blender-gui
Icon={blender_icon}
Terminal=false
Categories=Graphics;3DGraphics;
""",
    f"{desktop_dir}/Project-Folder.desktop": f"""[Desktop Entry]
Type=Application
Name=Blender Project Folder
Comment=Open .blend files and render output folder
Exec=thunar "{project_dir}"
Icon=folder
Terminal=false
""",
    f"{desktop_dir}/Check-GPU.desktop": """[Desktop Entry]
Type=Application
Name=Check GPU & Blender Status
Comment=Inspect VRAM / GPU and Blender version
Exec=xfce4-terminal --hold -e "bash -c 'nvidia-smi; echo; blender --version'"
Icon=utilities-system-monitor
Terminal=false
""",
}

for path, content in shortcuts.items():
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, 0o755)

# Autostart Blender when the desktop session opens
autostart_blender = f"{autostart_dir}/blender.desktop"
if AUTO_OPEN_BLENDER:
    with open(autostart_blender, "w") as f:
        f.write(f"""[Desktop Entry]
Type=Application
Name=Blender AutoStart
Exec=sh -c "sleep 4 && /usr/local/bin/blender-gui"
Icon={blender_icon}
Terminal=false
""")
elif os.path.exists(autostart_blender):
    os.remove(autostart_blender)

# Generate a passwordless SSH key so Pinggy never prompts for credentials
ssh_dir = "/root/.ssh"
os.makedirs(ssh_dir, exist_ok=True)
os.chmod(ssh_dir, 0o700)
if not os.path.exists(f"{ssh_dir}/id_ed25519"):
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{ssh_dir}/id_ed25519"], check=True)

# Stop any existing VNC session on :1, then start TigerVNC on port 5901
subprocess.run(["tigervncserver", "-kill", ":1"], env=env, capture_output=True)
subprocess.run([
    "tigervncserver", ":1",
    "-xstartup", xstartup_file,
    "-geometry", RESOLUTION,
    "-depth", "24",
    "-localhost", "yes",
    "-SecurityTypes", "VncAuth",
    "-rfbauth", passwd_file,
], check=True, env=env)

# ------------------------------------------------------------
# 7. Start Pinggy Free TCP tunnel (auto-reconnects after 60-min timeout)
# ------------------------------------------------------------
print("[6/6] Starting Pinggy Free tunnel...")
ansi_escape = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")
tcp_pattern = re.compile(r"tcp://([a-zA-Z0-9.\-]+:\d+)")

attempt = 0
try:
    while True:
        attempt += 1
        cmd = [
            "ssh", "-p", "443",
            "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null",
            "-o", "ServerAliveInterval=30",
            "-o", "ExitOnForwardFailure=yes",
            "-R0:localhost:5901",
            "tcp@free.pinggy.io",
        ]
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        printed = False
        for raw_line in proc.stdout:
            line = ansi_escape.sub("", raw_line).strip()
            match = tcp_pattern.search(line)
            if match and not printed:
                addr = match.group(1)
                print("\n" + "=" * 62)
                print(f"  READY! CONNECTION #{attempt} (Pinggy Free - 60 min timeout)")
                print("=" * 62)
                print(f"  RealVNC Viewer Address : {addr}")
                print(f"  VNC Password           : {effective_pw}")
                print(f"  Project Folder         : {project_dir}")
                print("=" * 62)
                print("  Note: Copy the address WITHOUT 'tcp://'. Keep this cell running.")
                print("  Press the Stop button on the cell to shut down the tunnel.\n")
                printed = True
        proc.wait()
        if not AUTO_RECONNECT_PINGGY:
            print("[INFO] Pinggy tunnel stopped.")
            break
        print("[INFO] Pinggy tunnel disconnected (likely 60-minute limit). Reconnecting in 5 seconds...")
        time.sleep(5)
except KeyboardInterrupt:
    print("\n[INFO] Stopping Pinggy tunnel...")
    try:
        proc.terminate()
    except Exception:
        pass
    print("[INFO] VNC server is still running in the background. Re-run the cell to reconnect.")
