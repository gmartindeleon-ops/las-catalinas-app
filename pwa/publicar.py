# Publica public/ en Firebase Hosting con la cuenta de gcloud (para Cloud Shell, donde firebase login no funciona).
# Uso: cd pwa && python3 publicar.py
import os,json,gzip,hashlib,subprocess,urllib.request as u
T=subprocess.check_output(['gcloud','auth','print-access-token']).decode().strip()
S='las-catalinas-app';B='https://firebasehosting.googleapis.com/v1beta1/'
def R(m,url,d,ct='application/json'):
  try: return u.urlopen(u.Request(url,data=d,method=m,headers={'Authorization':'Bearer '+T,'Content-Type':ct,'x-goog-user-project':S})).read()
  except u.HTTPError as e: print('ERROR',m,url.split('?')[0],e.code,e.read()[:600]); raise
J=lambda m,url,b: json.loads(R(m,url,None if b is None else json.dumps(b).encode()) or b'{}')
H=[{'glob':g,'headers':{'Cache-Control':'no-cache'}} for g in ['/sw.js','/index.html','/','/app.js','/setup.js','/setup.html','/productos/**']]
v=J('POST',B+'sites/'+S+'/versions',{'config':{'headers':H}})['name'];print('version',v)
gz={'/'+os.path.relpath(os.path.join(r,f),'public').replace(os.sep,'/'):gzip.compress(open(os.path.join(r,f),'rb').read()) for r,_,fs in os.walk('public') for f in fs}
fs={k:hashlib.sha256(g).hexdigest() for k,g in gz.items()};byh={fs[k]:gz[k] for k in gz}
r=J('POST',B+v+':populateFiles',{'files':fs});need=r.get('uploadRequiredHashes',[]);print('subir',len(need))
[R('POST',r['uploadUrl']+'/'+h,byh[h],'application/octet-stream') for h in need]
J('PATCH',B+v+'?update_mask=status',{'status':'FINALIZED'})
print(J('POST',B+'sites/'+S+'/releases?versionName='+v,{}).get('name'));print('LISTO https://'+S+'.web.app')
