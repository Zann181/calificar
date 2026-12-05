"""Raíz de composición: arma casos de uso con sus adaptadores y conecta contextos por eventos.

Es el único módulo que conoce a todos los contextos. Los puentes entre contextos
(ConsultaDeColumnas, FuenteDeMatriz) llaman a casos de uso del otro contexto: ningún contexto
lee tablas ajenas.
"""

from __future__ import annotations

import copy
import logging
import threading
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.compartido.db import RegistroProyecto, crear_motor, fabrica_de_sesiones
from app.compartido.dominio import ErrorDeDominio
from app.compartido.outbox import Despachador
from app.compartido.replica_sql import ReplicaDeProyecto, listar_proyectos
from app.config import Settings
from app.contextos.biblioteca.adaptadores.almacen import AlmacenEnBase, AlmacenEnDisco, AlmacenS3
from app.contextos.biblioteca.adaptadores.mineru import MineruHttp, _grilla
from app.contextos.biblioteca.adaptadores.replica import ReplicaDeBiblioteca
from app.contextos.biblioteca.adaptadores.repositorio_sql import UnidadDeTrabajoBibliotecaSql
from app.contextos.biblioteca.aplicacion.casos_de_uso import (
    AvanzarExtraccion,
    CargarPDF,
    CasosDeBiblioteca,
    ConsultasDeBiblioteca,
    ConvertirArticulo,
    ExcluirArticulo,
    ReactivarArticulo,
    ReintentarArticulo,
    RestablecerArticulos,
)
from app.contextos.biblioteca.dominio.articulo import EstadoArticulo
from app.contextos.biblioteca.puertos import AlmacenDeArchivos, ConversorPDF
from app.contextos.descubrimiento.adaptadores.cliente_http import ClienteCortes
from app.contextos.descubrimiento.adaptadores.comprobar_pdf import ComprobadorDePdfEnLinea
from app.contextos.descubrimiento.adaptadores.detectores_json import cargar_config
from app.contextos.descubrimiento.adaptadores.fuentes.registro import construir_fuentes
from app.contextos.descubrimiento.adaptadores.obtencion_pdf import ObtenerPdfAbierto
from app.contextos.descubrimiento.adaptadores.replica import BuzonDeDescubrimiento, ReplicaDeDescubrimiento
from app.contextos.descubrimiento.adaptadores.salud_fuentes import SaludDeFuentes as SaludDeFuentesArchivo
from app.contextos.descubrimiento.adaptadores.sitios import CatalogoDeSitiosJson, SesionesNoConectadas
from app.contextos.descubrimiento.adaptadores.tablas import (
    RepositorioDeAnalisisSql,
    RepositorioDeBusquedasSql,
    RepositorioDeCandidatosSql,
    RepositorioDePerfilesSql,
)
from app.contextos.descubrimiento.adaptadores.texto_pdf import LectorDeTextoPymupdf
from app.contextos.descubrimiento.aplicacion.analizar import AnalizarTextoCompleto
from app.contextos.descubrimiento.aplicacion.casos_de_uso import (
    CasosDeDescubrimiento,
    ConsultasDeDescubrimiento,
    DecidirSobreCandidatos,
    EjecutarBusqueda,
    FuenteNoDisponible,
    Lanzador,
    lanzar_en_hilo,
)
from app.contextos.descubrimiento.aplicacion.columnas import EvaluarCandidatos, GestionarPerfiles
from app.contextos.descubrimiento.aplicacion.importar import ImportarCandidatos
from app.contextos.descubrimiento.aplicacion.recibir import RecibirBusquedas
from app.contextos.descubrimiento.dominio.busqueda import Origen
from app.contextos.descubrimiento.dominio.completitud import ColumnaDelLibro
from app.contextos.descubrimiento.dominio.detectores import MotorDeDetectores
from app.contextos.descubrimiento.puertos import (
    ComprobadorDePdf,
    ExtraerTexto,
    FuenteDeLiteratura,
    ObtenerPdf,
    ResultadoDeCarga,
    SaludDeFuentes,
)
from app.contextos.exportacion.adaptadores.escritores import EscritorHeredadasOpenpyxl, ScriptEscritor
from app.contextos.exportacion.aplicacion.casos_de_uso import ExportarMatriz
from app.contextos.exportacion.puertos import FilaExportable, MatrizBase
from app.contextos.extraccion.adaptadores.claude_cli import ClaudeCli
from app.contextos.extraccion.adaptadores.pdf import LectorPyMuPdf
from app.contextos.extraccion.adaptadores.replica import ReplicaDeExtraccion
from app.contextos.extraccion.adaptadores.repositorio_sql import (
    ColaDeExtraccionesSql,
    UnidadDeTrabajoExtraccionSql,
)
from app.contextos.extraccion.adaptadores.validador import ScriptValidador
from app.contextos.extraccion.aplicacion.casos_de_uso import (
    CasosDeExtraccion,
    ConsultasDeExtraccion,
    ExtraerArticulo,
    ParametrosDelMotor,
)
from app.contextos.extraccion.aplicacion.ejecutor import (
    CONVIRTIENDO,
    ESPERANDO_MINERU,
    EjecutorDeExtracciones,
    PedidoDeExtraccion,
)
from app.contextos.extraccion.dominio.extraccion import Extraccion, Hallazgo
from app.contextos.extraccion.puertos import ArticuloParaExtraer, LibroVigente, ModeloDeLenguaje
from app.contextos.matriz.adaptadores.lector_excel import LectorExcel
from app.contextos.matriz.adaptadores.replica import ReplicaDeMatriz
from app.contextos.matriz.adaptadores.repositorio_sql import UnidadDeTrabajoMatrizSql
from app.contextos.matriz.aplicacion.casos_de_uso import (
    AgregarColumnasDelLibro,
    CasosDeMatriz,
    ConsultasDeMatriz,
    EscribirFilasDeExtraccion,
    EscribirFilasExtraidas,
    FilasDeExtraccion,
    ImportarMatriz,
    MarcarVersionDeFilas,
    ReasignarDocumento,
    RevisarCelda,
)
from app.contextos.normas.adaptadores.replica import ReplicaDeNormas
from app.contextos.normas.adaptadores.repositorio_sql import UnidadDeTrabajoNormasSql
from app.contextos.normas.aplicacion.casos_de_uso import CasosDeNormas, ConsultasDeNormas, PublicarLibro
from app.contextos.sincronizacion.adaptadores.cliente_http import CredencialesKeyring, fabrica_http
from app.contextos.sincronizacion.adaptadores.tablas import (
    EstadoDeNubeSql,
    LectoresSql,
    RepositorioDeDestinosSql,
    TransaccionLocalSql,
)
from app.contextos.sincronizacion.aplicacion.agente import AgenteDeSincronizacion
from app.contextos.sincronizacion.aplicacion.ingesta import Ingesta
from app.contextos.sincronizacion.aplicacion.restaurador import Restaurador
from app.contextos.sincronizacion.aplicacion.sincronizador import Sincronizador
from app.contextos.sincronizacion.puertos import (
    Credenciales,
    FabricaDeDestino,
    FuenteDeReplica,
    RepositorioDeDestinos,
)
from app.eventos_nube import Difusor

