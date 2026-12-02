# clash-royale-autoplay

Pixel-only Clash Royale bot (SM-X115 / Android 15 / game v17.456). Reads the screen with numpy,
decides with a **versioned strategy**, injects absolute touches over a persistent uiautomator2 socket.

## Strategies

| version | name | what changed | measured |
|---|---|---|---|
| v1.0.0 | timer-push | no sensing; Giant on threshold, cycle at cap | lost every regulation match |
| **v2.0.0** | defend-first | **+ unit sensing** (moving HP bars, static suppression) and threat-routed defence | reached **overtime**, 8 defensive deploys/match |

## How it sees

| signal | method | accuracy |
|---|---|---|
| elixir | pink pixels on row y=1312, x 85..751, 666 px = 10 | ±0.5 |
| hand cards | 8-bit RGB histogram per slot vs 8 deck templates | self-check 1.000; margin +0.15…+0.41 |
| enemy units | team-colour masks → long-thin HP bars → static suppression | 0 false positives over 33 frames |
| navigation | local Vision OCR | no network |

Static suppression: a bar quantised to `(x//12, y//8)` seen in >=4 frames is scenery; units move every
frame. `h<=3` slivers are UI trim.
