"""Parry and incoming damage. Validate call sites before changing constants."""

import collections
import re
import struct

from .binary import get, names, read_i32, sha
from .pak import extract, files, i32
from .profiles import KEYS
from .vm import VM

ORIG = {
    "Parry": (
        "15d279e0b623cd64b9fa2ca9cad5fc89eca3619edd08be583d8acca87554689d",
        "2b4a6086cbc35e01f0fc869070a439428778838eb5512052cb842f977b27178d",
    ),
    "Hurt": (
        "ecd4f9aa73326ca4bcde858ee5419e82f7fed6cf550f0041f334622f5cf019d4",
        "e148aeca978857fc0eeb103136aa6f31724ee175ae3bd7b5c8a501ff7ca078fd",
    ),
}
BASE = {
    "parry": (0.2, 0.5, 0.2),
    "dano_A": (0.5, 1, 0.4),
    "dano_B": (1, 1, 0.5),
    "dano_C": (0, 1, 0.2),
}
BRANCH = {
    588: ["HurtS", "HurtM", "HurtL"],
    690: ["HurtXL", "HurtSpecial", "HurtKnockBack", "HurtKnockDown", "HurtKnockUp"],
    792: ["HurtBounce"],
}


def check_routes(ns, im, c):
    # Nine NotEqual_NameName calls followed by JumpIfNot. Offsets are VM addresses.
    assert ns[im[98][5]] == "NotEqual_NameName"
    assert struct.unpack_from("<II", c, 12573) == (892, 1084)
    found = collections.defaultdict(list)
    for i in range(9):
        at = 12696 + 72 * i
        assert c[at + 18 : at + 23] == b"\x68" + struct.pack("<i", -99)
        assert ns[struct.unpack_from("<i", c, at + 28)[0]] == "HurtName"
        assert c[at + 40] == 33 and c[at + 49 : at + 51] == bytes([22, 7])
        target = struct.unpack_from("<I", c, at + 51)[0]
        found[target].append(ns[struct.unpack_from("<I", c, at + 41)[0]])
    assert dict(found) == BRANCH
    assert c[13662:13665] == bytes([4, 11, 83])
    for at in (13344, 13450, 13556):
        assert c[at : at + 5] == b"\x06" + struct.pack("<I", 889)


def patch(values):
    results = {}
    report = {}
    for kind, sums in ORIG.items():
        name = "SkillData_Saber_" + kind
        (key,) = [k for k in files if k.endswith("/" + name + ".uexp")]
        asset = extract(key[:-4] + "uasset")
        src = extract(key)
        assert (sha(asset), sha(src)) == sums, (
            "Build diferente. Nenhuma instalação permitida."
        )
        ns, im, ex, c, obj = get(name)
        assert src == c and ns.count("DoRumbleController") == 1
        fn = "Event_OnParryV2" if kind == "Parry" else "RumbleGamePad"
        (row,) = [x for i, x in enumerate(ex) if obj(i + 1) == fn]
        first = row[8] - len(asset)
        last = first + row[7]
        if kind == "Hurt":
            check_routes(ns, im, c)
        signature = b"\x45" + struct.pack("<ii", ns.index("DoRumbleController"), 0)
        sites = [m.start() for m in re.finditer(re.escape(signature), src)]
        ids = ["parry"] if kind == "Parry" else ["dano_A", "dano_B", "dano_C"]
        assert sites == ([26123] if kind == "Parry" else [13425, 13531, 13637])
        buf = bytearray(src)
        allowed = set()
        for event, at in zip(ids, sites):
            assert first <= at and at + 25 <= last and src[at + 24] == 22
            offsets = []
            for j, value in enumerate(values[event]):
                p = at + 10 + 5 * j
                assert src[p - 1] == 30 and src[p : p + 4] == struct.pack(
                    "<f", BASE[event][j]
                )
                struct.pack_into("<f", buf, p, value)
                allowed.update(range(p, p + 4))
                offsets.append(p)
            report[event] = {
                "funcao": fn,
                "offsets_uexp": offsets,
                "valores": values[event],
            }
        diff = {i for i, (a, b) in enumerate(zip(src, buf)) if a != b}
        assert len(buf) == len(src) and diff <= allowed
        results[key] = bytes(buf)
    return results, report


def mute(entries, name, i, sz, skip):
    (key,) = [k for k in entries if k.endswith("/" + name + ".uexp")]
    a = extract(key[:-4] + "uasset")
    ns = list(names(a))
    q = read_i32(a, 61) + 104 * (i - 1)
    c = bytearray(entries[key])
    start = read_i32(a, q + 36) - len(a) + sz + 8
    raw = c[start : start + read_i32(c, start - 4)]
    v = VM(bytes(raw), ns)
    for ip in skip:
        op, n = v.instructions[ip]
        assert op[3][1][0] == "DoRumbleController" and n - ip == 51
        o = v.expressions[ip][0]
        end = v.expressions[n][0]
        # Jump over the disabled call. Unreachable padding preserves archive and VM widths.
        pad = (
            b"\x06"
            + i32(n)
            + raw[o + 1 : o + 18]
            + b"\x21"
            + i32(ns.index("None"))
            + i32(0)
            + b"\x0b" * 24
        )
        assert len(pad) == end - o
        raw[o:end] = pad
    w = VM(bytes(raw), ns)
    assert w.pc == v.pc
    for ip, val in v.instructions.items():
        if ip not in skip:
            assert w.instructions[ip] == val
    c[start : start + len(raw)] = raw
    entries[key] = bytes(c)


def reactions(cfg):
    hurt, _ = patch(
        {k: (l, r, d / 1000) for k, (l, r, d) in cfg.items() if k in KEYS[4:]}
    )
    if not any(cfg["parry"][:2]):
        mute(hurt, "SkillData_Saber_Parry", 15, 5626, [2947])
    skip = [ip for k, ip in zip(KEYS[5:], [634, 736, 838]) if not any(cfg[k][:2])]
    if skip:
        mute(hurt, "SkillData_Saber_Hurt", 9, 381, skip)
    return hurt
