"""Interpret emitted operations against synthetic states and local action tables."""

import re
from itertools import product

from .binary import get, read_i32
from .pak import i32


def actual_tags():
    for a in (
        "Saber",
        "Claw",
        "Parry",
        "Feather",
        "PlagueWeapon",
        "Execution",
        "SaberSP",
    ):
        n = "SAD_Player_" + a
        ns, _, _, c, _ = get(n)
        tag = next(i for i, x in enumerate(ns) if x.startswith("AttackTag_"))
        for m in re.finditer(re.escape(i32(tag) + i32(0)), c):
            p = m.start()
            assert (
                ns[read_i32(c, p + 8)] == "ArrayProperty"
                and ns[read_i32(c, p + 24)] == "NameProperty"
            )
            yield (
                a,
                ns[read_i32(c, p - 8)],
                tuple(
                    ns[read_i32(c, p + 37 + j * 8)] for j in range(read_i32(c, p + 33))
                ),
            )


def simulate(
    vm,
    harm,
    player,
    valid,
    enemy,
    manager,
    tags,
    kind,
    hp,
    state=None,
    pc=4427,
    now=1,
    boss=False,
):
    if state is None:
        state = {}
    temp = {"HasDamage?": harm, "HitData": "hit", "AttackData": "attack"}
    calls = []

    def var(x):
        assert x[0] == 0 and x[1][0] in (68, 32, 15) and x[1][1][1] == 0
        return x[1][1][0]

    def val(x):
        op = x[0]
        if op == 1:
            key = x[1][1][0]
            if key == "CacheExecutionTarget":
                return "target" if valid else None
            if key == "OwnerCharacter":
                return "self" if player else "other"
            return state.get(key, 0)
        if op == 0:
            return temp[var(x)]
        if op in (29, 30, 36):
            return x[1]
        if op == 23:
            return "self"
        if op == 32:
            return x[1]
        if op == 33:
            return x[1][0]
        if op == 66:
            if x[1][0] == -474:
                assert val(x[2]) == "hit" and x[1][1][0].startswith("HitCharacter_")
                return "target" if valid else None
            if x[1][1][0].startswith("AttackType_"):
                return kind
            if x[1][1][0].startswith("HPDamageExecution_"):
                return hp
            assert (
                x[1][0] == -471
                and x[1][1][0].startswith("AttackTag_")
                and val(x[2]) == "attack"
            )
            return tags
        if op == 104:
            if x[1] == -481:
                return now
            if x[1] in (-255, -442):
                assert val(x[2]) == "target" and val(x[3]) in (-483, -56)
                return boss
            if x[1] == -223:
                return val(x[2]) >= val(x[3])
            if x[1] == -197:
                return val(x[2]) + val(x[3])
            if x[1] == -179:
                return "self"
            if x[1] == -441:
                return val(x[2]) == val(x[3])
            if x[1] == -212:
                return val(x[2]) is not None
            if x[1] == -209:
                return val(x[2]) == val(x[3])
            if x[1] == -221:
                return val(x[2]) > val(x[3])
            args = [val(j) for j in x[2:]]
            if x[1] == -180:
                assert args == ["self", 0]
                return "self" if player else "other"
            if x[1] == -213:
                return args[0] == args[1]
            if x[1] == -258:
                return args[0] is not None
        if op == 25:
            receiver = val(x[1])
            call = x[3]
            if call[:2] == (28, -188):
                assert receiver == -305
                return val(call[3]) in val(call[2])
            assert call[0] == 69
            fn = call[1][0]
            if fn == "IsEnemy":
                assert (
                    receiver == -75
                    and val(call[2]) == "target"
                    and val(call[3]) == "self"
                )
                temp[var(call[4])] = enemy
            elif fn == "GetInputManager":
                assert receiver in (-476, -432) and val(call[2]) == "self"
                temp[var(call[3])] = "manager" if manager else None
            else:
                assert receiver == "manager" and fn == "DoRumbleController"
                calls.append(tuple(round(val(j), 5) for j in call[2:]))
            return
        raise ValueError(x)

    for _ in range(100):
        x, pc = vm.instructions[pc]
        if x[0] == 4:
            return calls
        if x[0] == 6:
            pc = x[1]
        elif x[0] == 7:
            if not val(x[2]):
                pc = x[1]
        elif x[0] in (15, 20):
            if x[-2][0] == 1:
                state[x[-2][1][1][0]] = val(x[-1])
                continue
            name = var(x[-2])
            assert name in ("Temp_name_Variable", "CallFunc_Array_Contains_ReturnValue")
            temp[name] = val(x[-1])
        else:
            val(x)
    raise ValueError("loop")


def run(v, cfg):
    count = 0
    for source, name, tags in actual_tags():
        for kind, hp in [(0, 0), (4, 0), (4, 1), (2, 1)]:
            k = None
            if kind == 4:
                k = "execucao" if hp else None
            elif "Saber" in tags:
                k = "sabre"
            elif "Claw" in tags:
                k = "garra"
            elif "Feather" in tags:
                k = "pena"
            elif set(tags) & {"ClawPlunderLeft", "ClawPlunderRight", "ClawPlunder"}:
                k = "garra_carregada"
            for flags in product((False, True), repeat=5):
                calls = simulate(v, *flags, tags, kind, hp)
                expected = []
                if k and all(flags) and any(cfg[k][:2]):
                    a, b, d = cfg[k]
                    expected = [(round(a, 5), round(b, 5), d / 1000)]
                assert calls == expected, (name, flags, calls, expected)
                count += 1
    print(count, "casos")


def sequence(v, tick, prep, cfg, prof):
    def expected(p):
        return [(round(p[0], 5), round(p[1], 5), p[2] / 1000)] if any(p[:2]) else []

    run(v, {**cfg, "pena": prof["pena"], "execucao": prof["comum"]["impacto"]})
    for boss in (False, True):
        p = prof["chefe" if boss else "comum"]

        def sim(vm, pc, now, state, player=True, valid=True, kind=4, boss=boss):
            return simulate(
                vm,
                True,
                player,
                valid,
                True,
                True,
                ["Saber"],
                kind,
                1,
                state,
                pc,
                now,
                boss,
            )

        assert not sim(prep, 1288, 1, {})
        assert not sim(prep, 5384, 1, {}, False)
        assert not sim(prep, 5384, 1, {}, True, False)
        assert sim(prep, 5384, 1, {}) == expected(p["preparo"])
        due = 3 + (p["impacto"][2] + p["intervalo_ms"]) / 1000
        for late in [False, True]:
            st = {}
            assert not sim(tick, 33, 1, st)
            assert sim(v, 4427, 3, st) == expected(p["impacto"])
            if expected(p["impacto"]) or expected(p["eco"]):
                assert not sim(v, 4427, 3.005, st)
                assert not sim(v, 4427, 3.005, st, kind=0)
            assert not sim(tick, 33, due - 0.001, st)
            assert sim(tick, 33, due + (0.3 if late else 0.001), st) == (
                [] if late else expected(p["eco"])
            )
            assert not sim(tick, 33, due + 0.4, st)
            assert sim(v, 4427, due + 1, st, kind=0) == expected(cfg["sabre"])
    print("Sequencias OK")