log = logging.getLogger("composicion")


class ColumnasDesdeNormas:
    """Implementa matriz.puertos.ConsultaDeColumnas con el caso de uso de Normas."""

    def __init__(self, normas: ConsultasDeNormas) -> None:
        self._normas = normas

    def columnas(self, proyecto_id: uuid.UUID) -> list[Any]:
        return self._normas.columnas(proyecto_id)

    def version_activa_id(self, proyecto_id: uuid.UUID) -> uuid.UUID:
        return self._normas.libro_activo(proyecto_id).id


class FuenteDesdeContextos:
    """Implementa exportacion.puertos.FuenteDeMatriz con consultas de Matriz y Normas."""

    def __init__(self, matriz: ConsultasDeMatriz, normas: ConsultasDeNormas, almacen: AlmacenDeArchivos) -> None:
        self._matriz, self._normas, self._almacen = matriz, normas, almacen

    def columnas(self, proyecto_id: uuid.UUID) -> list[Any]:
        return self._normas.columnas(proyecto_id)

    def libro(self, proyecto_id: uuid.UUID) -> dict[str, Any]:
        return self._normas.libro_activo(proyecto_id).contenido

    def base(self, proyecto_id: uuid.UUID) -> MatrizBase:
        base = self._matriz.base(proyecto_id)
        if base is None:
            raise LookupError("Primero importe la matriz vigente: la exportación parte de ese Excel")
        return MatrizBase(datos=self._almacen.leer(base.clave_almacen), hoja=base.hoja)

    def filas(self, proyecto_id: uuid.UUID) -> list[FilaExportable]:
        return [
            FilaExportable(
                estudio=f.estudio, origen=f.origen.value, valores=f.valores(),
                notas_heredadas=f.trazabilidad.get("notas_heredadas", {}),
                fila_excel_origen=f.trazabilidad.get("fila_excel_origen"),
                salida=f.trazabilidad.get("salida"), auditoria=f.trazabilidad.get("auditoria", []),
                lote=f.trazabilidad.get("lote"),
            )
            for f in self._matriz.todas(proyecto_id)
        ]


