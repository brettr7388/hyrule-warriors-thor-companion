# Hyrule Warriors Companion — Eden Duo package (v1.0.1)

Bottom-screen companion for *Hyrule Warriors: Definitive Edition* (Switch, title `0100AE00096EA000`) on Eden Duo / the AYN Thor. One glanceable parchment page in the style of a gold-rimmed game HUD: ten hearts, a giant KO number, a magic bar, three special stocks, rupees, and a match clock. There is no graph, no keep map, and no XP readout (XP is a verified read, but it is not on this HUD).

**Live values need game update 1.0.1 (BID `815A2C19D1767896`).** On the base game, 1.0.0 (BID `0C869F41B8B9175E`), the companion still loads, but only to show **UPDATE GAME TO 1.0.1**. No public pointer map exists for 1.0.0.

| Path | What |
|---|---|
| [Releases](https://github.com/brettr7388/hyrule-warriors-thor-companion/releases) | install the `0100AE00096EA000-HyruleWarriorsDS-1.0.1.dsmod.zip` asset |
| `dist/0100AE00096EA000-HyruleWarriorsDS-1.0.1.dsmod.zip` | the same package (same bytes as `dist/0100AE00096EA000.dsmod.zip`) |
| `dist/VALIDATION.txt` | validator output for the built zip |
| `INSTALL.md` | install steps |
| `TABLES.md` | pointer chains, derived values, sources, and credits |
| `previews/` | synthetic renders of the live layout |
| `HyruleWarriorsDS/` | package source (`dualscreen/manifest.json`, 1.0.1 data file, `img/`) |
| `src/` | generators, the preview renderer, and the native match module (`src/module/`) |
| `fonts/` and `OFL.txt` | Cinzel (SIL Open Font License) |

## Previews

These are synthetic renders of the packaged layout (not captures from a Thor). The timer is shown only because the warmup confirmed a seconds clock; on device it stays hidden until that check (or a live confirmation) succeeds.

![Full HP — 10 hearts, 724 KOs, full magic, 2 of 3 special stocks, 1,860 rupees, 22:14](previews/01_full_hp.png)

![Low HP — 2 hearts, empty magic, 1 of 3 special stocks](previews/02_low_hp.png)

![Special full — 8.5 hearts, 3 of 3 gold stocks](previews/03_special_full.png)

![Waiting for game — empty hearts and a small status line saying which reads work](previews/04_waiting.png)

![Base game 1.0.0 — update needed](previews/05_update_needed.png)

![Companion offline — Eden's own reason for not starting the module](previews/06_offline.png)

## What changed in 1.0.1

- **Stuck on WAITING FOR GAME.** Companion v1.0.0 let Eden load its module only on game build `815A2C19D1767896`. On any other build, Eden refused the module, nothing could clear the waiting screen, and the page gave no reason. v1.0.1 also loads on the base-game build to say that the game needs its update. It shows a small status line too, so the reason is on screen if it gets stuck again.
- **KO and rupee reads.** Every `580F0000` chain needs a second Eden token, because Eden only dereferences between tokens. KOs and rupees shipped with one token, so they read the pointer slot itself. Atmosphere `780F1000` is a subtraction, so KO copies A and B now subtract their offsets.
- **No settings gear.** The gear and its settings page are gone. The special-full pulse is always on.

## Install

See [INSTALL.md](INSTALL.md). Short version: Eden Duo runtime 18+, game **1.0.1**, copy the zip to the Thor, long-press the game → Add-ons → Install → Dual screen mods, and do not rename the file. There is no settings page. When special fills, the stock tray pulses gold. Eden Duo has no package sound API, so the pulse is visual only.

## Field confidence (HW DE 1.0.1, build 815A2C19D1767896)

| Status | Fields | Source |
|---|---|---|
| **verified-source** | Three adjacent HP floats at `+0x44` / `+0x48` / `+0x4C` after `[main+0xC337F0]→+0x10→+0x0` (cheat writes `4800.0f`). Magic u16 at `[main+0xC34DD8]+0x8 +0x5C` (writes `0x0101`). Special u16 at `+0x4C` (writes `0x0303`). KO copies A/B/C: `[main+0xC44CF0]-0x50A2C` and `[main+0xCA37F0]-0x331C0C` from EdiZon 10,000 KOs (`780F1000` is a subtraction), plus the session copy `[main+0xC34DD8]+0xC4`. Running rupee wallet at `[main+0xC337F0]+0xADC74`. | Public Atmosphere / EdiZon cheats for this exact BID. See `TABLES.md`. |
| **likely** | Match timer at `main+0xC33798` (the “Time is zero” cheat writes 0 here). Unit is unconfirmed, so the clock stays hidden until the module sees clock-like progress. | Same public cheat list. |
| **derived** | 10 hearts as a visual fraction of current/max HP, in half-heart steps. Magic and special unpacked as a current/max byte pair. KO pick prefers session copy C when it is not falling behind. | Module math only, from the reads above. |
| **needs a live Thor check** | Which of the three HP floats is current vs max; magic/special byte packing; which KO copy is the in-match counter; the timer unit. None of the fields has been seen live on a Thor yet. | Not claimed as confirmed reads. |

The companion is read-only: it never writes guest memory. A match resets when KOs drop (to 0 from ≥5, or by more than half from ≥10) or when a confirmed timer jumps backward. After missed reads it shows **WAITING FOR GAME** with a small status line under it, such as `GAME 1.0.1  HP ok  MAG ok  SP no  KO ok  RUP ok  CLK no` (`no` means the chain did not resolve, `bad` means it resolved to an out-of-range value). The line is hidden during a battle. If Eden refused to start the module, the page shows **COMPANION OFFLINE** with Eden's own error text instead.

Art is original (torn parchment, gold frames, faceted rupee, geometric hearts and swords, Cinzel lettering). No Nintendo assets or logos were used. Cinzel is under the [SIL Open Font License](OFL.txt).

## Credits

Pointer chains come from public cheat lists. See the [credits section in TABLES.md](TABLES.md#credits-cheat-source-offsets) for EdiZon, tinfoil.media, cheatslips, GBAtemp, and Atmosphere encoding links, and for the authors named on those lists.

## License

[MIT](LICENSE). Unofficial fan work; not affiliated with Nintendo.

## Rebuild

```
cd src && python3 gen_font.py && python3 gen_assets.py && python3 gen_manifest.py
python3 preview/render.py
cc -std=c11 -O0 -Wall -Wextra -o /tmp/match_test module/match.c module/match_test.c && /tmp/match_test
cc -std=c11 -O0 -Wall -Wextra -o /tmp/module_test module/module_test.c module/match.c && /tmp/module_test
sh build_module.sh
```

Then pack with the Eden Duo dual-screen package builder (the same tool used for the [Cuphead companion](https://github.com/brettr7388/cuphead-thor-companion)):

```
python3 build_dualscreen_package.py \
  --package HyruleWarriorsDS --output dist --version 1.0.1 \
  --name "Hyrule Warriors Companion" --min-runtime 18 \
  --build-id 815A2C19D1767896 --build-id 0C869F41B8B9175E --abi 1 \
  --module android-arm64-v8a=out/android-arm64-v8a.so \
  --module linux-x86_64=out/linux-x86_64.so
```

The Android arm64 module is the one the Thor loads. The Linux x86_64 build is packaged so the same ABI can be checked off-device. Both are built freestanding (no libc) with path prefixes stripped.
