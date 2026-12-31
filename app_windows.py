import os
import sys
import webview

SUBDOMINIO = "web-production-679a38db"
DOMINIO = "up.railway.app"
URL_SERVIDOR = f"https://{SUBDOMINIO}.{DOMINIO}/"

def ruta_recurso(relativa):
    base = getattr(sys, '_MEIPASS', os.path.abspath("."))
    return os.path.join(base, relativa)

if __name__ == '__main__':
    webview.create_window(
        title='SegurosPro — Sistema de Gestión de Seguros',
        url=URL_SERVIDOR,
        width=1280,
        height=800,
        min_size=(1024, 650),
    )
    webview.start(icon=ruta_recurso('segurospro_logo.ico'))
