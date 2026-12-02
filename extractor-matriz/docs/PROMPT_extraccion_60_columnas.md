# Prompt para extraer una tanda nueva de artículos (60 columnas, libro v2.4)

Cómo se usa: abra una sesión nueva de Claude Code en `C:/Users/maleg/Music/ZANN/calificar`, llene los cuatro datos
de la sección «Datos de esta tanda» y pegue todo el bloque. Es el mismo proceso con el que se hizo
`Matriz_actualizacion_2023-2026.xlsx` (97 PDF, 182 filas), con los fallos de esa corrida ya corregidos.

---

```text
Vas a llenar la matriz de síntesis de la revisión sistemática «felicidad en el trabajo y desempeño laboral» con los
PDF de una carpeta nueva: las 60 columnas del libro de códigos v2.4, una salida validada por artículo y un Excel final
con el informe de faltantes. Eres el orquestador: preparas, repartes el trabajo entre agentes, revisas y consolidas.

## Datos de esta tanda
- CARPETA_PDF = <ruta absoluta de la carpeta con los PDF nuevos>
- DOC_INICIAL = 145        (la tanda 2023-2026 usó los Documento 48 a 144)
- ESTUDIO_INICIAL = 254    (la tanda 2023-2026 usó los Estudio 72 a 253)
- FECHA = <AAAA-MM-DD de hoy>

## Rutas fijas
- REPO = C:/Users/maleg/Music/ZANN/calificar/extractor-matriz
- PY = REPO/backend/.venv/Scripts/python.exe (corre siempre con PYTHONIOENCODING=utf-8)
- LIBRO = REPO/recursos/Libro_de_codigos_extraccion_v2.json (v2.4, 60 columnas; es la norma)
- VALIDADOR = REPO/recursos/validar_extraccion.py ; ESCRITOR = REPO/recursos/escribir_matriz.py
- PLANTILLA = REPO/recursos/Matriz_de_sintesis_con_notas.xlsx (matriz original, 71 filas)
- KIT = C:/Users/maleg/Downloads/acualizacion 2023-2026-20261128T195152Z-1-001/acualizacion 2023-2026/_trabajo_matriz
  (scripts de la tanda anterior: mineru_lote.sh, mineru_a_texto.py, consolidar.py, libro_normativo.json,
  ENCARGO_EXTRACTOR_MINERU.md, problemas_libro.md)
- TRABAJO = CARPETA_PDF/_trabajo_matriz (créala; todo lo de esta tanda vive ahí)

## Reglas que no se negocian
- No modifiques el repositorio: ni el libro, ni validar_extraccion.py, ni escribir_matriz.py, ni el código. Las dudas
  del libro se anotan como propuestas en TRABAJO/problemas_libro.md para Pablo Erazo, responsable del dominio.
- Ningún dato sin página del PDF, ubicación y cita textual literal. Nada de conocimiento externo. Un faltante real es
  un resultado válido: nunca se inventa un dato para llenar una celda.
- Como máximo 5 agentes a la vez, todos con Sonnet. El límite de uso corta las corridas: trabaja por lotes y lleva en
  TRABAJO/hechos.txt los ID ya validados, para poder reanudar sin repetir.
- Si algo no está definido en el libro, detente y pregunta; no tomes decisiones de dominio.

## Paso 1. Preparar
1. Copia del KIT a TRABAJO: mineru_lote.sh, mineru_a_texto.py, consolidar.py, libro_normativo.json y
   ENCARGO_EXTRACTOR_MINERU.md. Comprueba que libro_normativo.json tenga las 60 columnas del LIBRO actual; si el libro
   cambió de versión, regenéralo con las mismas claves (prompt_para_el_extractor, protocolo_de_extraccion,
   como_se_construye_cada_fila, vocabularios_controlados, trazabilidad_por_fila, validaciones_automaticas,
   esquema_de_salida, ejemplo_verificado y columnas[*].{posicion, descripcion, instruccion_operativa}).
2. Ajusta en las copias las rutas fijas de la tanda anterior: SRC y DST en mineru_lote.sh, las rutas SC del encargo,
   `estudio = 72` en consolidar.py → ESTUDIO_INICIAL, y la vía de identificación del encargo («actualización
   2023-2026» → el nombre de esta tanda).
3. Escribe TRABAJO/asignacion.txt: una línea `<ID> <Documento>` por PDF, en orden alfabético del archivo, con
   Documento desde DOC_INICIAL. El ID es el nombre del PDF sin extensión.
4. Antes de extraer nada, muéstrame cuántos PDF hay, la asignación y si hay PDF duplicados o que ya estén en la matriz
   2023-2026 (compara título y DOI). Espera mi visto bueno.

## Paso 2. Convertir con MinerU
1. Comprueba qué puerto responde a /salud (8001 si la app del extractor está abierta, 8011 en la tanda anterior). Si
   ninguno responde, dime cómo levantarlo según REPO/servicio-mineru/INSTALAR.md; no sigas sin MinerU.
2. Corre mineru_lote.sh en segundo plano (repetible: salta lo hecho) y luego
   `PY mineru_a_texto.py TRABAJO/mineru TRABAJO/txt_mineru`. Cada PDF debe quedar con su .txt por página.

## Paso 3. Extraer (agentes, lotes de hasta 5)
Cada agente recibe el encargo de abajo y una lista corta de ID. Revisa cada respuesta y que el validador dé 0 errores
antes de anotar el ID en hechos.txt.

--- ENCARGO PARA CADA AGENTE EXTRACTOR ---
Eres el Agente Extractor de la matriz felicidad en el trabajo y desempeño laboral. Tus artículos: <lista ID=Documento>.
1. Lee una vez TRABAJO/libro_normativo.json: primero prompt_para_el_extractor; luego protocolo_de_extraccion,
   como_se_construye_cada_fila, vocabularios_controlados, columnas[*].instruccion_operativa, trazabilidad_por_fila,
   validaciones_automaticas y esquema_de_salida; usa ejemplo_verificado.salida como modelo de formato.
2. Lee el artículo completo en TRABAJO/txt_mineru/<ID>.txt (marcas `=== PAGINA n ===`, n = página del PDF; tablas
   como filas `a | b`). Si una tabla clave no se lee, abre CARPETA_PDF/<ID>.pdf con Read y `pages`, y marca
   leido_de_figura = true.
3. Datos del equipo: Documento = el asignado; Estudio = Documento*10 + k (provisional, el orquestador renumera);
   Covidence # = null; via_de_identificacion = "Otros métodos: <nombre de la tanda>, archivo <ID>.pdf";
   extractor = "Agente Extractor (Claude)"; fecha_extraccion = FECHA; verificador = null.
4. Abre filas con regla_para_abrir_una_fila_nueva. Llena las 54 columnas del esquema más «Constructo desempeño». No
   llenes ID muestra, Método obtención r, Cultura Hofstede, Conjunto MA ni Fuente desempeño inferida (las deriva el
   orquestador), pero sí trazabilidad.id_muestra, trazabilidad.metodo_obtencion_r y trazabilidad.motivo_decision_inclusion
   empezando por «Condición <n>:».
5. Ninguna columna queda sin decidir. Si no hay dato, va su código (No indica, No indica (no significativo) o No aplica);
   en las columnas numéricas el valor va null y el código en trazabilidad.estado_del_dato. «Muestra» y «Constructo
   desempeño» nunca quedan vacías sin código.
6. Coeficientes: copia r y beta felicidad–desempeño con su signo, tal como están en la tabla (fila, columna y página),
   y anota en trazabilidad si el r es Pearson observado, correlación entre compuestos PLS o entre latentes CB-SEM. Si
   solo hay efecto indirecto u otra cifra, no la pongas como r ni como beta.
7. Si el artículo no mide cuantitativamente felicidad y desempeño (revisión, cualitativo, teórico, una sola de las
   variables), abre UNA fila con lo que sí se puede llenar, Incluir = No según el árbol, y explica en
   trazabilidad.advertencias_pendientes empezando con "DESCARTE: ".
8. Cada valor con evidencia lleva pagina_pdf, ubicacion y cita_textual literal y contigua de 25 palabras como máximo,
   copiada del .txt (el validador la busca literal). En Cita usa el apellido completo del primer autor (p. ej. «Solís
   Granda et al.»); si el validador lo recorta, anótalo con "LIBRO: ".
9. Toda inferencia va a trazabilidad.inferencias; toda contradicción del artículo a discrepancias_en_el_articulo. Si una
   regla del libro obliga a escribir algo falso o no cubre el caso, no lo fuerces: "LIBRO: <clave> | <propuesta>" en
   advertencias_pendientes.
10. Guarda solo el arreglo JSON en TRABAJO/salidas/<ID>.json (usa Write) y ejecuta
    `PYTHONIOENCODING=utf-8 PY VALIDADOR TRABAJO/salidas/<ID>.json LIBRO TRABAJO/txt_mineru/<ID>.txt`.
    Corrige hasta 0 errores sin inventar datos. No toques nada fuera de TRABAJO/salidas/.
Respuesta final, una línea por artículo:
`<ID> | Doc <n> | filas <k> | Incluir <valores> | r <valores> | beta <valores> | N <valores> | errores 0 | faltantes: <columnas>`
y después los problemas del libro, uno por línea.
--- FIN DEL ENCARGO ---

## Paso 4. Auditar (otro agente, nunca el mismo que extrajo; lotes de hasta 5)
La tanda anterior quedó sin auditoría y con la columna 60 sin inferir. Esta vez, por cada artículo, un Agente Auditor:
1. Verifica contra el PDF r, beta, N, signo y la fila/columna de la tabla de cada fila; también Incluir y Desempeño.
2. Donde «How measure the employee perfomance» (AC) dice No indica, infiere «Fuente desempeño inferida» (BH) por los
   encuestados y los ítems (ADR 0014), con uno de los 8 valores de AC, página, cita literal, confianza y la nota
   «pendiente de verificación humana». Si no se puede inferir, BH queda No indica.
3. Revisa constructos dudosos como felicidad (p. ej. pasión, metas, compromiso afectivo, GHQ) y años inferidos.
4. Escribe TRABAJO/auditoria/<ID>.json: una lista de hallazgos con estudio, columna, auditor, veredicto
   (Confirmado / Corregir / Dudoso), hallazgo, resolucion y estado (Resuelto / Pendiente), más las inferencias de BH.
No corrige las salidas: tú (orquestador) aplicas las correcciones confirmadas, vuelves a validar y marcas Resuelto.

## Paso 5. Consolidar y armar el Excel
1. Adapta consolidar.py (solo la copia en TRABAJO) para que: tome BH de las inferencias del auditor cuando AC sea
   No indica y las registre en trazabilidad.inferencias (salen en amarillo); junte TRABAJO/auditoria/*.json en
   auditoria.json y se lo pase a ESCRITOR como quinto argumento (llena la hoja Auditoria).
2. Corre: `PY consolidar.py TRABAJO REPO CARPETA_PDF "CARPETA_PDF/Matriz_<nombre de la tanda>.xlsx"`.
   Renumera Estudio desde ESTUDIO_INICIAL, deriva ID muestra, Método obtención r, Cultura Hofstede, Conjunto MA y BH,
   vuelve a validar cada salida y escribe las hojas Resumen por artículo, Faltantes, Columnas más faltantes,
   Extracción completa.csv, Guía de columnas, Trazabilidad y Auditoria.
3. Criterio de selección (Pablo Erazo, 2026-11-30): lo indispensable es la correlación O el beta
   felicidad–desempeño; las demás columnas pueden faltar y se informan comparadas con la matriz original de 71 filas.

## Paso 6. Informe final (corto, sin elogios)
- Artículos y filas; seleccionados (solo r, r y beta, solo beta) y descartados con su motivo.
- Cuántos entran de verdad al metaanálisis: filas por Conjunto MA (ser «seleccionado» no es entrar al MA) y
  cuántos artículos tienen al menos una fila fuera de «Excluir».
- Llenado por columna (dato / No indica / No aplica / vacío) y las columnas que más faltan frente a la original.
- Países sin dato en la tabla IDV de Cultura Hofstede (es un pendiente del libro, no se inventa).
- Hallazgos de auditoría pendientes y valores que conviene verificar a mano en el PDF.
- Propuestas para el libro de códigos (de problemas_libro.md), para que las decida Pablo.
Deja TRABAJO/PENDIENTES.md con el estado y los comandos para reanudar.
```
