#@title 🧊 Blender Lite GUI + Fast RealVNC + Pinggy Free { display-mode: "form" }
VNC_PASSWORD = "colab123" #@param {type:"string"}
RESOLUTION = "1024x576 (Fast 16:9)" #@param ["960x540 (Ultra Fast)", "1024x576 (Fast 16:9)", "1280x720 (Balanced)", "1600x900 (Sharp)", "1920x1080 (Heavy)"]
VNC_FPS = "30 (Responsive)" #@param ["20 (Lowest Bandwidth)", "30 (Responsive)", "45 (Smooth)", "60 (Max)"]
BLENDER_VERSION = "5.2.6 (LTS - Recommended)" #@param ["5.2.6 (LTS - Recommended)", "5.3.1 (Latest)"]
LIGHTWEIGHT_MODE = True #@param {type:"boolean"}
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
# 1. Parse options & validate VNC password (VncAuth: max 8 chars)
# ------------------------------------------------------------
res_value = RESOLUTION.split()[0]
fps_value = VNC_FPS.split()[0]
res_w = int(res_value.split("x")[0])
ui_scale = 0.9 if res_w <= 1024 else 1.0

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
    print(f"      GPU detected: {gpu_check.stdout.strip()} (available for Cycles CUDA rendering)")
else:
    print("      No GPU detected (CPU mode). Switch Runtime to T4 GPU for faster Cycles rendering.")

# ------------------------------------------------------------
# 4. Install lean XFCE4 GUI, TigerVNC, OpenSSH & Blender libraries
# ------------------------------------------------------------
print("[3/6] Installing lightweight XFCE4 desktop, TigerVNC, and Blender libraries (~2 min)...")
env = os.environ.copy()
env["DEBIAN_FRONTEND"] = "noninteractive"
env["USER"] = "root"
env["HOME"] = "/root"
env["LOGNAME"] = "root"

packages = [
    "xfce4", "xfce4-terminal", "xfce4-whiskermenu-plugin", "thunar", "mousepad",
    "dbus-x11", "x11-xserver-utils", "tango-icon-theme", "hicolor-icon-theme",
    "fonts-dejavu-core", "autocutsel",
    "tigervnc-standalone-server", "tigervnc-tools", "openssh-client",
    "libgl1", "libegl1", "libglu1-mesa", "libxi6", "libxrender1",
    "libxxf86vm1", "libxfixes3", "libsm6", "libice6", "libxkbcommon0",
    "libfontconfig1", "libxext6", "libx11-6", "wget", "xz-utils",
]
subprocess.run(["apt-get", "update", "-qq"], check=True, env=env)
subprocess.run(
    ["apt-get", "install", "-y", "--no-install-recommends", "-qq"] + packages,
    check=True,
    env=env,
)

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

# Lightweight Blender startup script (disables heavy viewport effects & limits RAM)
lite_script = f"{blender_dir}/colab_lite.py"
with open(lite_script, "w") as f:
    f.write(f"""import os
import bpy
from bpy.app.handlers import persistent


def safe_set(obj, attr, value):
    try:
        setattr(obj, attr, value)
    except Exception:
        pass


def apply_viewport_tweaks():
    wm = getattr(bpy.context, "window_manager", None)
    if not wm:
        return
    for win in getattr(wm, "windows", []):
        screen = getattr(win, "screen", None)
        if not screen:
            continue
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        sh = space.shading
                        safe_set(sh, "type", "SOLID")
                        safe_set(sh, "show_shadows", False)
                        safe_set(sh, "show_cavity", False)
                        safe_set(sh, "show_specular_highlight", False)
                        safe_set(sh, "show_object_outline", True)


def apply_prefs():
    prefs = bpy.context.preferences

    # Cut software OpenGL overhead & unnecessary VNC redraws
    safe_set(prefs.system, "viewport_aa", "OFF")
    safe_set(prefs.system, "anisotropic_filter", "FILTER_0")
    safe_set(prefs.system, "use_region_overlap", False)
    safe_set(prefs.system, "memory_cache_limit", 2048)

    # Snappy UI without transition animations over VNC
    safe_set(prefs.view, "show_splash", False)
    safe_set(prefs.view, "smooth_view", 0)
    safe_set(prefs.view, "ui_scale", {ui_scale})

    # Keep RAM usage safe on Colab
    safe_set(prefs.edit, "undo_steps", 24)
    safe_set(prefs.edit, "undo_memory_limit", 1024)
    safe_set(prefs.filepaths, "save_preview_images", False)

    # Auto-enable CUDA for Cycles if an NVIDIA GPU is present
    if os.path.exists("/dev/nvidia0"):
        try:
            cprefs = prefs.addons["cycles"].preferences
            cprefs.compute_device_type = "CUDA"
            if hasattr(cprefs, "refresh_devices"):
                cprefs.refresh_devices()
            else:
                cprefs.get_devices()
            for dev in cprefs.devices:
                dev.use = (dev.type == "CUDA")
        except Exception:
            pass


@persistent
def on_file_load(*args):
    apply_prefs()
    apply_viewport_tweaks()


apply_prefs()
apply_viewport_tweaks()
if on_file_load not in bpy.app.handlers.load_post:
    bpy.app.handlers.load_post.append(on_file_load)
""")

