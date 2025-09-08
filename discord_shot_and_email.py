# Example #3
import os
import time
import datetime as dt
import smtplib
import ssl
from email.message import EmailMessage

import win32gui
import win32con
import win32process
from mss import mss
from PIL import Image
import pyautogui
import psutil
from dotenv import load_dotenv

# -----------------------------
# CONFIG
# -----------------------------
load_dotenv()

def require(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise SystemExit(f"Missing required environment variable: {name}. Add it to your .env")
    return v

SMTP_HOST = require("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
EMAIL_FROM = require("EMAIL_FROM")
EMAIL_PASS = require("EMAIL_PASS")
EMAIL_TO   = os.getenv("EMAIL_TO", EMAIL_FROM)
OUT_DIR    = require("OUT_DIR")

# Clean OUT_DIR (strip stray quotes/spaces) and make sure it exists
OUT_DIR = OUT_DIR.strip().strip('"').strip("'")
os.makedirs(OUT_DIR, exist_ok=True)

BRING_TO_FRONT = True
DISCORD_EXE_NAMES = {"Discord", "Discord.exe"}
# -----------------------------


def find_discord_hwnd():
    """Return the first visible top-level window belonging to Discord.exe"""
    target = None

    def enum_handler(hwnd, _):
        nonlocal target
        if target is not None:
            return
        if not win32gui.IsWindowVisible(hwnd):
            return

        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            pname = psutil.Process(pid).name()
        except Exception:
            return

        if pname in DISCORD_EXE_NAMES:
            l, t, r, b = win32gui.GetWindowRect(hwnd)
            if (r - l) > 200 and (b - t) > 200:
                target = hwnd

    win32gui.EnumWindows(enum_handler, None)
    return target


def restore_and_focus(hwnd):
    placement = win32gui.GetWindowPlacement(hwnd)
    show_cmd = placement[1]
    if show_cmd == win32con.SW_SHOWMINIMIZED:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        time.sleep(0.3)
    if BRING_TO_FRONT:
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            time.sleep(0.2)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                pass
    time.sleep(0.3)


def get_window_rect(hwnd):
    return win32gui.GetWindowRect(hwnd)


def scroll_to_latest():
    pyautogui.press("end")
    time.sleep(0.3)


def capture_window(hwnd, out_path):
    l, t, r, b = get_window_rect(hwnd)
    w, h = r - l, b - t
    if w <= 0 or h <= 0:
        raise RuntimeError("Invalid window rect; is Discord visible?")

    with mss() as sct:
        img = sct.grab({"left": l, "top": t, "width": w, "height": h})
        im = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
        im.save(out_path, "PNG")


def send_email_with_attachment(subject, body, file_path):
    msg = EmailMessage()
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg["Subject"] = subject
    msg.set_content(body)

    with open(file_path, "rb") as f:
        data = f.read()
    msg.add_attachment(data, maintype="image", subtype="png",
                       filename=os.path.basename(file_path))

    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx) as server:
        server.login(EMAIL_FROM, EMAIL_PASS)
        server.send_message(msg)


def main():
    hwnd = find_discord_hwnd()
    if not hwnd:
        raise SystemExit("Discord window not found. Make sure Discord app is open.")

    restore_and_focus(hwnd)
    scroll_to_latest()

    # Safe timestamp (no colons, so Windows accepts filename)
    ts = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out_file = os.path.join(OUT_DIR, f"discord_{ts}.png")

    capture_window(hwnd, out_file)
    send_email_with_attachment(
        subject=f"Discord screenshot {ts}",
        body="Attached: latest Discord view.",
        file_path=out_file,
    )
    print(f"Sent {out_file}")


if __name__ == "__main__":
    main()
