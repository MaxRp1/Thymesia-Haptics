"""Assemble guarded feedback at the original AttackTarget return."""

from .binary import byname, float32, names, read_i32, sha, write_i32
from .pak import extract, i32

ROOT = "PlagueProject/Content/GameAsset/BP/Character/GameCharacterBase."
OUT = "Thymesia_Contatos_998_P.pak"
HASHES = (
    "c8db7901d47b2aff33e25d336033af17d1f21464fbcf58338c3ff2261ea0562d",
    "00b54537d2b393afd73fdceaf3788d78787dcabbc391c83e3d198b3ecaf5a8ec",
)
ADDED = [
    "CallFunc_GetInputManager_InputManager",
    "GetInputManager",
    "DoRumbleController",
    "Saber",
    "Claw",
    "ClawPlunder",
    "ClawPlunderLeft",
    "ClawPlunderRight",
]
TAGS = {
    "Saber": "sabre",
    "Claw": "garra",
    "ClawPlunder": "garra_carregada",
    "ClawPlunderLeft": "garra_carregada",
    "ClawPlunderRight": "garra_carregada",
}


def bases():
    a, c = [extract(ROOT + ext) for ext in ("uasset", "uexp")]
    assert (sha(a), sha(c)) == HASHES, "Build diferente"
    old = names(a)
    raw = {}
    for n in ("SkillData_Saber_Hurt", "SAD_Player_Saber", "SAD_Player_Claw"):
        raw.update(names(byname(n + ".uasset")))
    assert not set(ADDED) & set(old)
    return a, c, list(old) + ADDED, b"".join(raw[n] for n in ADDED)


class Code:
    # Serialized FFieldPaths occupy 16 bytes here, 8 in the game VM.
    def __init__(self):
        self.start = self.pc = 4427
        self.b = bytearray()
        self.labels = {}
        self.fix = []

    def put(self, b, size=None):
        self.b += b
        self.pc += len(b) if size is None else size

    def mark(self, key):
        self.labels[key] = self.pc

    def jump(self, key, opcode=7):
        self.fix.append((len(self.b) + 1, key))
        self.put(bytes([opcode]) + i32(0))

    def done(self):
        for pos, key in self.fix:
            write_i32(self.b, pos, self.labels[key])
        return bytes(self.b), self.pc - self.start


def emit(ns, fn, cfg):
    vm = Code()

    def name(s):
        return i32(ns.index(s)) + i32(0)

    def local(s):
        return b"\x00" + i32(1) + name(s) + i32(68)

    def native(i, op=104):
        vm.put(bytes([op]) + i32(i), 9)

    def end():
        vm.put(b"\x16")

    def tag(s):
        vm.put(b"\x21" + name(s), 13)

    # Output of AttackTarget is already final. Paths without actual damage skip all work.

    vm.jump("return")
    native(-213)
    native(-180)
    vm.put(b"\x17\x1d" + i32(0))
    end()
    vm.put(b"\x17")
    end()

    def field(prefix):
        (s,) = [s for s in ns if s.startswith(prefix + "_")]
        vm.put(b"\x42" + i32(1) + name(s) + i32(-471) + local("AttackData"), 18)

    def isexec(no):
        vm.jump(no)
        native(-209)
        field("AttackType_12")
        vm.put(b"\x24\x04")
        end()

    isexec("ordinary")
    vm.jump("return")
    native(-221)
    field("HPDamageExecution_101")
    vm.put(b"\x1e" + float32(0))
    end()
    vm.jump("return")
    vm.put(local("HasDamage?"), 9)
    vm.jump("validate", 6)
    vm.mark("ordinary")
    vm.jump("return")
    vm.put(local("HasDamage?"), 9)
    vm.mark("validate")
    vm.jump("return")
    native(-258)
    vm.put(fn[9249:9283], 18)
    end()
    # Same IsEnemy helper and output scratch field as the original AI targeting decision.
    vm.put(fn[9222:9302], 64)
    vm.jump("return")
    vm.put(local("CallFunc_IsEnemy_Return"), 9)
    isexec("tags")
    vm.jump("execucao", 6)
    vm.mark("tags")
    tmp = ADDED[0]
    for j, (s, k) in enumerate(TAGS.items()):
        vm.mark(j)
        # Match the KismetArrayLibrary context and local FName used in SkillData_Saber_S.
        key = local("Temp_name_Variable")
        result = local("CallFunc_Array_Contains_ReturnValue")
        vm.put(b"\x0f" + key[1:] + key, 18)
        tag(s)
        vm.put(b"\x14" + result, 10)
        vm.put(b"\x19\x20" + i32(-305) + i32(37) + result[1:], 22)
        native(-188, 28)
        vm.put(fn[4710:4744], 18)
        vm.put(key, 9)
        end()
        vm.jump(j + 1)
        vm.put(result, 9)
        vm.jump(k, 6)
    vm.mark(len(TAGS))
    vm.jump("return", 6)
    for k, (l, r, d) in cfg.items():
        vm.mark(k)
        if l or r:
            # Utils.GetInputManager(Self, out LocalObject)
            vm.put(b"\x19\x20" + i32(-476) + i32(24) + bytes(8), 22)
            vm.put(
                b"\x45" + name("GetInputManager") + b"\x17" + local(tmp) + b"\x16", 24
            )
            vm.jump("return")
            native(-258)
            vm.put(local(tmp), 9)
            end()
            vm.put(b"\x19" + local(tmp) + i32(29) + bytes(8), 22)
            vm.put(
                b"\x45"
                + name("DoRumbleController")
                + b"".join(b"\x1e" + float32(x) for x in (l, r, d / 1000))
                + b"\x16",
                29,
            )
        vm.jump("return", 6)
    vm.mark("return")
    return vm.done()


