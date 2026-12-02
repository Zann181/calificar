"""Carga en la app las extracciones ya hechas con MinerU (carpetas `_trabajo_matriz` de las tandas por lotes).

Por cada tanda toma `salida_consolidada.json` (filas finales: Estudio renumerado y columnas derivadas), `asignacion.txt`
(ID del PDF → Documento), los PDF y los zip de MinerU (`mineru/<ID>.zip`). Carga cada PDF, lo convierte con el zip guardado
(sin llamar al servicio MinerU), ancla cada cita según la sección 8.4 y escribe las filas EXTRAÍDAS en la matriz.

Uso (desde backend/, con la base sembrada; hace antes una copia de la base):
    .venv/Scripts/python ../herramientas/cargar_extraidas_mineru.py ESTUDIO_INICIAL DOCUMENTO_INICIAL \
        <nombre_lote> <carpeta_pdf> <_trabajo_matriz> [<nombre_lote> <carpeta_pdf> <_trabajo_matriz> ...]

Las tandas traen su propia numeración (Estudio desde 72, Documento desde 48), que choca con las filas que ya están en la
base. Aquí se renumeran de corrido desde ESTUDIO_INICIAL y DOCUMENTO_INICIAL (y el ID muestra) y cada fila lleva el nombre
de su lote en `trazabilidad["lote"]` para colorearla en la grilla. La correspondencia queda en datos/correspondencia_lotes.csv.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

HERR = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("demo_interfaz", HERR / "demo_interfaz.py")
assert _spec and _spec.loader
demo = importlib.util.module_from_spec(_spec)
sys.modules["demo_interfaz"] = demo
_spec.loader.exec_module(demo)

from app.composicion import construir  # noqa: E402
from app.config import settings  # noqa: E402
from app.contextos.biblioteca.adaptadores.mineru import ConversorFijo  # noqa: E402
from app.contextos.biblioteca.dominio.articulo import EstadoArticulo  # noqa: E402


def _auditoria(trabajo: Path, id_pdf: str) -> list[dict[str, Any]]:
    ruta = trabajo / "auditoria" / f"{id_pdf}.json"
    if not ruta.exists():
        return []
    d = json.loads(ruta.read_text(encoding="utf-8"))
    return [h for h in d if isinstance(h, dict)] if isinstance(d, list) else []


def main(est0: int, doc0: int, tandas: list[tuple[str, Path, Path]]) -> None:
    items_de = {t: json.loads((t / "salida_consolidada.json").read_text(encoding="utf-8")) for _, _, t in tandas}
    todas = [it["fila"] for v in items_de.values() for it in v]
    d_est = est0 - min(int(f["Estudio"]) for f in todas)
    d_doc = doc0 - min(int(f["Documento"]) for f in todas)
    correspondencia = ["lote,id_pdf,documento_original,documento_app,estudio_original,estudio_app"]
    with tempfile.TemporaryDirectory() as tmp:
        trabajos = []
        for lote, pdfs, trabajo in tandas:
            asign = dict(l.split() for l in (trabajo / "asignacion.txt").read_text(encoding="utf-8").splitlines() if l.strip())
            por_doc = defaultdict(list)
            inv = {int(d): i for i, d in asign.items()}
            for it in copy.deepcopy(items_de[trabajo]):
                f, t = it["fila"], it["trazabilidad"]
                d0, e0 = int(f["Documento"]), int(f["Estudio"])
                f["Documento"], f["Estudio"] = d0 + d_doc, e0 + d_est
                for cont, clave in ((f, "ID muestra"), (t, "id_muestra")):
                    if isinstance(cont.get(clave), str):
                        cont[clave] = re.sub(rf"^D{d0}-", f"D{d0 + d_doc}-", cont[clave])
                t["lote"] = lote
                t["numeracion_original"] = {"documento": d0, "estudio": e0}
                correspondencia.append(f"{lote},{inv.get(d0, '?')},{d0},{d0 + d_doc},{e0},{e0 + d_est}")
                por_doc[d0 + d_doc].append(it)
            for id_pdf, doc in asign.items():
                pdf = pdfs / f"{id_pdf}.pdf"
                sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
                shutil.copy(trabajo / "mineru" / f"{id_pdf}.zip", Path(tmp) / f"{sha}.zip")
                trabajos.append((id_pdf, pdf, sha, trabajo, por_doc.get(int(doc) + d_doc, [])))
        c = construir(settings(), conversor=ConversorFijo(Path(tmp)))
        pid = demo._proyecto(c)
        for id_pdf, pdf, _, _, _ in trabajos:
            r = c.biblioteca.cargar.ejecutar(pid, pdf.name, pdf.read_bytes())
            if r.error:
                print(f"ERROR carga {pdf.name}: {r.error}")
        arts = {a.huella_sha256: a for a in c.biblioteca.consultas.listar(pid).articulos}
        filas, sin = [], []
        for id_pdf, pdf, sha, trabajo, items in trabajos:
            art = arts.get(sha)
            if art is None or not items:
                sin.append(id_pdf)
                continue
            if art.estado != EstadoArticulo.LISTO:
                est = c.biblioteca.convertir.ejecutar(pid, art.id)
                if str(est).split(".")[-1] != "LISTO":
                    print(f"{id_pdf}: conversión {est}")
            doc = c.biblioteca.consultas.documento(pid, art.id)
            aud = _auditoria(trabajo, id_pdf)
            niveles: dict[str, int] = defaultdict(int)
            for it in items:
                f = demo.armar_fila(c, pid, art.id, it, doc, aud)
                f.trazabilidad.pop("origen_demo", None)  # etiqueta de la prueba F0, no aplica aquí
                f.trazabilidad["lote"] = it["trazabilidad"]["lote"]
                f.trazabilidad["numeracion_original"] = it["trazabilidad"]["numeracion_original"]
                for celda in f.celdas.values():
                    for e in celda.evidencias:
                        niveles[(e.ancla or {}).get("nivel", "?")] += 1
                filas.append(f)
            print(f"{id_pdf}: {len(items)} filas · anclas {dict(niveles)}", flush=True)
        reemplazadas = c.matriz.escribir_extraidas.ejecutar(pid, filas)
        print(f"\n{len(filas)} filas extraídas escritas; {reemplazadas} heredadas reemplazadas; sin cargar: {sin}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 5 or (len(a) - 2) % 3:
        sys.exit(__doc__)
    main(int(a[0]), int(a[1]), [(a[i], Path(a[i + 1]), Path(a[i + 2])) for i in range(2, len(a), 3)])
