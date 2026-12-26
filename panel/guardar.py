"""Sube items.json y hitos.json a la base del panel. Uso: guardar.py <carpeta>"""
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

URL = "https://wlzzxarweohckbxyixmm.supabase.co/rest/v1/rpc/panel_guardar"
CLAVE_PUBLICA = "sb_publishable_5eQCh-RMwU3YMK2KtQs92g_0uckfma-"
carpeta = Path(sys.argv[1])
cuerpo = {n: json.loads((carpeta / f"{n}.json").read_text())["rows"] for n in ("items", "hitos")}
cuerpo["clave"] = os.environ["PANEL_CLAVE"]
try:
    urlopen(Request(URL, json.dumps(cuerpo).encode(), {"apikey": CLAVE_PUBLICA, "Content-Type": "application/json"}), timeout=30)
except HTTPError as e:
    sys.exit(f"No se han guardado los datos ({e.code}): {e.read().decode()}")
print("Datos guardados")
