# Hyrule Warriors Companion — memory map and sources (v1.0.0)

Target build: **1.0.1**, Nintendo title version **v1**, build ID **`815A2C19D1767896`**.
Title ID `0100AE00096EA000`. Do not use these chains on **1.0.0** (BID `0C869F41B8B9175E`); that build has different pointers.

Status key: **verified-source** = a public Switch cheat publishes this pointer chain for this exact BID.
**Likely** = a field taken from a write in that cheat, not from a confirmed live unit or role.
**Derived** = computed only from those reads. No addresses were invented. This companion is read-only and never writes guest memory.

## How Atmosphere chains are expressed in Eden (the trailing `0x0` hop)

Official Atmosphere encoding:

- `580F0000 BASE` → `F = Read64(main + BASE)` (add, then dereference)
- `580F1000 OFF` → `F = Read64(F + OFF)` (add, then dereference)
- `780F0000 OFF` → `F = F + OFF` (no dereference)
- `780F1000 OFF` is treated here as an add-offset unless a live read shows an extra dereference.

Eden’s walker (`ResolvePoint`) is the other way around: the first `ptr` token is the unread base, and each later hop does `address = Read64(address); address += hop.offset`. A chain with N `580F1000` hops therefore needs a trailing `"0x0"` hop so the last offset is actually dereferenced. One-hop chains (`580F0000` then `780F0000`) do not.

This encoding matches the working Cuphead companion. It still needs a live Thor check on this title.

## Live points (declarative)

### HP (visual hearts)

The infinite-HP cheat writes `4800.0f` to three adjacent floats at `+0x44`, `+0x48` and `+0x4C` after `[main+0xC337F0] → +0x10 → +0x0`. Current vs max is not a confirmed read: the module picks among the three (two copies of max plus a lower current, or two current plus a higher max; if they are equal it falls back to max 4800). Hearts are **not** a heart-container count. The HUD draws 10 decorative hearts as `round(20 * hp / max)` half-hearts, clamped 0–20.

| Point | Type | Eden `ptr` (1.0.1) | Source |
|---|---|---|---|
| `hp_a` | f32 | `["main+0xC337F0","0x10","0x0","0x0"]` + `0x44` | verified-source |
| `hp_b` | f32 | same + `0x48` | verified-source |
| `hp_c` | f32 | same + `0x4C` | verified-source |

### Magic and special stocks

Preferred session object `[main+0xC34DD8]+0x8`. The “Inf Magic and Special” cheat writes `0x0101` at `+0x5C` and `0x0303` at `+0x4C`. Each is treated as a u16 current/max byte pair (low byte current, high byte max, with a fallback when the high byte is 0). Special is drawn as three gold stock pips. Packing needs a live check.

| Point | Type | Eden `ptr` (1.0.1) | Source |
|---|---|---|---|
| `magic` | u16 | `["main+0xC34DD8","0x8","0x0"]` + `0x5C` | verified-source |
| `special` | u16 | same + `0x4C` | verified-source |

### KO count

Three published copies. The module prefers session copy C when it is not falling behind the others.

| Point | Type | Eden `ptr` (1.0.1) | Source |
|---|---|---|---|
| `kos_a` | u32 | `["main+0xC44CF0"]` + `0x50A2C` | verified-source (EdiZon 10,000 KOs; `780F1000` treated as add-offset) |
| `kos_b` | u32 | `["main+0xCA37F0"]` + `0x331C0C` | verified-source (second EdiZon copy) |
| `kos_c` | u32 | `["main+0xC34DD8"]` + `0xC4` | verified-source (session “ko 9999”; preferred in-match candidate) |

### Rupees

| Point | Type | Eden `ptr` (1.0.1) | Source |
|---|---|---|---|
| `rupees` | u32 | `["main+0xC337F0"]` + `0xADC74` | verified-source (EdiZon Infinite Rupees, running wallet) |

No trailing `0x0` — this is a one-hop add-offset chain.

### Match timer (hidden until confirmed)

| Point | Type | Eden address (1.0.1) | Source |
|---|---|---|---|
| `timer` | u32 | `main+0xC33798` | likely: “Time is zero” writes 0 here every cheat tick; unit unconfirmed |

The module watches ~2 seconds of samples. A steady delta of 1–6 is treated as seconds; a delta of 40–200 is treated as frames / 60. A stuck-at-0 (or any other pattern) stays hidden. Digital time is `MM:SS` of elapsed match seconds, capped at 99:59. The analog face shows that time as a 12-hour clock (so 22:14 reads as 10:14).

## Match hold, waiting, and reset

The module holds the last good sample. `in_match` is set when HP, magic, special or KOs resolve; after 90 missed ticks (~1.5 s at 60 Hz) it drops to the waiting state and hides the timer.

A new match is detected — and the session is reset — when KOs drop to 0 from 5 or more, when KOs drop by more than half from 10 or more, or when a confirmed timer raw value drops by more than 30 from a previous value above 40. The special-full chime edge is cleared on reset and while the setting is muted.

## Not shown

XP is a verified read but is not on this HUD. Keep / outpost map, combo, weak-point, official damage-taken, heart-container count, and level are not feasible from the published cheat list and are not displayed.

## Credits (cheat-source offsets)

Offsets and pointer chains come from publicly published Atmosphere / EdiZon cheats for this title and build. This companion only reads those addresses; it never writes them. Thank you to the cheat authors and hosts:

- [EdiZon cheat file for BID `815A2C19D1767896`](https://raw.githubusercontent.com/WerWolv/EdiZon_CheatsConfigsAndScripts/master/Cheats/0100AE00096EA000/cheats/815a2c19d1767896.txt) — official EdiZon list used for KOs and rupees (and as a cross-check).
- [tinfoil.media title page](https://tinfoil.media/Title/0100AE00096EA000) — 1.0.1 cheat list, including `[inf link hp]`, `[03# Inf Magic and Special]`, `[04# Time is zero]`, `[06# ko 9999]`.
- [cheatslips named list](https://www.cheatslips.com/game/hyrule-warriors-definitive-edition/1816) — corroborates the same BID set (credits there include uzimakiuchiha, arismendy64, Lionheartwolf, patjenova, Jericoss, xtatu, and others).
- [GBAtemp AMS thread, p.3471](https://gbatemp.net/threads/cheat-codes-ams-and-sx-os-add-and-request.520293/page-3471) — iSharingan’s ported set (used here only as a cross-check; XP is verified but not shown on this HUD).
- [Atmosphere cheat encoding](https://github.com/Atmosphere-NX/Atmosphere/blob/master/docs/features/cheats.md) — how `580F` / `780F` chains are written; Eden’s trailing `0x0` hop is documented in the Cuphead companion’s `TABLES.md`.
