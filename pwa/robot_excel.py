#!/usr/bin/env python3
"""Aplica en la app los cambios leídos de los Excel de OneDrive (onedrive/cambios-app.json).

Entra con el usuario "robot" (perfil Robot de Excel). El PIN se lee de LC_ROBOT_PIN.
Por cada cambio: lee el valor actual en la app; si ya es igual, no hace nada. Si cambia,
escribe el campo y, en el mismo commit, un registro en excelcambios {ts, doc, campo, antes, ahora, origen}.
Primero crea los productos nuevos y los clientes nuevos se crean después, en los dos casos solo si el id no existe (sin saldo ni precios especiales).
Al final guarda las dudas y avisos en excel/avisos. Si algo falla, sale con código 1.

Uso:  LC_ROBOT_PIN=...... python3 robot_excel.py ruta/cambios-app.json [--probar]
--probar muestra lo que haría sin escribir nada.
"""
import json, os, sys, re, time, secrets
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from robot_deudas import PROJECT, API_KEY, USER, AUTH_EMU, FS_EMU, valor  # noqa: E402
import urllib.request, urllib.error

BASE_FS = (f'http://{FS_EMU}' if FS_EMU else 'https://firestore.googleapis.com') + f'/v1/projects/{PROJECT}/databases/(default)/documents'
NOMBRE = f'projects/{PROJECT}/databases/(default)/documents'


class Falla(Exception):
    pass


