"""Windows installer for the Thymesia-Haptics source tree. Python 3.11+."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.discovery import locate, RELATIVE

ROOT = Path(__file__).resolve().parent
PAKS = RELATIVE.parent
FILES = [PAKS / f"Thymesia_{name}_P.pak" for name in
         ("Contatos_998", "Execucoes_997", "Haptics_999")] + [Path("Haptics-GUI/Sessao.exe")]
DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ThymesiaHapticsGUI"
TOKEN = secrets.token_urlsafe()
LOCK = threading.Lock()


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def read(path):
    return path.read_bytes() if path.exists() else None


def save(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def game_root(value):
    if not value or not Path(value).is_absolute():
        raise ValueError("Escolha a pasta que contém PlagueProject.exe.")
    game = Path(value).resolve(strict=True)
    if not (game / "PlagueProject.exe").is_file() or locate(game) != game / RELATIVE:
        raise ValueError("Pasta Steam inválida ou redirecionada.")
    for rel in FILES:
        p = game / rel
        if p.resolve() != p or p.is_symlink() or (p.exists() and not p.is_file()):
            raise ValueError(f"Destino inesperado em {p}")
    return game


def snapshot(game):
    return [read(game / rel) for rel in FILES]


def hashes(items):
    return [digest(b) for b in items]


def folder(game):
    return DATA / digest(os.path.normcase(str(game)).encode())[:20]


def state(game):
    data = read(folder(game) / "state.json")
    return json.loads(data) if data else None


def defaults():
    return [json.loads((ROOT / "config" / name).read_text("utf-8-sig"))
            for name in ("combat.json", "finishers.json")]


def inspect(game):
    s = state(game)
    current = hashes(snapshot(game))
    return dict(path=str(game), installed=bool(s), existing=sum(bool(x) for x in current[:3]),
                changed=bool(s and s["installed"] != current), defaults=defaults(),
                profile=s["profile"] if s else defaults(), original=bool(s and any(s["before"][:3])),
                command=f'"{game / FILES[-1]}" %command%', backup=str(folder(game)))


def commit(game, before, after, metadata):
    """Replace an allowlist only. Restore prior bytes if any write fails."""
    changed = []
    try:
        for i, rel in enumerate(FILES):
            path = game / rel
            if read(path) != before[i]:
                raise ValueError(f"Arquivo alterado durante a operação: {rel}")
            if before[i] == after[i]:
                continue
            save(path, after[i])
            changed.append(i)
            if read(path) != after[i]:
                raise OSError(f"Erro de escrita em {rel}")
        save(folder(game) / "state.json", json.dumps(metadata).encode() if metadata else None)
    except Exception:
        for i in reversed(changed):
            save(game / FILES[i], before[i])
        raise


def require_closed():
    if os.name != "nt":
        raise RuntimeError("A instalação requer Windows.")
    exe = Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"
    tasks = subprocess.check_output([str(exe), "/fo", "csv", "/nh"], timeout=15).lower()
    if b'plagueproject' in tasks or b'"thymesia.exe"' in tasks:
        raise RuntimeError("Feche Thymesia antes de continuar.")


def build(game, profile):
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not compiler.is_file():
        raise RuntimeError("Compilador C# do .NET Framework 4.x x64 ausente.")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        shutil.copyfile(ROOT / "build.py", work / "build.py")
        shutil.copytree(ROOT / "src", work / "src", ignore=shutil.ignore_patterns("__pycache__"))
        (work / "config").mkdir()
        for name, data in zip(("combat", "finishers"), profile, strict=True):
            (work / "config" / (name + ".json")).write_text(json.dumps(data), "utf-8")
        out = work / "build"
        for cmd in ([sys.executable, "-E", "-s", "build.py", "--game", str(game)],
                    [str(compiler), "/nologo", "/target:exe", "/platform:x64", "/optimize+",
                     "/out:" + str(out / "Sessao.exe"), str(ROOT / "launcher/Sessao.cs")]):
            p = subprocess.run(cmd, cwd=work, capture_output=True, timeout=300)
            if p.returncode:
                raise RuntimeError("Falha na construção. " +
                                   (p.stderr or p.stdout).decode(errors="replace")[-500:])
        files = [(out / rel.name).read_bytes() for rel in FILES]
        if not all(files) or not files[-1].startswith(b"MZ"):
            raise ValueError("Saída incompleta.")
        return files


def change(game, profile, restore=False):
    require_closed()
    game = game_root(game)
    base = folder(game)
    base.mkdir(parents=True, exist_ok=True)
    with (base / "busy").open("x") as lock:
        try:
            s = state(game)
            current = snapshot(game)
            if s and hashes(current) != s["installed"]:
                raise ValueError("Arquivos alterados fora do instalador. Confira o backup.")
            if not s and (restore or current[-1] is not None):
                raise ValueError("Sem registro da GUI ou iniciador desconhecido na pasta Haptics-GUI.")
            if s:
                backup = [read(base / "original" / rel.name) for rel in FILES]
                if hashes(backup) != s["before"]:
                    raise ValueError("Backup incompleto ou alterado.")
            if restore:
                commit(game, current, backup, None)
            else:
                result = build(game, profile)
                require_closed()
                if not s:
                    archive = base / "original"
                    if archive.exists():
                        archive.rename(base / ("anterior-" + secrets.token_hex(6)))
                    archive.mkdir()
                    for rel, data in zip(FILES, current):
                        save(archive / rel.name, data)
                        if read(archive / rel.name) != data:
                            raise OSError("Backup não conferiu.")
                commit(game, current, result, dict(before=s["before"] if s else hashes(current),
                                                    installed=hashes(result), profile=profile))
        finally:
            lock.close()
            (base / "busy").unlink(missing_ok=True)
    return inspect(game)


def api(req):
    action = req["action"]
    if action == "pick":
        code = ("import tkinter as t;from tkinter import filedialog as d;"
                "r=t.Tk();r.withdraw();r.attributes('-topmost',True);"
                "print(d.askdirectory(parent=r,title='Thymesia • Pasta com PlagueProject.exe'))")
        value = subprocess.check_output([sys.executable, "-X", "utf8", "-c", code]).decode().strip()
        if not value:
            return dict(cancel=True)
    elif action == "detect":
        value = str(locate().parents[3])
    else:
        value = req.get("path")
    game = game_root(value)
    if action in ("detect", "pick", "check"):
        return inspect(game)
    if action in ("install", "restore"):
        return change(game, req.get("profile"), action == "restore")
    raise ValueError("Operação desconhecida.")


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *args):
        pass

    def reply(self, body, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.send_error(404)
        page = (ROOT / "gui/index.html").read_text("utf-8")
        self.reply(page.replace("__KEY__", TOKEN), "text/html")

    def do_POST(self):
        if (self.path != "/api" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host
                or self.headers.get("X-Key") != TOKEN):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n < 16384:
                raise ValueError("Tamanho inválido.")
            req = json.loads(self.rfile.read(n))
            with LOCK:
                data = api(req)
        except Exception as exc:
            data = {"error": str(exc) or type(exc).__name__}
        self.reply(json.dumps(data))


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.daemon_threads = False
        server.host = "127.0.0.1:" + str(server.server_port)
        url = "http://" + server.host
        print(url, " • Feche esta janela para encerrar o instalador.", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