# GUI wrapper: nice -n 5 keeps Xvnc & SSH responsive while software OpenGL renders
blender_gui_sh = "/usr/local/bin/blender-gui"
if LIGHTWEIGHT_MODE:
    wrapper_body = f"""#!/bin/bash
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
export LP_NUM_THREADS=$(nproc)
export MESA_NO_ERROR=1
exec nice -n 5 {blender_dir}/blender --gpu-backend opengl -noaudio --python {lite_script} "$@"
"""
else:
    wrapper_body = f"""#!/bin/bash
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
exec {blender_dir}/blender --gpu-backend opengl -noaudio "$@"
"""
with open(blender_gui_sh, "w") as f:
    f.write(wrapper_body)
os.chmod(blender_gui_sh, 0o755)
subprocess.run(["ln", "-sf", f"{blender_dir}/blender", "/usr/local/bin/blender"], check=True)

# ------------------------------------------------------------
# 6. Configure low-latency XFCE4 desktop, TigerVNC & shortcuts
# ------------------------------------------------------------
print("[5/6] Configuring low-latency XFCE4 desktop, shortcuts, and TigerVNC...")
vnc_dir = "/root/.vnc"
xfconf_dir = "/root/.config/xfce4/xfconf/xfce-perchannel-xml"
gtk3_dir = "/root/.config/gtk-3.0"
local_bin_dir = "/root/.local/bin"
desktop_dir = "/root/Desktop"
autostart_dir = "/root/.config/autostart"

for d in (vnc_dir, xfconf_dir, gtk3_dir, local_bin_dir, desktop_dir, autostart_dir):
    os.makedirs(d, exist_ok=True)

# Disable XFCE4 compositor, shadows & live-drag redraws (huge VNC win)
with open(f"{xfconf_dir}/xfwm4.xml", "w") as f:
    f.write("""<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="use_compositing" type="bool" value="false"/>
    <property name="box_move" type="bool" value="true"/>
    <property name="box_resize" type="bool" value="true"/>
    <property name="frame_opacity" type="int" value="100"/>
    <property name="show_frame_shadow" type="bool" value="false"/>
    <property name="show_popup_shadow" type="bool" value="false"/>
  </property>
</channel>
""")

# Disable GTK3 animations & cursor blinking
with open(f"{xfconf_dir}/xsettings.xml", "w") as f:
    f.write("""<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0">
  <property name="Net" type="empty">
    <property name="EnableEventSounds" type="bool" value="false"/>
    <property name="EnableInputFeedbackSounds" type="bool" value="false"/>
  </property>
  <property name="Gtk" type="empty">
    <property name="EnableAnimations" type="bool" value="false"/>
    <property name="CursorBlink" type="bool" value="false"/>
  </property>
</channel>
""")

with open(f"{gtk3_dir}/settings.ini", "w") as f:
    f.write("""[Settings]
gtk-enable-animations=0
gtk-cursor-blink=0
""")

# Post-start tuning script (runs inside XFCE D-Bus session)
fast_tune_sh = f"{local_bin_dir}/xfce-fast-tune.sh"
with open(fast_tune_sh, "w") as f:
    f.write("""#!/bin/sh
sleep 2
xfconf-query -c xfwm4 -p /general/use_compositing -s false 2>/dev/null || true
xfconf-query -c xfwm4 -p /general/box_move -s true 2>/dev/null || true
xfconf-query -c xfwm4 -p /general/box_resize -s true 2>/dev/null || true
xfconf-query -c xfwm4 -p /general/show_frame_shadow -s false 2>/dev/null || true
xfconf-query -c xfwm4 -p /general/show_popup_shadow -s false 2>/dev/null || true

# Use solid dark background (zero wallpaper redraw traffic)
for p in $(xfconf-query -c xfce4-desktop -l 2>/dev/null | grep "image-style$"); do
    xfconf-query -c xfce4-desktop -p "$p" -s 0 2>/dev/null || true
done
for p in $(xfconf-query -c xfce4-desktop -l 2>/dev/null | grep "rgba1$"); do
    xfconf-query -c xfce4-desktop -p "$p" -t double -s 0.11 -t double -s 0.11 -t double -s 0.17 -t double -s 1.0 2>/dev/null || true
done

# Disable Thunar thumbnails so Google Drive folders open instantly
xfconf-query -c thunar -p /misc-thumbnail-mode -n -t string -s "THUNAR_THUMBNAIL_MODE_NEVER" 2>/dev/null || true
""")
os.chmod(fast_tune_sh, 0o755)