def http(url, cuerpo=None, token=None, metodo='POST'):
    h = {'Content-Type': 'application/json'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    r = urllib.request.Request(url, data=None if cuerpo is None else json.dumps(cuerpo).encode(), headers=h, method=metodo)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, {'error': e.read().decode(errors='replace')[:300]}


def deco(v):
    """Convierte un valor de la API REST de Firestore a Python."""
    if 'integerValue' in v:
        return int(v['integerValue'])
    if 'doubleValue' in v:
        x = v['doubleValue']
        return int(x) if float(x).is_integer() else x
    if 'stringValue' in v:
        return v['stringValue']
    if 'booleanValue' in v:
        return v['booleanValue']
    if 'nullValue' in v:
        return None
    if 'arrayValue' in v:
        return [deco(x) for x in v['arrayValue'].get('values', [])]
    if 'mapValue' in v:
        return {k: deco(x) for k, x in v['mapValue'].get('fields', {}).items()}
    return v


def leer(path, token):
    code, r = http(f'{BASE_FS}/{path}', token=token, metodo='GET')
    if code == 404:
        return None
    if code != 200:
        raise Falla(f'no se pudo leer {path} ({code}): {r.get("error", "")[:160]}')
    return {k: deco(x) for k, x in r.get('fields', {}).items()}


def commit(writes, token):
    code, r = http(f'{BASE_FS}:commit', {'writes': writes}, token)
    if code != 200:
        raise Falla(f'({code}) {r.get("error", "")[:200]}')


def hoy_ar():
    # Fecha de hoy en hora argentina (UTC-3, sin horario de verano).
    return (datetime.now(timezone.utc) - timedelta(hours=3)).strftime('%Y-%m-%d')


def registro(path, campo, antes, ahora, origen):
    rid = f'{int(time.time() * 1000)}-{re.sub("[^a-z0-9]+", "-", (path + "-" + campo).lower())[:60]}-{secrets.token_hex(3)}'
    d = {'ts': int(time.time() * 1000), 'doc': path, 'campo': campo, 'antes': antes, 'ahora': ahora, 'origen': origen or '', 'por': USER}
    return {'update': {'name': f'{NOMBRE}/excelcambios/{rid}', 'fields': {k: valor(v) for k, v in d.items()}},
            'currentDocument': {'exists': False}}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    probar = '--probar' in sys.argv
    if not args:
        raise SystemExit('Falta la ruta de cambios-app.json.')
    pin = os.environ.get('LC_ROBOT_PIN', '').strip()
    if not pin:
        raise SystemExit('Falta la variable LC_ROBOT_PIN.')
    datos = json.load(open(args[0], encoding='utf-8'))
    base_auth = f'http://{AUTH_EMU}/identitytoolkit.googleapis.com' if AUTH_EMU else 'https://identitytoolkit.googleapis.com'
    code, s = http(f'{base_auth}/v1/accounts:signInWithPassword?key={API_KEY}',
                   {'email': f'{USER}@lascatalinas.app', 'password': pin, 'returnSecureToken': True})
    if code != 200:
        raise SystemExit(f'No se pudo entrar con el usuario {USER}: {s.get("error", "")[:200]}')
    tok = s['idToken']
    hechos = iguales = altas = ya = 0
    fallas = []
    cache = {}
    prodNuevos = 0
    for n in datos.get('productosNuevos', []):
        path = f'productos/{n["id"]}'
        try:
            if leer(path, tok) is not None:
                continue
            d = {k: v for k, v in n['datos'].items() if k in ('nombre', 'cat', 'unidad', 'estado', 'precioPorCant')}
            d.update({'origen': n.get('origen', ''), 'creadoPor': USER, 'creado': hoy_ar()})
            if not probar:
                commit([{'update': {'name': f'{NOMBRE}/{path}', 'fields': {k: valor(v) for k, v in d.items()}},
                         'currentDocument': {'exists': False}},
                        registro(path, '__nuevo', None, {'nombre': d.get('nombre', '')}, n.get('origen'))], tok)
            cache[path] = dict(d)
            prodNuevos += 1
            print(f'  alta {path} ({d.get("nombre", "")})')
        except Falla as e:
            fallas.append(f'{path} alta: {e}')
    for c in datos.get('cambios', []):
        path, campo, nuevo = c['doc'], c['campo'], c['valor']
        try:
            if path not in cache:
                cache[path] = leer(path, tok)
            actual = cache[path]
            if actual is None:
                raise Falla('el documento no existe en la app')
            antes = actual.get(campo)
            if antes == nuevo:
                iguales += 1
                continue
            if not probar:
                commit([{'update': {'name': f'{NOMBRE}/{path}', 'fields': {campo: valor(nuevo)}},
                         'updateMask': {'fieldPaths': [campo]}, 'currentDocument': {'exists': True}},
                        registro(path, campo, antes, nuevo, c.get('origen'))], tok)
            actual[campo] = nuevo
            hechos += 1
            print(f'  {path} {campo}: {antes!r} -> {nuevo!r}')
        except Falla as e:
            fallas.append(f'{path} {campo}: {e}')
    for n in datos.get('clientesNuevos', []):
        path = f'clientes/{n["id"]}'
        try:
            if leer(path, tok) is not None:
                ya += 1
                continue
            d = {k: v for k, v in n['datos'].items() if k not in ('saldoInicial',)}
            if d.get('preciosEsp'):
                d.pop('preciosEsp')
            d['origen'] = n.get('origen', '')
            d['creadoPor'] = USER
            d['creado'] = hoy_ar()  # la app usa la fecha de alta como texto AAAA-MM-DD
            if not probar:
                commit([{'update': {'name': f'{NOMBRE}/{path}', 'fields': {k: valor(v) for k, v in d.items()}},
                         'currentDocument': {'exists': False}},
                        registro(path, '__nuevo', None, {'nombre': d.get('nombre', '')}, n.get('origen'))], tok)
            altas += 1
            print(f'  alta {path} ({d.get("nombre", "")})')
        except Falla as e:
            fallas.append(f'{path} alta: {e}')
    try:
        if not probar:
            av = {'leido': datos.get('leido') or '', 'dudas': datos.get('dudas', []), 'avisos': datos.get('avisos', []),
                  'por': USER, 'escrito': datetime.now(timezone.utc).isoformat(timespec='seconds')}
            commit([{'update': {'name': f'{NOMBRE}/excel/avisos', 'fields': {k: valor(v) for k, v in av.items()}}}], tok)
    except Falla as e:
        fallas.append(f'excel/avisos: {e}')
    print(f'{"PRUEBA, no se escribió nada. " if probar else ""}Productos nuevos {prodNuevos}, cambiados {hechos}, ya iguales {iguales}, clientes nuevos {altas}, ya existían {ya}, fallas {len(fallas)}.')
    for f in fallas:
        print('FALLA', f)
    sys.exit(1 if fallas else 0)


if __name__ == '__main__':
    main()
