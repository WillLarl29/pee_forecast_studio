"""
main.py — Punto de entrada de PEE Forecast Studio
Inicializa la aplicación, configura el logging y arranca la UI.
"""

import sys
import logging
from pathlib import Path

# ── Asegurar que el directorio raíz esté en el path ──────────
ROOT = Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ── Configurar logging antes de importar cualquier módulo ─────
from app.config import LOG_PATH, APP_NAME, APP_VERSION

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[
        logging.FileHandler(LOG_PATH, encoding='utf-8'),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)
log.info(f"Iniciando {APP_NAME} v{APP_VERSION}")

# ── Arrancar la aplicación ────────────────────────────────────
def main():
    try:
        from app.controller import AppController
        controller = AppController()
        controller.run()
    except Exception as e:
        log.exception(f"Error crítico al iniciar la aplicación: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
