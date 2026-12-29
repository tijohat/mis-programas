# Prueba en vivo del mando "Pro Controller" (Switch) por Bluetooth. No instala nada.
import ctypes as C, threading, time, tkinter as tk, winreg
from ctypes import wintypes as W

k = C.WinDLL('kernel32', use_last_error=True)
k.CreateFileW.restype = W.HANDLE
k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
k.ReadFile.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p]
k.WriteFile.argtypes = k.ReadFile.argtypes
k.CloseHandle.argtypes = [W.HANDLE]
GUID = '{4d1e55b2-f16f-11cf-88cb-001111000030}'
BOTONES = {3: ['Y', 'X', 'B', 'A', '', '', 'R', 'ZR'],
           4: ['-', '+', 'Stick der', 'Stick izq', 'Home', 'Captura', '', ''],
           5: ['Abajo', 'Arriba', 'Derecha', 'Izquierda', '', '', 'L', 'ZL']}
estado = {'txt': 'Buscando el mando...', 'd': None, 'n': 0, 'fin': False}


def rutas():
    base = r'SYSTEM\CurrentControlSet\Control\DeviceClasses' + '\\' + GUID
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as c:
        for i in range(winreg.QueryInfoKey(c)[0]):
            s = winreg.EnumKey(c, i)
            if '057e' in s.lower() and 'pid&2009' in s.lower():
                yield '\\\\?\\' + s[4:]


def abrir():
    for r in rutas():
        h = [k.CreateFileW(r, 0xC0000000, 3, None, 3, 0, None) for _ in range(2)]
        if all(x not in (None, W.HANDLE(-1).value) for x in h):
            return h
        for x in h:
            if x not in (None, W.HANDLE(-1).value):
                k.CloseHandle(x)


def leer():
    while not estado['fin']:
        h = abrir()
        if not h:
            estado['txt'] = 'No encuentro el mando. Aprieta Home (H) para despertarlo.'
            time.sleep(1)
            continue
        lee, escribe = h
        r = W.DWORD()
        for n, (sub, arg) in enumerate([(0x03, 0x30), (0x30, 0x01)]):   # modo completo y luz 1
            m = bytes([1, n, 0, 1, 0x40, 0x40, 0, 1, 0x40, 0x40, sub, arg]).ljust(49, b'\0')
            k.WriteFile(escribe, m, 49, C.byref(r), None)
            time.sleep(.1)
        b = C.create_string_buffer(362)
        while k.ReadFile(lee, b, 362, C.byref(r), None):
            if b.raw[0] in (0x30, 0x21):
                estado['d'] = b.raw[:13]
                estado['n'] += 1
                estado['txt'] = 'Mando conectado: aprieta los botones y mueve los sticks'
        k.CloseHandle(lee); k.CloseHandle(escribe)
        estado['d'] = None


v = tk.Tk(); v.title('Probar mando'); v.configure(bg='#14182b'); v.attributes('-topmost', True)
titulo = tk.Label(v, font=('Segoe UI', 14, 'bold'), bg='#14182b', fg='white'); titulo.pack(padx=24, pady=(18, 4))
info = tk.Label(v, font=('Segoe UI', 11), bg='#14182b', fg='#aab4d4'); info.pack()
lz = tk.Canvas(v, width=440, height=200, bg='#14182b', highlightthickness=0); lz.pack(pady=8)
pts = []
for x, t in ((120, 'Stick izquierdo'), (320, 'Stick derecho')):
    lz.create_oval(x-70, 15, x+70, 155, outline='#5a678f', width=2)
    lz.create_text(x, 178, text=t, fill='#aab4d4', font=('Segoe UI', 11))
    pts.append((x, lz.create_oval(0, 0, 0, 0, fill='#ffc94d', outline='')))
m = tk.Frame(v, bg='#14182b'); m.pack(padx=24, pady=(0, 20))
et = {}
for n, (i, j, t) in enumerate((i, j, t) for i in BOTONES for j, t in enumerate(BOTONES[i]) if t):
    et[i, j] = tk.Label(m, text=t, width=10, height=2, font=('Segoe UI', 10, 'bold'), bg='#2a3152', fg='white')
    et[i, j].grid(row=n // 6, column=n % 6, padx=3, pady=3)
probados = set()


def pintar():
    d = estado['d']
    titulo['text'] = estado['txt']
    if d:
        for (i, j), e in et.items():
            on = d[i] >> j & 1
            if on: probados.add((i, j))
            e['bg'] = '#ffc94d' if on else '#2f8f5b' if (i, j) in probados else '#2a3152'
            e['fg'] = 'black' if on else 'white'
        ejes = [(d[6] | (d[7] & 15) << 8, d[7] >> 4 | d[8] << 4), (d[9] | (d[10] & 15) << 8, d[10] >> 4 | d[11] << 4)]
        for (x, p), (a, b) in zip(pts, ejes):
            X = x + max(-70, min(70, (a-2048)/1500*70)); Y = 85 - max(-70, min(70, (b-2048)/1500*70))
            lz.coords(p, X-11, Y-11, X+11, Y+11)
        bat = {8: 'llena', 6: 'media', 4: 'baja', 2: 'casi vacía', 0: 'vacía'}.get(d[2] >> 4 & 14, '?')
        info['text'] = f"Batería: {bat}   ·   Datos recibidos: {estado['n']}   ·   Botones probados: {len(probados)} de {len(et)}"
    v.after(30, pintar)


threading.Thread(target=leer, daemon=True).start()
pintar(); v.mainloop(); estado['fin'] = True
import os; os._exit(0)
