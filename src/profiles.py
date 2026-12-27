"""Read user-editable presets. A muted event must never send a stop command."""

import json

from .output import ROOT

KEYS = (
    "sabre",
    "garra",
    "garra_carregada",
    "execucao",
    "parry",
    "dano_A",
    "dano_B",
    "dano_C",
)


def loadjson(p):
    return json.loads(p.read_text("utf-8-sig"))


def config():
    cfg = loadjson(ROOT / "config/combat.json")
    assert set(cfg) == set(KEYS) | {"desativados"}
    assert type(cfg["desativados"]) == list and set(cfg["desativados"]) <= set(KEYS)
    for k in KEYS:
        l, r, d = cfg[k]
        assert all(type(x) in (float, int) and 0 <= x <= 1 for x in (l, r))
        assert type(d) == int and 15 <= d <= 300
    return {
        k: cfg[k] if k not in cfg["desativados"] else [0, 0, cfg[k][2]] for k in KEYS
    }


PROFILES = ["comum", "chefe"]
DUE = ["TH31CommonDue", "TH31BossDue"]
LOCK = "TH31LockedUntil"


def profiles():
    f = loadjson(ROOT / "config/finishers.json")
    off = f.pop("desativados")
    pena = f.pop("pena")
    l, r, t = pena
    assert all(type(v) in (float, int) and 0 <= v <= 1 for v in [l, r])
    assert type(t) == int and 15 <= t <= 300
    assert set(f) == set(PROFILES) and type(off) == list
    stages = ["preparo", "impacto", "eco"]
    assert set(off) <= (
        {"pena"} | set(PROFILES) | {k + "." + s for k in PROFILES for s in stages}
    )
    for k, d in f.items():
        assert set(d) == set(stages + ["intervalo_ms"])
        assert type(d["intervalo_ms"]) == int and 0 <= d["intervalo_ms"] <= 500
        for s in stages:
            l, r, t = d[s]
            assert all(type(v) in (float, int) and 0 <= v <= 1 for v in [l, r])
            assert type(t) == int and 15 <= t <= 500
            if k in off or k + "." + s in off:
                d[s] = [0, 0, t]
    f["pena"] = [0, 0, pena[2]] if "pena" in off else pena
    return f


def active(p):
    return any(p[:2])
