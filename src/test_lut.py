import sys
from pathlib import Path

from lut import tabla_texto
from parser import cargar

nombre = sys.argv[1] if len(sys.argv) > 1 else "wireworld.ca"
ruta = Path(__file__).parent.parent / "modelos" / nombre
print(tabla_texto(cargar(ruta.read_text(encoding="utf-8"))))