"""Schedule one-shot echoes on the actor clock, without blocking the gameplay thread."""

from .asset import Asset, nameentry
from .binary import byname, float32, names, read_i32, sha, write_i32
from .contacts import ADDED, Code, bases, create
from .pak import extract, files, i32
from .profiles import DUE, KEYS, LOCK, PROFILES, active
from .vm import VM


def objfield(a, ref):
    return (
        a.name("ObjectProperty")
        + a.name("TH31Manager")
        + i32(1)
        + i32(1)
        + i32(8)
        + bytes(10)
        + a.name("None")
        + bytes(1)
        + i32(ref)
    )


def script(a, j, at):
    b = a.blobs[j]
    r = b[at + 8 : -12]
    v = VM(r, a.ns)
    assert (
        len(r) == read_i32(b, at + 4)
        and v.pc == read_i32(b, at)
        and r[-3:] == b"\x04\x0b\x53"
    )
    return r, v


def change(a, j, at, before, extra, pc, temp=0):
    b = a.blobs[j]
    h = bytearray(b[:at])
    if temp:
        write_i32(h, 20, read_i32(b, 20) + 1)
        h += objfield(a, temp)
    r = before + extra + b"\x04\x0b\x53"
    a.blobs[j] = bytes(h) + i32(pc + 3) + i32(len(r)) + r + b[-12:]
    return script(a, j, len(h))[1]


def fl(v):
    return b"\x1e" + float32(v)


def native(i, *args):
    return b"\x68" + i32(i) + b"".join(args) + b"\x16"


class Emit(Code):
    def __init__(self, a, j, pc, clock=0):
        super().__init__()
        self.start = self.pc = pc
        self.a = a
        self.j = j
        self.clock = clock

    def prop(self, s, owner=172):
        return i32(1) + self.a.name(s) + i32(owner)

    def state(self, s):
        return b"\x01" + self.prop(s)

    def now(self):
        return native(self.clock, b"\x17")

    def expr(self, b):
        t = VM(b + b"\x53", self.a.ns)
        self.put(b, t.pc - 1)

    def test(self, label, b):
        self.jump(label)
        self.expr(b)

    def set(self, s, value):
        self.expr(b"\x0f" + self.prop(s) + self.state(s) + value)

    def pulse(self, p, fail="end"):
        if not active(p):
            return
        a = self.a
        sd = self.j == 15
        utils, valid = (-432, -212) if sd else (-476, -258)
        tmp = b"\x00" + self.prop(ADDED[0] if self.j == 68 else "TH31Manager", self.j)
        self.expr(
            b"\x19\x20"
            + i32(utils)
            + i32(24)
            + bytes(8)
            + b"\x45"
            + a.name("GetInputManager")
            + b"\x17"
            + tmp
            + b"\x16"
        )
        self.test(fail, native(valid, tmp))
        self.expr(
            b"\x19"
            + tmp
            + i32(29)
            + bytes(8)
            + b"\x45"
            + a.name("DoRumbleController")
            + fl(p[0])
            + fl(p[1])
            + fl(p[2] / 1000)
            + b"\x16"
        )

    def finish(self):
        self.mark("end")
        return self.done()[0], self.pc


