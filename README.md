# clash-royale-autoplay

Pixel-only Clash Royale bot (SM-X115 / Android 15 / game v17.456). Reads the screen with numpy,
decides with a **versioned strategy**, injects absolute touches over a persistent uiautomator2 socket.

## v1.0.0 — timer-push

No unit sensing. Sends Giant when elixir crosses the threshold, cycles the cheapest card at the cap.

Result: it deploys reliably but never defends, so it lost every regulation match.

Strategy parameters live in `autoplay/strategy.py` and export to `strategies/vX.Y.Z.json`.
