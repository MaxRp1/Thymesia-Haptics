"""Build three verified patches locally. No installation or game writes."""

import argparse
from pathlib import Path

from src import pak
from src.contacts import OUT
from src.discovery import locate
from src.output import emit
from src.profiles import PROFILES, active, config, profiles
from src.reactions import reactions
from src.regression import sequence
from src.sequence import character, preparation


def generate():
    cfg, prof = config(), profiles()
    if not active(cfg["execucao"]):
        for key in PROFILES:
            for phase in ("preparo", "impacto", "eco"):
                prof[key][phase] = [0, 0, prof[key][phase][2]]
    contacts, attack, tick = character(cfg, prof)
    intro, prepare = preparation(prof)
    sequence(attack, tick, prepare, cfg, prof)
    entries = reactions(cfg)
    events = pak.build(entries)
    pak.verify(events, entries)
    return {
        OUT: contacts,
        "Thymesia_Haptics_999_P.pak": events,
        "Thymesia_Execucoes_997_P.pak": intro,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path)
    parser.add_argument(
        "--reference", action="store_true", help="Require exact campaign output"
    )
    args = parser.parse_args()
    pak.load(locate(args.game))
    emit(generate(), args.reference)


if __name__ == "__main__":
    main()
