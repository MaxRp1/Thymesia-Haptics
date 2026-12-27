# Runtime path and local reconstruction

`build.py → profiles → contacts + reactions + sequence → regression → pak.verify → output`

The builder reads uncompressed resources from the installed Steam archive. It checks supported resource hashes before applying edition-specific offsets. No engine SDK or extracted asset is bundled. Do not run optimized Python. Assertions enforce structural checks.

| Module | Responsibility |
|---|---|
| `discovery`, `pak` | Resolve explicit root, environment or Steam libraries. Verify local block hashes and rebuild sibling entries with a deterministic v11 index. |
| `binary`, `asset`, `vm` | Inspect names, imports and exports. Recalculate sizes, preload dependencies and jumps. Serialized field paths and runtime instruction widths differ. |
| `contacts`, `reactions` | Preserve the original attack body and extend its return path. Check parry and reaction call sites separately. |
| `sequence` | Select an execution presentation and schedule the echo using transient deadlines. |
| `regression` | Interpret the inserted conditions and compare expected requests with generated calls. |
| `launcher/Sessao.cs` | Forward Steam arguments to the expected game executable. Set `SDL_JOYSTICK_HIDAPI_PS4_RUMBLE=1` only on the child process. The public version checks for Steam context without embedding an app number and omits the old diagnostic executable mode. |

## Event contract

- Local attacker, valid enemy and confirmed damage are required at the contact filter. A tag selects at most one contact effect. `garra_carregada` is the plunder family, not every long claw attack. `pena` covers ranged hits with the feather marker, not every feather-related move.
- Parry and incoming damage follow existing game call sites. A, B and C represent reaction groups, not a damage scale. Unknown reactions are not assigned new pulses.
- The presentation selects preparation. Impact requires execution type and positive execution damage in addition to the target checks. A mark or death alone is insufficient. The boss interface selects a separate profile. An interrupted presentation may stop after preparation.
- The actor update checks real time once per frame. It clears a due echo before sending the request and skips a stale echo more than 150 ms late. A temporary contact lock suppresses duplicate attack pulses. Incoming hits and parries retain their own paths.

## Configuration

Use triples `[heavy, light, milliseconds]`. Both powers range from 0 to 1. Combat and feather durations range from 15 to 300 ms. Finisher stages allow 15 to 500 ms. `intervalo_ms` allows 0 to 500 ms. In `combat.json`, `execucao` is the master gate. In `finishers.json`, mute `comum`, `chefe`, `pena` or individual stages such as `comum.preparo`, `chefe.impacto` or `comum.eco` via `desativados`.

## Evidence and limits

Synthetic tests exercise archive integrity, control flow, profiles and pulse calls. The local integration run checks 101 action rows across four attack conditions and 32 boolean combinations, totaling 12,928 cases plus sequence checks. Default outputs matched the three campaign packages byte for byte. The maintainer confirmed ordinary finishers and ranged hits, including silent misses. Four common sequences were observed in diagnostic sessions. No boss-specific physical timing measurement is claimed. Recheck after game updates. Never force unsupported offsets or combine packages replacing the same resources.