def character(cfg, prof):
    opts = {k: cfg[k] for k in KEYS[:4]}
    opts["execucao"] = [0, 0, 300]
    e = create(opts)
    a = Asset(e)
    a.need(
        68, -305, -104, -188, -476, -45, -86, -75, -213, -180, -258, -209, -221, -105
    )
    clock = a.imp("GetRealTimeSeconds", -103)
    pkg = a.imp("/Game/GameAsset/BP/Character/Enemy/I_BossBase", 0, "Package")
    boss = a.imp("I_BossBase_C", pkg, "BlueprintGeneratedClass", "/Script/Engine")
    a.need(68, clock, -103, -255, -108, boss, -197, -221, -105)
    a.need(32, clock, -103, -476, -45, -258, -108, -86, -221, -223, -197, -105)
    # Append non-serialized, zero-initialized transient floats to the class.
    cls = bytearray(a.blobs[172])
    assert (
        read_i32(cls, 807) == 160
        and read_i32(cls, 9782) == 171
        and cls[9774:9782] == bytes(8)
    )
    fields = bytearray()
    for s in DUE + [LOCK]:
        field = bytearray(cls[1474:1521])
        assert field[:8] == a.name("FloatProperty")
        field[8:16] = a.name(s)
        write_i32(field, 28, 0x2000)
        fields += field
    write_i32(cls, 807, 163)
    cls[9774:9774] = fields
    a.blobs[172] = bytes(cls)
    # Reuse the tested v3 filters. Intercept only their final dispatch.
    raw, v = script(a, 68, 3918)
    ret = v.pc - 3
    assert v.instructions[4676][0][:2] == (7, 4716) and v.instructions[4711][0] == (
        6,
        ret - 5,
    )
    assert v.instructions[ret - 5][0] == (6, ret)
    base = bytearray(raw[:-1])
    g = Emit(a, 68, ret + 2, clock)
    write_i32(base, v.expressions[4676][0] + 1, g.pc)
    g.labels["tags"] = 4716
    g.test("tags", native(-221, g.state(LOCK), g.now()))
    g.jump("end", 6)
    write_i32(base, v.expressions[4711][0] + 1, g.pc)
    g.test("free", native(-221, g.state(LOCK), g.now()))
    g.jump("end", 6)
    g.mark("free")
    hit = bases()[1][39108 + 9249 : 39108 + 9283]
    g.test("comum", native(-255, hit, b"\x20" + i32(boss)))
    for idx in [1, 0]:
        k = PROFILES[idx]
        p = prof[k]
        g.mark(k)
        if active(p["impacto"]) or active(p["eco"]):
            g.pulse(p["impacto"])
            delay = (p["impacto"][2] + p["intervalo_ms"]) / 1000
            total = (
                delay + p["eco"][2] / 1000
                if active(p["eco"])
                else p["impacto"][2] / 1000
            )
            g.set(DUE[1 - idx], fl(0))
            g.set(
                DUE[idx],
                native(-197, g.now(), fl(delay)) if active(p["eco"]) else fl(0),
            )
            g.set(LOCK, native(-197, g.now(), fl(total)))
        g.jump("end", 6)
    # This path runs only after the existing five tag checks missed.
    if active(prof["pena"]):
        assert v.instructions[5311][0] == (6, ret)
        write_i32(base, v.expressions[5311][0] + 1, g.pc)
        test = bytearray(raw[v.expressions[4716][0] : v.expressions[4816][0]])
        old = b"\x21" + a.name("Saber")
        assert test.count(old) == 1
        test = test.replace(old, b"\x21" + a.name("Feather"))
        assert (
            nameentry("Feather")
            == names(byname("SAD_Player_Feather.uasset"))["Feather"]
        )
        g.put(test, 100)
        g.test("end", b"\x00" + g.prop("CallFunc_Array_Contains_ReturnValue", 68))
        g.pulse(prof["pena"])
    extra, pc = g.finish()
    w = change(a, 68, 3918, bytes(base), extra, pc)
    for ip, val in v.instructions.items():
        if ip not in (4676, 4711, 5311, v.pc - 1):
            assert w.instructions[ip] == val
    assert base[:6967] == bases()[1][39108 + 3775 : 39108 + 10742]
    # Process one pending deadline at most once. Do not replay after long pauses.
    raw, v = script(a, 32, 71)
    g = Emit(a, 32, 33, clock)
    emit_deadlines(g, prof)
    extra, pc = g.finish()
    tick = change(a, 32, 71, raw[:-3], extra, pc, -86)
    assert all(tick.instructions[ip] == v.instructions[ip] for ip in (0, 18))
    return a.finish(), w, tick


def preparation(prof):
    n = "SD_Saber_StunnedExecution"
    e = {
        k: extract(k)
        for k in files
        if k.endswith(("/" + n + ".uasset", "/" + n + ".uexp"))
    }
    a = Asset(e)
    assert (
        sha(a.a) == "f73d6d92cd2ae453312337eef50f5b89223e8fcaa5fe444848eef3cde219a64a"
    )
    assert (
        sha(e[a.root + "uexp"])
        == "40335b4f7f11f3dbfedd26678b20d71ac68f7ae5baea5492551e4bf0466030d3"
    )
    equal = a.imp("EqualEqual_ObjectObject", -133)
    impl = a.imp("DoesImplementInterface", -134)
    a.need(15, equal, -133, impl, -134, -56, -179, -130, -212, -432, -81, -123, -65)
    raw, v = script(a, 15, 3308)
    assert v.pc == 5387 and v.instructions[1288][0] == (6, 5384)
    g = Emit(a, 15, 5384)
    owner = b"\x01" + g.prop("OwnerCharacter", -65)
    target = b"\x01" + g.prop("CacheExecutionTarget", 38)
    g.test("end", native(-212, target))
    g.test("end", native(-212, owner))
    g.test("end", native(equal, native(-179, b"\x17\x1d" + i32(0)), owner))
    g.test("comum", native(impl, target, b"\x20" + i32(-56)))
    for k in ("chefe", "comum"):
        g.mark(k)
        g.pulse(prof[k]["preparo"])
        g.jump("end", 6)
    extra, pc = g.finish()
    base = bytearray(raw[:-3])
    # Default selector path has no montage. Skip the additional preparation code.
    write_i32(base, v.expressions[1288][0] + 1, pc)
    w = change(a, 15, 3308, bytes(base), extra, pc, -123)
    for ip, val in v.instructions.items():
        if ip < 5384 and ip != 1288:
            assert w.instructions[ip] == val
    return a.finish(), w


def emit_deadlines(g, prof):
    """Consume each due pulse once and discard it if the frame is too late."""
    for idx, k in enumerate(PROFILES):
        due = DUE[idx]
        g.mark(k)
        g.test("chefe" if idx == 0 else "end", native(-221, g.state(due), fl(0)))
        g.test("end", native(-223, g.now(), g.state(due)))
        g.test(k + "-play", native(-221, g.now(), native(-197, g.state(due), fl(0.15))))
        g.set(due, fl(0))
        g.jump("end", 6)
        g.mark(k + "-play")
        g.set(due, fl(0))
        g.pulse(prof[k]["eco"])
        g.jump("end", 6)
