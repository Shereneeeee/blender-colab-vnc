# Blender Lite GUI on Google Colab (Fast RealVNC + Pinggy Free)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Shereneeeee/blender-colab-vnc/blob/main/blender_colab_vnc.ipynb)

One-shot Google Colab script that runs a **lightweight, tuned Blender GUI** inside a **low-latency XFCE4 desktop**, accessible from any **RealVNC Viewer** client through a free **Pinggy TCP tunnel** with automatic reconnection.

## Performance & Low-Latency Optimizations

- **Lightweight Blender Startup (`colab_lite.py`):**
  - Disables viewport antialiasing (`viewport_aa = OFF`), anisotropic filtering, translucent region overlap, splash screen, smooth view camera transitions, and Solid-mode shadows/cavity.
  - Caps memory cache (`2048 MB`), undo steps (`24`), undo RAM (`1024 MB`), and disables `.blend` preview thumbnails to stay safe on Colab RAM.
  - Runs Blender with `nice -n 5`, `GALLIUM_DRIVER=llvmpipe`, `LP_NUM_THREADS=$(nproc)`, and `MESA_NO_ERROR=1` so software rendering does not starve `Xvnc` or SSH input handling.
  - Automatically configures Cycles for **CUDA** when an NVIDIA GPU (such as T4) is present.
- **Lean XFCE4 Desktop:**
  - Installed with `--no-install-recommends` to drop unnecessary background services.
  - Compositor, shadows, GTK3 animations, cursor blinking, screensaver, wallpaper images, and Thunar thumbnails (for fast Google Drive browsing) are disabled.
  - Wireframe window move/resize (`box_move` / `box_resize`) prevents full-screen redraw bursts when dragging windows.
- **Tuned TigerVNC + Pinggy SSH Tunnel:**
  - Defaults to `1024x576` (36% fewer pixels than 720p) with `ui_scale = 0.9`, while keeping `-depth 24` for reliable OpenGL/GLX startup.
  - Uses `-CompareFB 1` and configurable `-FrameRate` (default `30` FPS) to reduce Pinggy bufferbloat.
  - SSH disables redundant compression (`Compression=no`), sets `IPQoS=lowdelay`, and prefers fast ciphers (`aes128-gcm@openssh.com`, `chacha20-poly1305@openssh.com`).

## Quick Start

### Option A: Open directly in Google Colab
1. Click the **Open in Colab** badge at the top of this README.
2. *(Optional)* Enable a GPU for faster Cycles rendering via **Runtime -> Change runtime type -> T4 GPU**.
3. Adjust the form options on the right (default: `1024x576`, `30 FPS`, `LIGHTWEIGHT_MODE = True`, password `colab123`).
4. Run the cell (**Play** button) and wait ~2 minutes for setup to finish.

### Option B: Copy-paste manually
1. Open a new notebook in [Google Colab](https://colab.research.google.com/).
2. Paste the contents of [`blender_colab_vnc.py`](./blender_colab_vnc.py) into a single cell and run it.

## Connecting with RealVNC Viewer

1. Copy the address printed in Colab output **without** the `tcp://` prefix (example: `xxxxx-xx-xx-xx-xx.a.free.pinggy.online:37315`).
2. Paste it into **RealVNC Viewer** (Windows, macOS, Linux, or Android) and press Enter.
3. If prompted about an *"Unencrypted connection"*, click **Continue** (traffic is encrypted inside the SSH tunnel to Pinggy).
4. Enter your VNC password (default: `colab123`).

### Recommended RealVNC Viewer Settings for Fastest Response

| Setting | Recommended Value | Why |
| :--- | :--- | :--- |
| **Picture quality** | `Low` or `Medium` (avoid `Automatic`/`High`) | Cuts bandwidth heavily over Pinggy Free |
| **Scaling** | `Scale to fit` or `100%` | Lower client scaling overhead |
| **Expert -> ColorLevel** *(Desktop)* | `rgb222` (fastest) or `full` (better color) | Keeps Blender GLX at 24-bit while sending fewer bytes |

## Important Notes

- **Password Limit:** Standard `VncAuth` uses up to **8 characters** (minimum 6 enforced). Longer passwords are automatically truncated to the first 8 characters.
- **Pinggy Free Limit:** Free anonymous sessions reset every **60 minutes** with a new host/port. Leave the cell running and reconnect with the updated address printed in Colab.
- **Viewport vs. GPU Rendering:** Blender's viewport uses software OpenGL (`llvmpipe`) via `--gpu-backend opengl` for stability on virtual displays; `LIGHTWEIGHT_MODE` automatically sets `SOLID` shading on file load so heavy `MATERIAL`/`RENDERED` scenes don't freeze the UI on open. Switch to **Cycles GPU** for final rendering.
- **Saving Work:** Keep `MOUNT_DRIVE` enabled and save your `.blend` files inside `MyDrive/BlenderProjects`.

## Repository Files

| File | Description |
| :--- | :--- |
| `blender_colab_vnc.ipynb` | Ready-to-run Google Colab notebook with Form GUI enabled |
| `blender_colab_vnc.py` | Standalone optimized one-shot Python script |
| `README.md` | Setup, tuning, and connection guide |
