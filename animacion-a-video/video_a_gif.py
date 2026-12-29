"""Convierte tramos de un video (30 cuadros/s) en un GIF fluido y liviano para correos.

Uso:  python video_a_gif.py video.mp4 salida.gif ANCHO UMBRAL NEGRO FINAL TRAMO [TRAMO...]
Ej.:  python video_a_gif.py feliz.mp4 feliz.gif 480 12 26 26.6 5.8+2.2 23.4+3.2

FINAL: segundo de la imagen que abre y cierra el GIF (algunos Outlook solo muestran la primera).
TRAMO: inicio+duración en segundos. UMBRAL y NEGRO más altos = menos peso y menos detalle.
Necesita:  pip install numpy pillow imageio-ffmpeg
"""
import sys,os,subprocess,imageio_ffmpeg,numpy as np
from PIL import Image
F=imageio_ffmpeg.get_ffmpeg_exe()
video,out=sys.argv[1:3];W,T,N=map(int,sys.argv[3:6]);H=round(W*9/16/2)*2
def leer(a,d):
    r=subprocess.run([F,"-v","error","-ss",str(a),"-t",str(d),"-i",video,"-vf",f"select=not(mod(n\\,2)),scale={W}:{H}:flags=lanczos","-fps_mode","vfr","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True)
    return list(np.frombuffer(r.stdout,np.uint8).reshape(-1,H,W,3).astype(np.int16))
fin=leer(float(sys.argv[6]),0.1)[:1]
tramos=[leer(*map(float,x.split('+'))) for x in sys.argv[7:]]
niv=lambda x:(np.clip(x-N,0,255)*(255/(255-N))).astype(np.int16)  # apaga el resplandor tenue del cielo
fin,*tramos=[[niv(x) for x in l] for l in (fin,*tramos)]
cortes=set();c=1
for l in tramos: cortes.add(c);c+=len(l)
fr=fin+sum(tramos,[])+fin; dur=[1200]+[50]*(len(fr)-2)+[3000]
# deja quietos los pixeles que casi no cambian (menos peso, sin parpadeo)
o=[fr[0]]
for k,x in enumerate(fr[1:],1):
    p=o[-1]; m=(np.abs(x-p).max(2)>4+T*np.maximum(x,p).max(2)/100)|(k in cortes); o.append(np.where(m[...,None],x,p))
# paleta comun, dando mas peso a lo colorido
mu=np.concatenate([x[::3,::3].reshape(-1,3) for x in o]); s=mu.max(1)-mu.min(1); br=mu.max(1)
rng=np.random.default_rng(1); pr=(s.astype(float)+br*.5+6); mu=mu[rng.choice(len(mu),250000,p=pr/pr.sum())]
pal=Image.fromarray(mu.reshape(500,500,3).astype(np.uint8)).quantize(255,method=Image.Quantize.MEDIANCUT,kmeans=1)
P=np.array(pal.getpalette()[:765]).reshape(-1,3)
# tramado ordenado: siempre igual en cada pixel, suaviza las manchas del brillo
B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
D=np.tile(B,(H//4+1,W//4+1))[:H,:W,None]*9
lut={}
g=np.stack(np.meshgrid(*[np.arange(0,256,4)+2]*3,indexing='ij'),-1).reshape(-1,3)
LU=np.concatenate([((c[:,None,:]-P[None])**2).sum(2).argmin(1) for c in np.array_split(g,64)]).reshape(64,64,64).astype(np.uint8)
im=[];prev=None
for x in o:
    y=np.clip(x+D*(x.max(2,keepdims=True)>14),0,255).astype(int)>>2
    q=LU[y[...,0],y[...,1],y[...,2]]
    z=q.copy()
    if prev is not None: z[q==prev]=255
    prev=q
    i=Image.fromarray(z,'P'); i.putpalette(list(P.reshape(-1))+[0,0,0]); im.append(i)
im[0].save(out,save_all=True,append_images=im[1:],duration=dur,loop=0,transparency=255,disposal=1,optimize=False)
print(out,len(im),'cuadros',sum(dur)/1000,'s',os.path.getsize(out)//1024,'KB')