def create(cfg):
    a, c, ns, extra = bases()
    b = c[39108:49865]
    assert b[10742:10745] == b"\x04\x0b\x53"
    assert (
        read_i32(b, 20) == 75
        and read_i32(b, 3767) == 4430
        and read_i32(b, 3771) == 6970
    )
    assert b[3775] == 76 and read_i32(b, 3776) == 4427
    assert b[9249] == 66 and b[9283] == 23
    assert b[4710] == 66 and b[4744] == 0
    code, runtime = emit(ns, b, cfg)
    # Copy the function's existing temporary ObjectProperty schema, with a fresh name and UObject class.
    field = bytearray(b[1569:1620])
    assert ns[read_i32(field, 0)] == "ObjectProperty" and read_i32(field, 47) == -98
    write_i32(field, 8, ns.index(ADDED[0]))
    write_i32(field, 47, -86)
    boolfield = bytearray(b[1620:1673])
    write_i32(boolfield, 8, ns.index("CallFunc_Array_Contains_ReturnValue"))
    namefield = (
        i32(ns.index("NameProperty"))
        + i32(0)
        + i32(ns.index("Temp_name_Variable"))
        + i32(0)
        + i32(1)
        + i32(1)
        + i32(12)
        + bytes(10)
        + i32(ns.index("None"))
        + bytes(5)
    )
    assert len(namefield) == 47
    f = (
        bytearray(b[:3767])
        + field
        + boolfield
        + namefield
        + i32(4430 + runtime)
        + i32(6970 + len(code))
        + b[3775:10742]
        + code
        + b[10742:]
    )
    write_i32(f, 20, 78)
    delta = len(f) - len(b)
    nc = c[:39108] + f + c[49865:]
    na = bytearray(a)
    shift = len(extra)
    for pos in (24, 61, 69, 73, 165, 189):
        write_i32(na, pos, read_i32(a, pos) + shift)
    for pos in (41, 117):
        write_i32(na, pos, len(ns))
    write_i32(na, 169, read_i32(a, 169) + shift + delta)
    for idx in range(read_i32(a, 57)):
        at = read_i32(a, 61) + 104 * idx
        if idx == 67:
            assert read_i32(a, at + 28) == len(b) and read_i32(a, at + 36) == 130572
            write_i32(na, at + 28, len(f))
        write_i32(
            na, at + 36, read_i32(a, at + 36) + shift + (delta if idx > 67 else 0)
        )
    na[48640:48640] = extra
    return {ROOT + "uasset": bytes(na), ROOT + "uexp": bytes(nc)}
