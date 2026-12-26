# Blender GUI on Google Colab (RealVNC + Pinggy Free)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Shereneeeee/blender-colab-vnc/blob/main/blender_colab_vnc.ipynb)

One-shot Google Colab script that sets up **Blender** inside a lightweight **XFCE4 desktop GUI**, accessible from any **RealVNC Viewer** client through a free **Pinggy TCP tunnel** with automatic reconnection.

## Features

- **Colab Form GUI** — adjust VNC password, resolution, Blender version, Google Drive mount, and auto-start options without editing code.
- **Easy Desktop Navigation** — full XFCE4 desktop with application menu, file manager (`thunar`), terminal, clipboard sync (`autocutsel`), and ready-made desktop shortcuts:
  - `Blender` (launches with OpenGL backend and `-noaudio`)
  - `Blender Project Folder` (links directly to Google Drive when mounted)
  - `Check GPU & Blender Status`
- **Blender Version Choice** — supports **5.2.6 (LTS - Recommended)** and **5.3.1 (Latest)** downloaded directly from `blender.org`.
- **RealVNC Compatible** — configured with `TigerVNC` + `VncAuth` on `localhost:5901`, tunneled over SSH via Pinggy.
- **Auto-Reconnect Pinggy Free Tunnel** — automatically restarts the TCP tunnel after Pinggy's 60-minute free session limit.

## Quick Start

### Option A: Open directly in Google Colab
1. Click the **Open in Colab** badge at the top of this README.
2. *(Optional)* Enable a GPU for faster Cycles rendering via **Runtime -> Change runtime type -> T4 GPU**.
3. Configure the form options on the right (default VNC password is `colab123`).
4. Run the cell (**Play** button) and wait ~2–3 minutes for setup to finish.

### Option B: Copy-paste manually
1. Open a new notebook in [Google Colab](https://colab.research.google.com/).
2. Paste the contents of [`blender_colab_vnc.py`](./blender_colab_vnc.py) into a single cell and run it.

## Connecting with RealVNC Viewer

1. Copy the address printed in Colab output **without** the `tcp://` prefix (example: `xxxxx-xx-xx-xx-xx.a.free.pinggy.online:37315`).
2. Paste it into the address bar in **RealVNC Viewer** (Windows, macOS, Linux, or Android) and press Enter.
3. If you see an *"Unencrypted connection"* warning, click **Continue** (traffic is still encrypted inside the SSH tunnel to Pinggy).
4. Enter your VNC password (default: `colab123`).

## Important Notes

- **Password Limit:** Standard `VncAuth` uses up to **8 characters** (minimum 6 enforced by the script). Longer passwords are automatically truncated to the first 8 characters.
- **Pinggy Free Limit:** Sessions without a Pinggy account time out every **60 minutes** and receive a new host/port on reconnect. Leave the cell running and use the updated address printed in the output.
- **Viewport vs. GPU Rendering:** The Blender UI runs on software OpenGL (`llvmpipe`) via `--gpu-backend opengl` for stability on virtual VNC displays, so very heavy viewports may feel sluggish. On a **T4 GPU** runtime, you can still accelerate **Cycles renders** in *Edit -> Preferences -> System -> Cycles Render Devices -> CUDA / OptiX*.
- **Saving Work:** Keep `MOUNT_DRIVE` enabled and save your `.blend` files inside `MyDrive/BlenderProjects` so your work survives Colab disconnects.

## Repository Files

| File | Description |
| :--- | :--- |
| `blender_colab_vnc.ipynb` | Ready-to-run Google Colab notebook with Form GUI enabled |
| `blender_colab_vnc.py` | Standalone one-shot Python script |
| `README.md` | Setup and connection guide |
