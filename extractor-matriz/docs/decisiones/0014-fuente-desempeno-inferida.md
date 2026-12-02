# ADR 0014 · Columna 60 (BH) `Fuente desempeño inferida`

- Estado: **Pedido por el responsable del dominio** el 2026-11-28 («donde dice No indica, se puede inferir de los
  encuestados y de los ítems preguntados»); el diseño (columna aparte, AC sin cambios) lo eligió en la app ese día.
  Las 24 inferencias quedan pendientes de su verificación.
- Fecha: 2026-11-28
- Se aparta de: `metadatos.columnas_con_encabezado` (59 → 60) y de la versión del libro (2.3 → 2.4). No cambia la regla
  de AC.
- Origen: `docs/AUDITORIA_constructo_y_fuente_desempeno.md`.

## Contexto

`How measure the employee perfomance` (AC) dice quién evaluó el desempeño, el moderador del sesgo de método común. Su
regla es estricta: si el artículo no lo declara, `No indica`, y no se infiere autoinforme por el formato Likert. Así
quedaron 24 de 79 filas sin fuente, aunque en casi todas solo respondieron los trabajadores o los ítems están en primera
persona.

## Decisión

| Col. | Letra | Columna | Quién la escribe |
|---|---|---|---|
| 60 | BH | `Fuente desempeño inferida` | El programa copia AC cuando AC está declarado (`derivada.tipo = copia`). Cuando AC dice `No indica`, la celda queda pendiente y la llena el auditor por encuestados e ítems. |

- Mismos 8 valores que AC.
- AC no cambia: sigue registrando lo que el artículo declara. BH es la que se usa en el análisis.
- Cada inferencia del auditor se escribe con `RevisarCelda.corregir` (queda `CORREGIDA`) y su motivo lleva confianza,
  bloque y cita literal, «pendiente de verificación humana». `migrar-libro` no la vuelve a calcular porque está revisada.
- Si después se corrige AC, `migrar-libro` refresca BH en las filas que nadie revisó.
- Nuevo tipo de derivación `copia` en `matriz/dominio/derivadas.py` (`de`, `pendiente_si`); el libro lo describe y el
  código solo lo interpreta.
- Detectabilidad (ADR 0011): nivel X, grupo Desempeño.

## Consecuencias

- 60 columnas en la grilla, la API y la exportación; pruebas con 60 columnas y una nueva para la copia.
- Aplicado el 2026-11-28 en `datos/extractor.db` (copia previa `datos/extractor.antes-fuente-inferida-20261128.db`):
  libro v2.4 publicado, 55 filas copiadas de AC y 24 inferidas por el auditor (20 Self perception, 3 Cifras
  organizacionales, 1 No indica). En `datos/test/extractor.db` (copia `datos/test/extractor.antes-fuente-inferida-20261128.db`)
  solo se publicó el libro y se copió AC; no se infirió nada.
- Las extracciones nuevas calculan BH al escribir la fila; el extractor no la escribe. Para que el extractor también
  infiera haría falta cambiar el esquema de salida y el validador (`recursos/validar_extraccion.py`): **propuesta**, no
  se aplica (sección 0).