with open(f"{autostart_dir}/xfce-fast-tune.desktop", "w") as f:
    f.write(f"""[Desktop Entry]
Type=Application
Name=XFCE Fast Tune
Exec=/bin/sh {fast_tune_sh}
Terminal=false
""")

# Set VNC password
passwd_tool = shutil.which("tigervncpasswd") or shutil.which("vncpasswd")
res = subprocess.run(
    [passwd_tool, "-f"],
    input=f"{effective_pw}\n".encode(),
    capture_output=True,
    check=True,
)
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
xset s off -dpms 2>/dev/null || true
xsetroot -solid "#1e1e2e"
autocutsel -fork -s CLIPBOARD 2>/dev/null || true
exec dbus-launch --exit-with-session startxfce4
""")
os.chmod(xstartup_file, 0o755)

# Desktop shortcuts for easy navigation
blender_icon = f"{blender_dir}/blender.svg" if os.path.exists(f"{blender_dir}/blender.svg") else "applications-graphics"
shortcuts = {
    f"{desktop_dir}/Blender.desktop": f"""[Desktop Entry]
Type=Application
Name=Blender {ver} (Lite)
Comment=Launch Blender GUI with lightweight optimizations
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
Name=Check GPU & RAM Status
Comment=Inspect GPU, RAM, and Blender version
Exec=xfce4-terminal --hold -e "bash -c 'nvidia-smi || true; echo; free -h; echo; blender --version'"
Icon=utilities-system-monitor
Terminal=false
""",
}

for path, content in shortcuts.items():
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, 0o755)

# Autostart Blender when desktop opens
autostart_blender = f"{autostart_dir}/blender.desktop"
if AUTO_OPEN_BLENDER:
    with open(autostart_blender, "w") as f:
        f.write(f"""[Desktop Entry]
Type=Application
Name=Blender AutoStart
Exec=sh -c "sleep 3 && /usr/local/bin/blender-gui"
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
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{ssh_dir}/id_ed25519"],
        check=True,
    )

# Stop any existing VNC session on :1, then start tuned TigerVNC on port 5901
# NOTE: -depth 24 is kept for reliable Blender GLX/OpenGL startup.
subprocess.run(["tigervncserver", "-kill", ":1"], env=env, capture_output=True)

base_vnc_cmd = [
    "tigervncserver", ":1",
    "-xstartup", xstartup_file,
    "-geometry", res_value,
    "-depth", "24",
    "-dpi", "96",
    "-localhost", "yes",
    "-SecurityTypes", "VncAuth",
    "-rfbauth", passwd_file,
]

tuned_flags = []
xvnc_bin = shutil.which("Xtigervnc") or shutil.which("Xvnc")
if xvnc_bin:
    help_proc = subprocess.run([xvnc_bin, "-help"], capture_output=True, text=True)
    help_text = (help_proc.stdout or "") + (help_proc.stderr or "")
    if "CompareFB" in help_text:
        tuned_flags += ["-CompareFB", "1"]
    if "FrameRate" in help_text:
        tuned_flags += ["-FrameRate", fps_value]

vnc_proc = subprocess.run(base_vnc_cmd + tuned_flags, env=env, capture_output=True, text=True)
if vnc_proc.returncode != 0 and tuned_flags:
    print("[INFO] Optional TigerVNC tuning flags were not accepted; falling back to default flags.")
    subprocess.run(base_vnc_cmd, check=True, env=env)
elif vnc_proc.returncode != 0:
    print(vnc_proc.stdout, vnc_proc.stderr)
    raise subprocess.CalledProcessError(vnc_proc.returncode, base_vnc_cmd)

# ------------------------------------------------------------
# 7. Start low-latency Pinggy Free TCP tunnel (auto-reconnects)
# ------------------------------------------------------------
print("[6/6] Starting low-latency Pinggy Free tunnel...")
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
            "-o", "Compression=no",
            "-o", "IPQoS=lowdelay",
            "-o", "Ciphers=aes128-gcm@openssh.com,chacha20-poly1305@openssh.com,aes128-ctr",
            "-o", "TCPKeepAlive=yes",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=3",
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
                print("\n" + "=" * 64)
                print(f"  READY! CONNECTION #{attempt} (Pinggy Free - 60 min timeout)")
                print("=" * 64)
                print(f"  RealVNC Viewer Address : {addr}")
                print(f"  VNC Password           : {effective_pw}")
                print(f"  Resolution / FPS       : {res_value} @ {fps_value} FPS")
                print(f"  Lightweight Mode       : {'ON' if LIGHTWEIGHT_MODE else 'OFF'}")
                print(f"  Project Folder         : {project_dir}")
                print("=" * 64)
                print("  Tip: In RealVNC Viewer set Picture Quality = Low or Medium")
                print("       for the fastest response over Pinggy.")
                print("  Copy the address WITHOUT 'tcp://'. Keep this cell running.\n")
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
