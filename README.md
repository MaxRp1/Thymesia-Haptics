# Thymesia Haptics

[Português brasileiro](README.pt-BR.md)

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/) [![Windows](https://img.shields.io/badge/Windows-x64-0078D4)](docs/architecture.md) [![UE](https://img.shields.io/badge/UE-4.27-343434)](docs/architecture.md) [![Tests](https://github.com/MaxRp1/Thymesia-Haptics/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/MaxRp1/Thymesia-Haptics/actions/workflows/test.yml)

**Combat feedback for Thymesia on PC.** The DualShock 4 worked in other games, yet most impacts in Thymesia were hard to feel. This project gives hits, deflections and finishers distinct tactile patterns.

The Python builder reads a local game archive and generates three override packages. It follows Unreal Engine 4.27 combat events. Saber, claw and ranged feather pulses require confirmed damage to an enemy. Swinging at empty space should stay silent.

| Event | Heavy / light | Duration |
|---|---|---|
| Saber | 35% / 65% | 100 ms |
| Claw | 65% / 55% | 150 ms |
| Plunder claw | 90% / 80% | 230 ms |
| Ranged feather | 35% / 60% | 110 ms |
| Parry | 40% / 100% | 85 ms |
| Incoming damage A, B, C | 85% / 75% | 220 ms |

Finisher preparation follows the selected presentation. Damage triggers the main impact. The actor update schedules one echo without blocking gameplay. The common profile uses a 100 ms lead-in, 300 ms impact, 60 ms gap and 200 ms echo. The boss profile uses 140, 400, 75 and 280 ms respectively. **The boss route has simulation coverage only.**

## Graphical installer

Close the game and run **Haptics.cmd** or `python haptics_gui.py` from this folder. The local interface is in Brazilian Portuguese. It requires Windows x64, Python 3.11+ and the .NET Framework 4.x x64 C# compiler. Check the detected folder, adjust the effects and choose **Instalar Haptics**. Save your old Steam launch options and paste the command shown by the installer.

Use one installation method at a time. The GUI uses its own launcher folder. **Desfazer instalação** restores the previous packages. Restore your Steam launch options manually. See the [Portuguese guide](GUI.md) for backup details.

## Manual installation

Use Windows x64, a legitimate copy of the supported Steam release, Python 3.11+ without `-O` and the .NET Framework 4.x x64 C# compiler for the launcher. Python needs no external packages. Gameplay testing used a DualShock 4 over Bluetooth with Steam Input. The game supplies SDL2.

1. Close the game. In PowerShell at the repository root run `python build.py --reference`. If Steam detection fails, add `--game "<game folder>"` or set `THYMESIA_DIR` to the folder containing `PlagueProject`.
2. Run `.\launcher\build.ps1`. Save previous overrides and launch options separately. Check for other mods replacing the same Blueprints.
3. Copy the following files from `build/` into the game's `PlagueProject/Content/Paks/`.

- `Thymesia_Contatos_998_P.pak`
- `Thymesia_Execucoes_997_P.pak`
- `Thymesia_Haptics_999_P.pak`

4. Create `Thymesia-Haptics` beside `PlagueProject.exe` and copy `build/Sessao.exe` into it. In the Steam launch options for this game enter `"<game folder>\Thymesia-Haptics\Sessao.exe" %command%` using the actual location. The launcher sets an SDL hint only for the child process. The build tools do not edit Steam Input.
5. Launch from Steam with vibration enabled. Compare a miss, a hit, a ranged feather and a parry. The public launcher was compiled and checked without launching a game session. The campaign used the earlier launcher.

## Configuration and removal

Edit `config/combat.json` and `config/finishers.json`. Each triple specifies heavy and light power from 0 to 1, then milliseconds. Add `"pena"` or `"chefe.eco"` to `desativados` in the second file to mute those events. Rebuild with `python build.py` without `--reference` and replace the three packages while the game is closed.

To uninstall, close the game, remove only the three listed files, restore previous Steam launch options and remove your copy of the launcher. Preserve other mods and original packages.

## Limitations and troubleshooting

If feedback is missing, check the connection, battery, Steam Input, in-game vibration and launcher path. If L1 throws a feather, inspect the per-game mapping. L1 should send LB and L2 should send LT. On integrity errors stop and check the supported release. Some long claw moves share the regular claw tag. Echo timing depends on frame updates. USB and other controllers were not independently validated in this revision.

## Testing and contributing

Run `python -m unittest discover -s tests -v` at the repository root. The CI workflow runs synthetic tests. Integration checks require local inputs and `--reference`. The maintainer reports an approximately 20-hour campaign with both mods and all achievements. That experience does not establish compatibility with every build or controller.

See [architecture](docs/architecture.md), [contributing](CONTRIBUTING.md), [changes](CHANGELOG.md) and [distribution scope](docs/rights.md). Use invented examples in public reports and tests.

## Credits

An independent maintainer project. OpenAI Codex assisted with analysis, programming, review and documentation. The maintainer directed the work and performed gameplay tests. Thymesia was developed by OverBorder Studio and published by Team17. This project is unofficial and has no endorsement from the rights holders. Original code is available under the [MIT license](LICENSE).
