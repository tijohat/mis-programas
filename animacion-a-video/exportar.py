"""Graba una animación HTML en MP4, cuadro por cuadro, con Edge oculto y ffmpeg.

Uso:  python exportar.py animacion.html 1080x1920 salida.mp4
      python exportar.py animacion.html 1920x1080 hoja.jpg 1,5,10   (hoja con esos segundos)

La página debe entender ?exportar=ANCHOxALTO y mandar /audio, /cuadro?N y /fin (ejemplo: github.com/tijohat/feliz-2027).
Necesita:  pip install imageio-ffmpeg pillow
"""
import imageio_ffmpeg
import sys, os, io, subprocess, threading, tempfile, time, shutil
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
AQUI = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
HTML, med, sal = sys.argv[1:4]; lista = sys.argv[4] if len(sys.argv) > 4 else ''
fin = threading.Event(); cuadros = []; ff = None; n = 0; err = []; pre = os.path.join(AQUI, 'tmp_' + med)

class S(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        ok = self.path.startswith('/?'); self.send_response(200 if ok else 404); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers()
        if ok: self.wfile.write(open(HTML, 'rb').read())
    def do_POST(self):
        global ff, n
        d = self.rfile.read(int(self.headers['Content-Length']))
        if self.path == '/audio': open(pre + '.wav', 'wb').write(d)
        elif self.path.startswith('/cuadro') and int(self.path.split('?')[1]) != n: pass
        elif self.path.startswith('/cuadro'):
            if lista: cuadros.append(d)
            else:
                if ff is None:
                    ff = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'mjpeg', '-r', '30', '-i', '-', '-i', pre + '.wav', '-vf', 'scale=out_range=tv:out_color_matrix=bt709', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=14', '-ar', '44100', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '5500k', '-bufsize', '11M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sal], stdin=subprocess.PIPE)
                ff.stdin.write(d)
            n += 1
            if n % 150 == 0: print(n, 'cuadros', round(time.time() - t0), 's', flush=True)
        else:
            if self.path == '/error': err.append(d.decode())
            fin.set()
        self.send_response(200); self.send_header('Content-Length', '0'); self.end_headers()

srv = ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start()
perfil = tempfile.mkdtemp(prefix='edge_', dir=AQUI); t0 = time.time()
url = f'http://127.0.0.1:{srv.server_port}/?exportar={med}' + (f'&cuadros={lista}' if lista else '')
p = subprocess.Popen([EDGE, '--headless=new', '--no-first-run', '--mute-audio', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', f'--user-data-dir={perfil}', '--window-size=600,600', url])
ok = fin.wait(55 if lista else 1500); p.terminate(); srv.shutdown()
if ff: ff.stdin.close(); ff.wait()
if err: print('ERROR JS:', err[0])
if lista and cuadros:
    from PIL import Image
    im = [Image.open(io.BytesIO(c)) for c in cuadros]; w, h = im[0].size; k = min(1, 330 / w) if h > w else min(1, 620 / w); w, h = int(w * k), int(h * k); col = 6 if h > w else 3
    o = Image.new('RGB', (col * (w + 6), -(-len(im) // col) * (h + 6)), 'gray')
    for i, x in enumerate(im): o.paste(x.resize((w, h), Image.LANCZOS), (i % col * (w + 6), i // col * (h + 6)))
    o.save(sal, quality=92)
time.sleep(1); shutil.rmtree(perfil, ignore_errors=True)
print('ok' if ok and not err else 'FALLO', n, 'cuadros en', round(time.time() - t0), 's')
