"""Jarvis: servidor local que une la página de voz con Claude Code.

Sirve index.html en http://127.0.0.1:8765 y en POST /preguntar le pasa el texto
a Claude Code (modo -p) dentro de la carpeta del proyecto (dos niveles más arriba). Guarda el id de sesión para que la conversación siga.
"""
import glob
import json
import os
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUERTO = 8765
ORIGENES = (f"http://127.0.0.1:{PUERTO}", f"http://localhost:{PUERTO}")
AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.abspath(os.path.join(AQUI, "..", ".."))
ESTADO = os.path.join(AQUI, "sesion.json")

INSTRUCCIONES = (
    "Eres Claude, el mismo asistente que la persona usa en la app, pero ahora por voz "
    "(te despierta diciendo 'Hola Claude'). "
    "Lo que escribas se lee en voz alta: responde natural y al grano, en español "
    "cercano, sin markdown, sin listas con viñetas, sin emojis y sin bloques de código. "
    "Normalmente 1 a 4 frases; si te pide detalle, explica más pero en prosa hablada. "
    "Puedes leer y buscar archivos, buscar en internet y editar archivos del proyecto. "
    "No ejecutas comandos ni haces nada en sitios web a su nombre (correos, formularios): "
    "para eso indica que lo pida en la app de Claude."
)


def buscar_claude():
    """Devuelve la ruta de claude.exe: primero el PATH, luego el que trae la app."""
    en_path = shutil.which("claude")
    if en_path:
        return en_path
    patron = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*",
                          "claude-code", "*", "*", "claude.exe")
    candidatos = glob.glob(patron)
    if not candidatos:
        return None
    return max(candidatos, key=os.path.getmtime)


def leer_sesion():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f).get("session_id")
    except (OSError, ValueError):
        return None


def guardar_sesion(session_id):
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump({"session_id": session_id}, f)


def preguntar(texto, nueva=False):
    exe = buscar_claude()
    if not exe:
        return "No encuentro Claude Code en el PC. Abre la app de Claude una vez y vuelve a intentar."
    cmd = [exe, "-p", texto, "--output-format", "json",
           "--append-system-prompt", INSTRUCCIONES,
           "--permission-mode", "acceptEdits",
           "--allowedTools", "Read,Grep,Glob,WebSearch,WebFetch,Edit,Write"]
    sesion = None if nueva else leer_sesion()
    if sesion:
        cmd += ["--resume", sesion]
    try:
        r = subprocess.run(cmd, cwd=PROYECTO, capture_output=True, text=True,
                           encoding="utf-8", timeout=180,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return "Me demoré demasiado pensando. Pregúntame de nuevo, más corto."
    salida = (r.stdout or "").strip()
    try:
        datos = json.loads(salida)
    except ValueError:
        error = (salida or r.stderr or "").strip()
        if "login" in error.lower():
            return "No he iniciado sesión. Abre Iniciar sesión Jarvis en la carpeta del programa y entra con tu cuenta de Claude."
        if sesion:  # la sesión guardada pudo vencer: reintenta desde cero
            return preguntar(texto, nueva=True)
        return "Tuve un problema al responder: " + error[:200]
    if "please run /login" in str(datos.get("result", "")).lower():
        return "No he iniciado sesión. Abre Iniciar sesión Jarvis en la carpeta del programa y entra con tu cuenta de Claude."
    if datos.get("session_id"):
        guardar_sesion(datos["session_id"])
    return (datos.get("result") or "").strip() or "No tengo respuesta para eso."


class Manejador(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _enviar(self, codigo, cuerpo, tipo):
        datos = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(AQUI, "index.html"), "rb") as f:
                self._enviar(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/estado":
            self._enviar(200, json.dumps({"claude": bool(buscar_claude())}), "application/json")
        else:
            self._enviar(404, "no", "text/plain")

    def do_POST(self):
        if self.path != "/preguntar":
            return self._enviar(404, "no", "text/plain")
        # Solo acepta pedidos de la propia página: así otra web abierta no puede darle órdenes.
        if self.headers.get("Origin") not in ORIGENES:
            return self._enviar(403, "no", "text/plain")
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = json.loads(self.rfile.read(largo) or b"{}")
        texto = (cuerpo.get("texto") or "").strip()
        if cuerpo.get("reiniciar"):
            try:
                os.remove(ESTADO)
            except OSError:
                pass
            return self._enviar(200, json.dumps({"respuesta": "Conversación nueva."}), "application/json")
        respuesta = preguntar(texto) if texto else "No te escuché bien."
        self._enviar(200, json.dumps({"respuesta": respuesta}, ensure_ascii=False),
                     "application/json; charset=utf-8")


if __name__ == "__main__":
    # Solo escucha en este PC (127.0.0.1): nadie de la red puede usarlo.
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador).serve_forever()