class ArticulosDesdeBiblioteca:
    """Implementa extraccion.puertos.FuenteDeArticulos con los casos de uso de Biblioteca."""

    def __init__(self, biblioteca: CasosDeBiblioteca) -> None:
        self._b = biblioteca

    def obtener(self, proyecto_id: uuid.UUID, articulo_id: uuid.UUID) -> ArticuloParaExtraer:
        articulo = self._b.consultas.articulo(proyecto_id, articulo_id)
        documento = self._b.consultas.documento(proyecto_id, articulo_id).a_dict()
        for b in documento["bloques"]:
            if b.get("tabla") and not b["tabla"]["es_imagen"]:
                b["tabla"]["filas_grilla"] = [" ".join(f) for f in _grilla(b["tabla"]["html"])]
        return ArticuloParaExtraer(articulo_id=articulo.id, nombre_archivo=articulo.nombre_archivo,
                                   pdf=self._b.almacen.leer(articulo.clave_almacen), documento=documento)

    def iniciar(self, proyecto_id: uuid.UUID, articulo_id: uuid.UUID, *, confirmar_reextraccion: bool,
                motivo: str | None) -> None:
        self._b.extraccion.iniciar(proyecto_id, articulo_id, confirmar_reextraccion=confirmar_reextraccion,
                                   motivo=motivo)

    def pasar_a_auditoria(self, proyecto_id: uuid.UUID, articulo_id: uuid.UUID) -> None:
        self._b.extraccion.auditar(proyecto_id, articulo_id)

    def fallar(self, proyecto_id: uuid.UUID, articulo_id: uuid.UUID, paso: str, mensaje: str) -> None:
        self._b.extraccion.fallar(proyecto_id, articulo_id, EstadoArticulo(paso), mensaje)


class NormasParaExtraccion:
    def __init__(self, normas: ConsultasDeNormas) -> None:
        self._normas = normas

    def libro_activo(self, proyecto_id: uuid.UUID) -> LibroVigente:
        v = self._normas.libro_activo(proyecto_id)
        return LibroVigente(id=v.id, contenido=v.contenido)


class NumeracionDesdeMatriz:
    def __init__(self, matriz: ConsultasDeMatriz) -> None:
        self._matriz = matriz

    def siguiente(self, proyecto_id: uuid.UUID) -> int:
        return self._matriz.siguiente_estudio(proyecto_id)


AUDITOR_EN_EXCEL = {"AUDITOR_EVIDENCIA": "Auditor de evidencia", "CODIFICADOR_CIEGO": "Codificador ciego",
                    "CONCILIADOR": "Conciliador"}


def hallazgo_para_excel(h: Hallazgo) -> dict[str, Any]:
    """Formato de la hoja Auditoria de escribir_matriz.py."""
    return {"estudio": h.estudio, "columna": h.columna, "auditor": AUDITOR_EN_EXCEL[h.auditor.value],
            "veredicto": h.veredicto.value.replace("_", " "), "hallazgo": h.detalle,
            "evidencia": h.evidencia_propuesta, "resolucion": h.resolucion,
            "estado": "Resuelto" if h.estado.value == "RESUELTO" else "Pendiente"}


def filas_de_extraccion(ext: Extraccion, umbral_acuerdo: float) -> FilasDeExtraccion:
    """Copia la salida con el ancla de cada evidencia, para que Matriz arme las celdas."""
    salida = copy.deepcopy(ext.salida)
    por_estudio = {int(f["fila"]["Estudio"]): f for f in salida}
    for a in ext.anclas:
        item = por_estudio.get(a.estudio) or {}
        evidencias = ((item.get("trazabilidad") or {}).get("evidencia") or {}).get(a.columna) or []
        if a.indice_evidencia < len(evidencias) and isinstance(evidencias[a.indice_evidencia], dict):
            evidencias[a.indice_evidencia]["ancla"] = a.a_dict()
    extra: dict[str, Any] = {"extraccion_id": str(ext.id), "acuerdo_campos_criticos": ext.acuerdo_campos_criticos,
                             "avisos_validador": ext.avisos_validador}
    acuerdo = ext.acuerdo_campos_criticos
    if acuerdo is not None and acuerdo < umbral_acuerdo:
        extra["aviso_acuerdo"] = (f"Acuerdo extractor-codificador ciego de {acuerdo:.2f} en campos críticos, "
                                  f"menor que {umbral_acuerdo:.2f}")
    return FilasDeExtraccion(articulo_id=ext.articulo_id, version_libro_id=ext.version_libro_id, salida=salida,
                             auditoria=[hallazgo_para_excel(h) for h in ext.hallazgos], trazabilidad_extra=extra)


