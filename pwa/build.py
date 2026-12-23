#!/usr/bin/env python3
"""Arma la app propia (carpeta public/) a partir de la app del artifact (../app/index.html).
Uso: python3 build.py   (necesita node con 'firebase' y 'esbuild' instalados: ver LEEME.md)"""
import os, re, subprocess, sys, base64, io
AQUI=os.path.dirname(os.path.abspath(__file__)); PUB=os.path.join(AQUI,'public')
NODE_DIR=os.environ.get('LC_NODE_DIR',AQUI)
src=open(os.path.join(AQUI,'..','app','index.html'),encoding='utf-8').read()
def rep(a,b,n=1):
    global src
    c=src.count(a)
    if c!=n: sys.exit(f'No encontré el texto a reemplazar ({c} veces): {a[:70]}')
    src=src.replace(a,b)
# imágenes: el artifact las sirve en /_blob/, acá van guardadas en el documento
src,k=re.subn(r'/_blob/\$\{encodeURIComponent\(([a-zA-Z.]+)\)\}',r'${imgSrc(\1)}',src)
if k<5: sys.exit('Faltan referencias a imágenes')
rep("const S={","const imgSrc=v=>String(v||'').startsWith('data:')||String(v||'').startsWith('/productos/')?v:'/_blob/'+encodeURIComponent(v||'');\nconst S={")
# errores de permisos de Firebase
rep("function errTxt(e){","function errTxt(e){if(e?.code==='permission-denied')return 'No tenés permiso para hacer esto con tu perfil.';")
# ingreso: lo maneja Firebase (usuario + PIN), no el código de pantalla
rep("function pedirCodigo(){","function pedirCodigo(){return;")
rep("$('#repSalir').addEventListener('click',()=>{setUser(null);if(gate())pedirCodigo()});","$('#repSalir').addEventListener('click',()=>window.LC_AUTH?.salir());")
rep('<label>Usuarios (uno por renglón: nombre, perfil, código, camioneta). Perfiles: dirección, ventas, carga, depósito, reparto<textarea id="cfgReps" rows="6" placeholder="Nico, reparto, 4141, Sprinter"></textarea></label>',
    '<div id="pwaUsers" style="display:grid;gap:10px"></div><textarea id="cfgReps" hidden></textarea>')
# cabecera: manifiesto, íconos, conexión
head='''<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-192.png">
<style>#repEntrar{display:none!important}body.sinSesion{overflow:hidden}
#lcLogin{position:fixed;inset:0;z-index:1000;background:var(--bg,#fff);display:grid;place-items:center;padding:20px}
#lcLogin[hidden]{display:none}#lcLogin form{display:grid;gap:12px;width:min(340px,100%)}
#lcLogin img{width:150px;height:150px;border-radius:50%;justify-self:center}#lcLogin h2{text-align:center;margin:0}
#lcLogin input{font-size:20px}#lcLogin .err{color:var(--red,#c00);min-height:1.2em;margin:0}
.lcModal{position:fixed;inset:0;z-index:1001;background:rgba(0,0,0,.55);display:grid;place-items:center;padding:20px}.lcModal[hidden]{display:none}
.lcModal form{display:grid;gap:10px;width:min(340px,100%);background:var(--bg,#fff);padding:20px;border-radius:14px}.lcModal h2{margin:0}.lcModal input{font-size:20px}.lcModal .err{color:var(--red,#c00);min-height:1.2em;margin:0}</style>
<script src="firebase-config.js"></script>
<script>window.__lcReadyP=new Promise(r=>window.__lcReadyR=r);window.claude={use:n=>window.__lcReadyP.then(a=>a.use(n))};</script>
<script type="module" src="app.js"></script>
'''
rep('<title>',head+'<title>')
os.makedirs(PUB,exist_ok=True)
open(os.path.join(PUB,'index.html'),'w',encoding='utf-8').write(src)
# íconos a partir del logo embebido
m=re.search(r'class="egg" src="data:image/webp;base64,([^"]+)"',src)
from PIL import Image
orig=os.path.join(AQUI,'..','app','logo-original.jpg')
logo=(Image.open(orig) if os.path.exists(orig) else Image.open(io.BytesIO(base64.b64decode(m.group(1))))).convert('RGB')
fondo=logo.getpixel((4,4))
for s in (192,512):
    logo.resize((s,s),Image.LANCZOS).save(os.path.join(PUB,f'icon-{s}.png'))
