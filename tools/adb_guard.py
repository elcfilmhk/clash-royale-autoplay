"""Keep the tablet reachable: wait for ADB, then make the link robust in one pass.

Why this exists: one `adb tcpip 5555` left `persist.adb.tcp.port` set on the tablet, so `adbd` kept binding to
the network and the USB ADB interface (0xFF/0x42/0x01) stayed published but dead — `adb devices` empty while
`ioreg` still showed the interface. This script clears that the moment a device appears, and sets the device-side
settings that stopped the tablet locking itself mid-series.

    python tools/adb_guard.py            # wait (default 15 min) then configure
    python tools/adb_guard.py --timeout 0   # wait forever, e.g. started before toggling USB debugging

What it leaves behind on the device:
  persist.adb.tcp.port = ""              -> next reboot starts adbd in USB mode
  stay_on_while_plugged_in = 7           -> screen never sleeps while charging
  screen_off_timeout = 1800000           -> 30 min
And on the Mac: nothing persistent, so it is safe to run repeatedly.
"""
import argparse
import os
import subprocess
import sys
import time

SERIAL = os.environ.get("CRA_SERIAL", "R83W90N98RB")
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "adb-guard.log")


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


def devices():
    out = subprocess.run(["adb", "devices"], capture_output=True, text=True).stdout
    rows = [l.split() for l in out.splitlines()[1:] if l.strip()]
    return {r[0]: r[1] for r in rows if len(r) >= 2}


def sh(*args, timeout=30):
    return subprocess.run(["adb", "-s", SERIAL, *args], capture_output=True, text=True, timeout=timeout)


def configure():
    """Run once a device is online. Returns True if the device answered."""
    log(f"device online: {SERIAL}")
    try:
        log("adb usb -> " + (sh("usb").stdout.strip() or "ok"))
    except Exception as e:
        log(f"adb usb failed: {e}")
    for prop, val, label in (("persist.adb.tcp.port", "", "clear tcpip persistence"),
                             ("global stay_on_while_plugged_in", "7", "stay awake while charging"),
                             ("system screen_off_timeout", "1800000", "screen timeout 30 min")):
        cmd = ["shell", "settings", "put"] + prop.split() + [val] if prop.startswith(("global", "system")) \
            else ["shell", "setprop", prop, val]
        try:
            r = sh(*cmd)
            log(f"{label}: {(r.stderr or r.stdout).strip() or 'ok'}")
        except Exception as e:
            log(f"{label} failed: {e}")
    try:
        model = sh("shell", "getprop", "ro.product.model").stdout.strip()
        st = sh("shell", "settings", "get", "global", "stay_on_while_plugged_in").stdout.strip()
        log(f"verify: model={model} stay_on={st}")
        return model == "SM-X115"
    except Exception as e:
        log(f"verify failed: {e}")
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout", type=int, default=900, help="seconds to wait (0 = forever)")
    ap.add_argument("--once", action="store_true", help="configure only if already online, do not wait")
    a = ap.parse_args()

    t0 = time.time()
    while True:
        d = devices()
        if d.get(SERIAL) == "device":
            if configure():
                log("guard: done — safe to run the bot")
                return 0
            log("guard: configured but verification failed; retrying")
        elif SERIAL in d:
            log(f"device state is {d[SERIAL]} (waiting for authorization)")
        if a.once:
            log("guard: --once and device not ready")
            return 1
        if a.timeout and time.time() - t0 > a.timeout:
            log("guard: timed out waiting for the device")
            return 1
        time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