class TitulosDesdeMatriz:
    """Puente: los títulos que ya tiene la matriz, para marcar «ya está en la matriz» en la pestaña Buscar."""

    def __init__(self, matriz: ConsultasDeMatriz) -> None:
        self._matriz = matriz

    def titulos(self, proyecto_id: uuid.UUID) -> list[str]:
        vistos: dict[str, None] = {}
        for fila in self._matriz.todas(proyecto_id):
            celda = fila.celdas.get("Title")
            if celda is not None and isinstance(celda.valor, str) and celda.valor.strip():
                vistos[celda.valor.strip()] = None
        return list(vistos)


class ColumnasDesdeNormasParaBuscar:
    """Puente: las columnas del libro vigente, con sus vocabularios, para el selector de la pestaña Buscar."""

    def __init__(self, normas: ConsultasDeNormas) -> None:
        self._normas = normas

    def columnas(self, proyecto_id: uuid.UUID) -> list[ColumnaDelLibro]:
        return [ColumnaDelLibro(clave=c.clave, encabezado=c.encabezado_excel,
                                valores_permitidos=tuple(c.valores_permitidos or ()), derivada=c.derivada is not None)
                for c in self._normas.columnas(proyecto_id)]


class CargadorDesdeBiblioteca:
    """Puente: entrega el PDF a Biblioteca con su caso de uso CargarPDF (mismo rechazo de duplicados por SHA-256)."""

    def __init__(self, biblioteca: CasosDeBiblioteca) -> None:
        self._biblioteca = biblioteca

    def cargar(self, proyecto_id: uuid.UUID, nombre_archivo: str, datos: bytes) -> ResultadoDeCarga:
        r = self._biblioteca.cargar.ejecutar(proyecto_id, nombre_archivo, datos)
        return ResultadoDeCarga(articulo_id=r.articulo_id, duplicado=r.duplicado, duplicado_de=r.duplicado_de,
                                error=r.error)


class PdfsDesdeBiblioteca:
    """Puente: el PDF de un artículo ya importado, para analizarlo sin bajarlo otra vez."""

    def __init__(self, biblioteca: CasosDeBiblioteca) -> None:
        self._biblioteca = biblioteca

    def leer(self, proyecto_id: uuid.UUID, articulo_id: uuid.UUID) -> bytes | None:
        try:
            articulo = self._biblioteca.consultas.articulo(proyecto_id, articulo_id)
            return self._biblioteca.almacen.leer(articulo.clave_almacen)
        except Exception:  # el artículo se borró o el archivo falta: se vuelve a la copia abierta
            return None


@dataclass
class Contenedor:
    ajustes: Settings
    fabrica: Callable[[], Session]
    almacen: AlmacenDeArchivos
    biblioteca: CasosDeBiblioteca
    normas: CasosDeNormas
    matriz: CasosDeMatriz
    extraccion: CasosDeExtraccion
    exportar: ExportarMatriz
    despachador: Despachador
    # None si MinerU no responde; si responde, su /salud ({} para conversores sin servicio, como el de pruebas).
    ejecutor: EjecutorDeExtracciones
    mineru: Callable[[], dict[str, Any] | None]
    convertir_nuevos: Callable[[], int]
    # Termina en segundo plano la conversión de un artículo detenido en CONVIRTIENDO (botón «Continuar»).
    terminar_conversion: Callable[[uuid.UUID, uuid.UUID], None]
    # Sincronización (ADR 0009): agente local hacia la nube e ingesta de la nube.
    destinos: RepositorioDeDestinos
    credenciales: Credenciales
    sincronizador: Sincronizador
    agente: AgenteDeSincronizacion
    ingesta: Ingesta
    restaurador: Restaurador
    lectores: LectoresSql
    difusor: Difusor
    # Pestaña «Buscar» (ADR 0011): solo en el equipo local; sin llamadas a modelos.
    descubrimiento: CasosDeDescubrimiento
    cliente_busqueda: ClienteCortes