# ícono "maskable" (Android lo recorta en círculo o gota): logo al 80% sobre el mismo fondo
mk=Image.new('RGB',(512,512),fondo);t=int(512*0.8);mk.paste(logo.resize((t,t),Image.LANCZOS),((512-t)//2,(512-t)//2));mk.save(os.path.join(PUB,'icon-maskable-512.png'))
# paquetes JS
eb=os.path.join(NODE_DIR,'node_modules','.bin','esbuild')
for e,o in (('app.js','app.js'),('setup.js','setup.js')):
    subprocess.run([eb,os.path.join(AQUI,'src',e),'--bundle','--format=esm','--minify','--target=es2020','--log-level=warning','--outfile='+os.path.join(PUB,o)],check=True,cwd=NODE_DIR,env={**os.environ,'NODE_PATH':os.path.join(NODE_DIR,'node_modules')})
subprocess.run([eb,os.path.join(AQUI,'src','xlsx.js'),'--bundle','--format=iife','--minify','--target=es2020','--log-level=warning','--outfile='+os.path.join(PUB,'xlsx.js')],check=True,cwd=NODE_DIR,env={**os.environ,'NODE_PATH':os.path.join(NODE_DIR,'node_modules')})
import json,hashlib
ver=hashlib.sha1(open(os.path.join(PUB,'index.html'),'rb').read()+open(os.path.join(PUB,'app.js'),'rb').read()).hexdigest()[:10]
json.dump({"name":"Las Catalinas","short_name":"Las Catalinas","start_url":"./#inicio","scope":"./","display":"standalone","orientation":"portrait",
 "background_color":"#111418","theme_color":"#111418","lang":"es-AR",
 "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any"},{"src":"icon-maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]},
 open(os.path.join(PUB,'manifest.webmanifest'),'w'),ensure_ascii=False,indent=1)
open(os.path.join(PUB,'sw.js'),'w').write(f'''// Guarda la app en el celular para que abra sin señal. Los datos los guarda Firebase aparte.
const V='lc-{ver}',ARCH=['./','index.html','app.js','firebase-config.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable-512.png'];
self.addEventListener('install',e=>{{e.waitUntil(caches.open(V).then(c=>c.addAll(ARCH)));self.skipWaiting()}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))));self.clients.claim()}});
self.addEventListener('fetch',e=>{{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
 e.respondWith(fetch(e.request).then(r=>{{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}}).catch(()=>caches.match(e.request).then(r=>r||caches.match('index.html'))))}});
''')
open(os.path.join(PUB,'setup.html'),'w',encoding='utf-8').write('''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Las Catalinas · Puesta en marcha</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:560px;margin:30px auto;padding:0 16px}form{display:grid;gap:8px;margin-bottom:28px}input,button{font-size:16px;padding:10px}pre{background:#f3f3f3;padding:10px;white-space:pre-wrap}</style>
<script src="firebase-config.js"></script><script type="module" src="setup.js"></script></head><body>
<h1>Puesta en marcha</h1><p id="estado"></p>
<h2>1. Usuario de dirección</h2><p>Solo funciona con los usuarios fundadores definidos en las reglas (gdl o matias).</p>
<form id="fA"><input id="aN" placeholder="Nombre (ej.: Matías)"><input id="aU" placeholder="Usuario (gdl o matias)" autocapitalize="none"><input id="aP" type="password" inputmode="numeric" maxlength="6" placeholder="PIN de 6 números"><button>Crear o entrar</button></form>
<h2>2. Datos iniciales</h2><p>Elegí el archivo datos-iniciales.json.</p>
<form id="fI"><input id="iF" type="file" accept=".json,application/json"><button>Cargar datos</button></form>
<pre id="log"></pre></body></html>''')
cfgp=os.path.join(PUB,'firebase-config.js')
if not os.path.exists(cfgp):
    open(cfgp,'w').write('// Pegá acá la configuración web de tu proyecto de Firebase (Configuración del proyecto > Tus apps > Web).\nwindow.LC_FIREBASE={config:{apiKey:"",authDomain:"",projectId:"",appId:""}};\n')
print('Listo: public/ armado. Versión',ver)
