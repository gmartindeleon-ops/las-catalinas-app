#!/usr/bin/env python3
"""Sube a la app las deudas leídas de los Excel de OneDrive (documento excel/deudas).

Entra con el usuario "robot" (perfil Robot de Excel), que solo puede escribir ese documento.
El PIN se lee de la variable de entorno LC_ROBOT_PIN: no se guarda en ningún archivo.

Uso:  LC_ROBOT_PIN=...... python3 robot_deudas.py ruta/deuda-excel.json
Variables opcionales: LC_ROBOT_USER (por defecto robot), LC_PROJECT, LC_API_KEY,
FIREBASE_AUTH_EMULATOR_HOST y FIRESTORE_EMULATOR_HOST (para probar con el emulador).
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

PROJECT = os.environ.get('LC_PROJECT', 'las-catalinas-app')
API_KEY = os.environ.get('LC_API_KEY', 'AIzaSyDWeIN63lTcudvzw_vn3UIrgJTHknwrHgs')  # clave web pública del proyecto
USER = os.environ.get('LC_ROBOT_USER', 'robot')
AUTH_EMU = os.environ.get('FIREBASE_AUTH_EMULATOR_HOST')
FS_EMU = os.environ.get('FIRESTORE_EMULATOR_HOST')


def pedir(url, cuerpo, token=None, metodo='POST'):
    h = {'Content-Type': 'application/json'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    r = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), headers=h, method=metodo)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b'{}')
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors='replace')
        raise SystemExit(f'Error {e.code}: {detalle[:400]}')


def valor(v):
    """Convierte un valor de Python al formato de la API REST de Firestore."""
    if v is None:
        return {'nullValue': None}
    if isinstance(v, bool):
        return {'booleanValue': v}
    if isinstance(v, int):
        return {'integerValue': str(v)}
    if isinstance(v, float):
        return {'doubleValue': v}
    if isinstance(v, dict):
        return {'mapValue': {'fields': {str(k): valor(x) for k, x in v.items()}}}
    if isinstance(v, list):
        return {'arrayValue': {'values': [valor(x) for x in v]}}
    return {'stringValue': str(v)}


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Falta la ruta del JSON de deudas.')
    pin = os.environ.get('LC_ROBOT_PIN', '').strip()
    if not pin:
        raise SystemExit('Falta la variable LC_ROBOT_PIN.')
    datos = json.load(open(sys.argv[1], encoding='utf-8'))
    deudas = {k: (round(v) if isinstance(v, float) and v.is_integer() else v) for k, v in (datos.get('deudas') or {}).items()}
    doc = {'leido': datos.get('leido') or '', 'deudas': deudas, 'por': USER,
           'escrito': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    if datos.get('annieHoja') is not None:
        doc['annieHoja'] = datos['annieHoja']

    base_auth = f'http://{AUTH_EMU}/identitytoolkit.googleapis.com' if AUTH_EMU else 'https://identitytoolkit.googleapis.com'
    s = pedir(f'{base_auth}/v1/accounts:signInWithPassword?key={API_KEY}',
              {'email': f'{USER}@lascatalinas.app', 'password': pin, 'returnSecureToken': True})
    base_fs = f'http://{FS_EMU}' if FS_EMU else 'https://firestore.googleapis.com'
    url = f'{base_fs}/v1/projects/{PROJECT}/databases/(default)/documents/excel/deudas'
    pedir(url, {'fields': {k: valor(v) for k, v in doc.items()}}, s['idToken'], 'PATCH')
    print(f'Listo: {len(deudas)} deudas subidas (leído {doc["leido"]}).')


if __name__ == '__main__':
    main()