def construir(ajustes: Settings, *, fabrica: Callable[[], Session] | None = None,
              almacen: AlmacenDeArchivos | None = None, conversor: ConversorPDF | None = None,
              modelo: ModeloDeLenguaje | None = None, credenciales: Credenciales | None = None,
              fabrica_de_destino: FabricaDeDestino | None = None,
              fuentes_de_busqueda: Mapping[str, FuenteDeLiteratura] | None = None,
              comprobador_pdf: ComprobadorDePdf | None = None,
              lanzar_busqueda: Lanzador | None = None, obtener_pdf: ObtenerPdf | None = None,
              extraer_texto: ExtraerTexto | None = None,
              salud_de_fuentes: SaludDeFuentes | None = None) -> Contenedor:
    if fabrica is None:
        fabrica = fabrica_de_sesiones(crear_motor(ajustes.database_url))
    if almacen is None and (ajustes.modo == "nube" or ajustes.almacen_en_base):
        almacen = AlmacenEnBase(fabrica)  # ADR 0009: la nube gratuita guarda los archivos en la base
    if almacen is None and ajustes.almacen_dir is not None:
        almacen = AlmacenEnDisco(ajustes.almacen_dir)
    if almacen is None:
        s3 = AlmacenS3(endpoint=ajustes.s3_endpoint, bucket=ajustes.s3_bucket, access_key=ajustes.s3_access_key,
                       secret_key=ajustes.s3_secret_key, endpoint_publico=ajustes.s3_endpoint_publico)
        s3.asegurar_bucket()
        almacen = s3
    if conversor is None:
        conversor = MineruHttp(ajustes.mineru_url, ajustes.mineru_tiempo_max)
    if modelo is None:
        modelo = ClaudeCli({"especializado": ajustes.modelo_especializado, "ligero": ajustes.modelo_ligero},
                           ajustes.claude_cli)

    def udt_bib() -> UnidadDeTrabajoBibliotecaSql:
        return UnidadDeTrabajoBibliotecaSql(fabrica)

    def udt_nor() -> UnidadDeTrabajoNormasSql:
        return UnidadDeTrabajoNormasSql(fabrica)

    def udt_mat() -> UnidadDeTrabajoMatrizSql:
        return UnidadDeTrabajoMatrizSql(fabrica)

    def udt_ext() -> UnidadDeTrabajoExtraccionSql:
        return UnidadDeTrabajoExtraccionSql(fabrica)

    biblioteca = CasosDeBiblioteca(
        cargar=CargarPDF(udt_bib, almacen), convertir=ConvertirArticulo(udt_bib, almacen, conversor),
        excluir=ExcluirArticulo(udt_bib), reactivar=ReactivarArticulo(udt_bib),
        reintentar=ReintentarArticulo(udt_bib), restablecer=RestablecerArticulos(udt_bib), consultas=ConsultasDeBiblioteca(udt_bib), almacen=almacen,
        extraccion=AvanzarExtraccion(udt_bib),
    )
    consultas_normas = ConsultasDeNormas(udt_nor)
    normas = CasosDeNormas(publicar=PublicarLibro(udt_nor), consultas=consultas_normas)
    consultas_matriz = ConsultasDeMatriz(udt_mat)
    columnas_de_normas = ColumnasDesdeNormas(consultas_normas)
    matriz = CasosDeMatriz(
        importar=ImportarMatriz(udt_mat, columnas_de_normas, LectorExcel(), almacen),
        consultas=consultas_matriz, marcar_version=MarcarVersionDeFilas(udt_mat),
        agregar_columnas=AgregarColumnasDelLibro(udt_mat, columnas_de_normas),
        reasignar_documento=ReasignarDocumento(udt_mat),
        escribir_extraidas=EscribirFilasExtraidas(udt_mat), revisar=RevisarCelda(udt_mat, columnas_de_normas),
        escribir_extraccion=EscribirFilasDeExtraccion(udt_mat, columnas_de_normas),
    )
    extraccion = CasosDeExtraccion(
        extraer=ExtraerArticulo(
            udt_ext, ArticulosDesdeBiblioteca(biblioteca), NormasParaExtraccion(consultas_normas),
            NumeracionDesdeMatriz(consultas_matriz), modelo,
            ScriptValidador(ajustes.recursos_dir / "validar_extraccion.py"), LectorPyMuPdf(),
            ParametrosDelMotor(max_iteraciones_validador=ajustes.max_iteraciones_validador,
                               umbral_similitud=ajustes.umbral_similitud,
                               concurrencia=ajustes.concurrencia_extraccion,
                               umbral_acuerdo=ajustes.umbral_acuerdo)),
        consultas=ConsultasDeExtraccion(udt_ext),
    )
    exportar = ExportarMatriz(
        FuenteDesdeContextos(consultas_matriz, consultas_normas, almacen), EscritorHeredadasOpenpyxl(),
        ScriptEscritor(ajustes.recursos_dir / "escribir_matriz.py"), almacen,
    )

    despachador = Despachador(fabrica)

    def preparar_extraccion(pedido: PedidoDeExtraccion, informar: Callable[[str], None]) -> None:
        """«Extraer» sobre un PDF sin convertir lo convierte primero con MinerU; si MinerU está apagado, espera."""
        limite = time.monotonic() + ajustes.espera_conversion_max
        reintentada = False  # un PDF que falló al convertirse se reintenta una vez; si vuelve a fallar, se informa
        while True:
            with candado_conversion:
                articulo = biblioteca.consultas.articulo(pedido.proyecto_id, pedido.articulo_id)
                estado = articulo.estado
                if (estado == EstadoArticulo.ERROR and not reintentada and articulo.error is not None
                        and articulo.error.paso == EstadoArticulo.CONVIRTIENDO):
                    biblioteca.reintentar.ejecutar(pedido.proyecto_id, pedido.articulo_id)
                    reintentada, estado = True, EstadoArticulo.NUEVO
                # Con el candado tomado nadie más convierte: un artículo en CONVIRTIENDO quedó a medias porque la
                # aplicación se cerró, y se retoma aquí (ConvertirArticulo no repite la transición si ya está en ese estado).
                if estado in (EstadoArticulo.NUEVO, EstadoArticulo.CONVIRTIENDO) and mineru() is not None:
                    informar(CONVIRTIENDO)
                    estado = biblioteca.convertir.ejecutar(pedido.proyecto_id, pedido.articulo_id)
            if estado == EstadoArticulo.ERROR:
                articulo = biblioteca.consultas.articulo(pedido.proyecto_id, pedido.articulo_id)
                if articulo.error is not None and articulo.error.paso == EstadoArticulo.CONVIRTIENDO:
                    raise ErrorDeDominio(f"«{pedido.nombre}»: la conversión falló; no se puede extraer (ver el registro)")
                return  # el error fue al extraer: ExtraerArticulo retoma la extracción desde ese paso
            if estado not in (EstadoArticulo.NUEVO, EstadoArticulo.CONVIRTIENDO):
                return
            if time.monotonic() > limite:
                raise ErrorDeDominio(f"«{pedido.nombre}»: no se convirtió a tiempo (¿MinerU apagado?)")
            informar(ESPERANDO_MINERU if estado == EstadoArticulo.NUEVO else CONVIRTIENDO)
            time.sleep(3)

    ejecutor = EjecutorDeExtracciones(extraccion.extraer, ajustes.extracciones_en_paralelo, preparar_extraccion,
                                      ColaDeExtraccionesSql(fabrica))

    def mineru() -> dict[str, Any] | None:
        salud = getattr(conversor, "salud", None)
        if salud is None:
            return {}
        try:
            return dict(salud())
        except Exception:
            return None

    candado_conversion = threading.Lock()  # una conversión a la vez, venga del barrido o de un pedido de extraer

    def convertir_nuevos() -> int:
        """Convierte los artículos que siguen en Nuevo, si MinerU responde. Devuelve cuántos intentó."""
        with fabrica() as s:
            proyectos = [p.id for p in s.scalars(select(RegistroProyecto)).all()]
        pendientes = [(pid, a) for pid in proyectos
                      for a in biblioteca.consultas.listar(pid, EstadoArticulo.NUEVO).articulos]
        if not pendientes or mineru() is None:
            return 0
        hechos = 0
        for pid, a in pendientes:
            with candado_conversion:
                if biblioteca.consultas.articulo(pid, a.id).estado == EstadoArticulo.NUEVO:  # otro pudo ganarle
                    biblioteca.convertir.ejecutar(pid, a.id)
                    hechos += 1
        return hechos

    def terminar_conversion(pid: uuid.UUID, aid: uuid.UUID) -> None:
        def correr() -> None:
            try:
                with candado_conversion:
                    if biblioteca.consultas.articulo(pid, aid).estado == EstadoArticulo.CONVIRTIENDO:
                        estado = biblioteca.convertir.ejecutar(pid, aid)
                        log.info("Artículo %s: conversión terminada: %s", str(aid)[:8], estado)
            except Exception:
                log.exception("Artículo %s: no se pudo terminar la conversión", str(aid)[:8])

        threading.Thread(target=correr, name=f"conversion-{str(aid)[:8]}", daemon=True).start()

    def al_cargar_articulo(datos: dict[str, Any]) -> None:
        # F1: la conversión corre en el despachador. En F3 la toma Orquestación (Trabajo + Dramatiq).
        pid, aid = uuid.UUID(datos["proyecto_id"]), uuid.UUID(datos["articulo_id"])
        if not ajustes.convertir_al_cargar:
            log.info("Artículo %s: cargado; queda en Nuevo hasta que se pulse su estado para convertir y extraer",
                     str(aid)[:8])
            return
        if biblioteca.consultas.articulo(pid, aid).estado == EstadoArticulo.NUEVO:
            if mineru() is None:
                log.warning("Artículo %s: MinerU no responde en %s; queda en Nuevo y se convertirá solo cuando "
                            "MinerU responda", str(aid)[:8], ajustes.mineru_url)
                return
            log.info("Artículo %s: el despachador inicia su conversión", str(aid)[:8])
            estado = biblioteca.convertir.ejecutar(pid, aid)
            log.info("Artículo %s convertido: %s", aid, estado)

    def al_publicar_libro(datos: dict[str, Any]) -> None:
        matriz.marcar_version.ejecutar(uuid.UUID(datos["proyecto_id"]), uuid.UUID(datos["version_libro_id"]))

    def al_completar_extraccion(datos: dict[str, Any]) -> None:
        # Sección 8.3, paso 9: Matriz escribe las filas y el artículo queda POR_REVISAR.
        pid, aid = uuid.UUID(datos["proyecto_id"]), uuid.UUID(datos["articulo_id"])
        ext = extraccion.consultas.obtener(pid, uuid.UUID(datos["extraccion_id"]))
        filas = matriz.escribir_extraccion.ejecutar(pid, filas_de_extraccion(ext, ajustes.umbral_acuerdo))
        biblioteca.extraccion.completar(pid, aid)
        log.info("Extracción %s: %d filas escritas", ext.id, len(filas))

    # Sincronización: cada contexto aporta sus agregados replicables; aquí se conectan (ADR 0009, sección 6.1).
    replica_biblioteca = ReplicaDeBiblioteca(fabrica, almacen)
    fuentes: list[FuenteDeReplica] = [ReplicaDeProyecto(fabrica), ReplicaDeNormas(fabrica), replica_biblioteca, ReplicaDeMatriz(fabrica),
               ReplicaDeExtraccion(fabrica), ReplicaDeDescubrimiento(fabrica)]
    destinos = RepositorioDeDestinosSql(fabrica)
    credenciales = credenciales or CredencialesKeyring()
    repo_busquedas, repo_candidatos = RepositorioDeBusquedasSql(fabrica), RepositorioDeCandidatosSql(fabrica)
    buzon = BuzonDeDescubrimiento(fabrica, RecibirBusquedas(repo_busquedas, repo_candidatos,
                                                            TitulosDesdeMatriz(consultas_matriz)))
    sincronizador = Sincronizador(fuentes, almacen, destinos, credenciales, fabrica_de_destino or fabrica_http,
                                  buzon=buzon)
    restaurador = Restaurador(fuentes, almacen, TransaccionLocalSql(fabrica))
    agente = AgenteDeSincronizacion(sincronizador, destinos, restaurador=restaurador)
    difusor = Difusor()
    ingesta = Ingesta(fuentes, EstadoDeNubeSql(fabrica), almacen, replica_biblioteca.archivos_guardados,
                      lambda: listar_proyectos(fabrica), difusor.publicar, buzon=buzon)
    if ajustes.modo == "local":
        for evento in ("ArticuloCargado", "ArticuloConvertido", "ConversionFallida", "ArticuloExcluido",
                       "EstadoDeArticuloCambiado", "ExtraccionCompletada", "ExtraccionFallida", "FilaEscrita",
                       "CeldaAprobada", "CeldaCorregida", "CeldaRechazada", "FilaAprobada", "LibroPublicado"):
            despachador.suscribir(evento, lambda _d: agente.notificar())

    despachador.suscribir("ArticuloCargado", al_cargar_articulo)
    despachador.suscribir("LibroPublicado", al_publicar_libro)
    despachador.suscribir("ExtraccionCompletada", al_completar_extraccion)

    # Descubrimiento de literatura (ADR 0011). El catálogo de sitios con credenciales es una lista abierta de datos.
    catalogo_sitios = CatalogoDeSitiosJson(ajustes.sitios_con_credenciales)
    cliente_busqueda = ClienteCortes(contacto=ajustes.contacto_api, sitios=catalogo_sitios.todos(),
                                     cache_dir=ajustes.busqueda_cache_dir, pausa_min_s=ajustes.busqueda_pausa_s)
    fuentes_busqueda = dict(fuentes_de_busqueda) if fuentes_de_busqueda is not None else construir_fuentes(
        cliente_busqueda, ajustes)

    def avisar_cambio(proyecto_id: uuid.UUID) -> None:
        if ajustes.modo == "local":
            agente.notificar(proyecto_id)  # las búsquedas y decisiones llegan solas a la nube (ADR 0012)

    sesiones_busqueda = SesionesNoConectadas()
    salud_fuentes = salud_de_fuentes or SaludDeFuentesArchivo(ajustes.busqueda_estado_fuentes)
    no_disponibles = (
        FuenteNoDisponible("scielo", "SciELO (su buscador)", "El robots.txt de search.scielo.org prohíbe la lectura automatizada "
                           "de todo el sitio. Sus artículos con DOI llegan por OpenAlex y Crossref."),
        FuenteNoDisponible("dialnet", "Dialnet", "El robots.txt de Dialnet prohíbe leer /buscar/ y no tiene API. Sus artículos con "
                           "DOI llegan por OpenAlex y Crossref; los demás, súbalos a mano desde Artículos."),
    )
    repo_analisis = RepositorioDeAnalisisSql(fabrica)
    pdf_abierto = obtener_pdf or ObtenerPdfAbierto(cliente_busqueda, contacto=ajustes.contacto_api)
    motor_detectores = MotorDeDetectores(cargar_config(ajustes.recursos_dir))
    perfiles_busqueda = GestionarPerfiles(RepositorioDePerfilesSql(fabrica),
                                          ColumnasDesdeNormasParaBuscar(consultas_normas), motor_detectores)
    descubrimiento = CasosDeDescubrimiento(
        buscar=EjecutarBusqueda(repo_busquedas, repo_candidatos, fuentes_busqueda, TitulosDesdeMatriz(consultas_matriz),
                                sesiones_busqueda, comprobador_pdf or ComprobadorDePdfEnLinea(cliente_busqueda),
                                lanzar_busqueda or lanzar_en_hilo, salud=salud_fuentes,
                                al_cambiar=avisar_cambio,
                                origen=Origen.NUBE if ajustes.modo == "nube" else Origen.EQUIPO),
        al_cambiar=avisar_cambio,
        consultas=ConsultasDeDescubrimiento(repo_busquedas, repo_candidatos, fuentes_busqueda, catalogo_sitios,
                                            sesiones_busqueda, salud_fuentes, no_disponibles),
        decidir=DecidirSobreCandidatos(repo_candidatos), perfiles=perfiles_busqueda,
        evaluar=EvaluarCandidatos(repo_candidatos, perfiles_busqueda, motor_detectores, repo_analisis),
        analizar=AnalizarTextoCompleto(repo_candidatos, pdf_abierto, PdfsDesdeBiblioteca(biblioteca),
                                       extraer_texto or LectorDeTextoPymupdf(), repo_analisis, motor_detectores),
        importar=ImportarCandidatos(
            repo_candidatos, pdf_abierto,
            CargadorDesdeBiblioteca(biblioteca)))

    return Contenedor(ajustes=ajustes, fabrica=fabrica, almacen=almacen, biblioteca=biblioteca, normas=normas,
                      matriz=matriz, extraccion=extraccion, exportar=exportar,
                      despachador=despachador, ejecutor=ejecutor, mineru=mineru,
                      convertir_nuevos=convertir_nuevos, terminar_conversion=terminar_conversion,
                      destinos=destinos, credenciales=credenciales, sincronizador=sincronizador, agente=agente,
                      ingesta=ingesta, restaurador=restaurador, lectores=LectoresSql(fabrica), difusor=difusor,
                      descubrimiento=descubrimiento, cliente_busqueda=cliente_busqueda)
