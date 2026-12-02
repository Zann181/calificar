# Auditoría de `Constructo desempeño` (BE) y columna nueva `Fuente desempeño inferida` (BH)

Fecha: 2026-11-28. Base: `datos/extractor.db` (79 filas, 39 artículos). Fuente: el texto que MinerU ya extrajo
(`biblioteca_documentos.contenido`); no se volvió a leer ningún PDF ni se lanzó ninguna extracción. Las 16 citas de la
sección 2 se comprobaron por código como subcadenas literales del bloque citado (16 de 16).

## 1. Qué pasó con `Constructo desempeño` (BE)

| Fecha | Qué se hizo | Filas |
|---|---|---|
| 2026-11-21 | `migrar-libro` crea la columna vacía (libro v2.3, ADR 0008). Copia: `datos/extractor.antes-constructo-20261121.db` | 79 vacías |
| 2026-11-22 | El agente auditor (IA) escribe sus propuestas de confianza Alta y Media (`AUDITORIA_columnas_nuevas.md`) | 70 llenas |
| 2026-11-24 | Segunda ronda: 5 propuestas de confianza Media más (78, 130, 135, 137, 144). Copia: `datos/extractor.antes-constructo-media-20261124.db` | 75 llenas |

Estado hoy:

- **75 de 79 llenas, 4 vacías:** Singh 71, Shanmugam 98, Soyalin 133 y Kinderen 145. Son las de confianza Baja y esperan
  decisión humana desde el 24 de noviembre (propuestas: 71 Helping u OCB-Individual; 98 y 133 Job Performance Global;
  145 vacía o Job Performance Global; ver `AUDITORIA_columnas_BC_BG_vs_mineru.md`, sección 3).
- **Ninguna está verificada por una persona.** Las 75 están `CORREGIDA` con el motivo «propuesta del agente auditor (IA) …
  pendiente de verificación humana». La cita y el bloque están solo en el historial: la columna no exige evidencia
  (ADR 0008, punto 3), así que la celda no tiene evidencia anclada para el visor.
- **V30 (compatibilidad con `Desempeño`): 0 incompatibles** en las 75 con valor.
- Reparto: Job Performance Global 32, Contextual Performance 9, In-Role Behavior 7, Task Performance 4, Productivity 4,
  Innovation 3, Sales 3, Helping 2, Creativity 1, OCB-Organization 1, Otro 9 (indicadores organizacionales de Taris, Wang y Li).

### Incongruencias para decidir

| Qué | Filas | Detalle | Propuesta |
|---|---|---|---|
| Misma escala, tres códigos | Sattar 76, Samantara 139, Al-shami 135 | Lee y Allen (2002) queda como Contextual Performance en 76 y 139 y como OCB-Organization en 135 | Unificar: OCB-Organization si solo se usa la subescala OCBO (135); Contextual Performance si es el total OCBI + OCBO (76, 139) |
| `Tipo de desempeño` (M) dice «general» pero la escala es in-rol | Kundi 99 y 100, Sarfraz 132 | M = «Desempeño laboral (general)», L = In-rol, BE = In-Role Behavior (Williams y Anderson, 1991) | Corregir M a «Desempeño de tarea (in-rol)»; L y BE están bien |
| Job Performance Global como cajón | Cherng 130, Wright 108–109 y 116–119, Awada 123–128 | 40 % de las filas; mezcla compuestos (Wright), escalas propias (Cherng: compromiso + promoción + equipos) y escalas no descritas | Revisar 130: sus ítems no son desempeño en sentido estricto |
| Sales dudoso | Met 138 | Puntaje trimestral de metas; Productivity o Job Performance Global también valen (auditoría del 24-nov) | Decisión humana |

## 2. AC (`How measure the employee perfomance`) en «No indica»: inferencias para BH

AC dice «No indica» en **24 de 79 filas** porque su regla prohíbe inferir («No inferir autoinforme por el formato
Likert»). En casi todas, quiénes respondieron y cómo están redactados los ítems dicen la fuente. AC no se tocó: la
inferencia vive en la columna nueva BH (ADR 0014).

| Estudio | Artículo | BH inferida | Confianza | Bloque | Cita (literal de MinerU) | Por qué |
|---|---|---|---|---|---|---|
| 1 | Kumar (2022) | Self perception | Media | p03-b03 | «The study is based on a sample of 395 teachers» | Solo responden los docentes; el ítem está en tercera persona y no se nombra otro evaluador |
| 71 | Singh et al. (2023) | Self perception | Media | p06-b07 | «distribute 350 survey forms to employees» | Única fuente: encuesta a empleados; OCB en Likert |
| 75, 76 | Sattar et al. (2017) | Self perception | Alta | p04-b06 | «I fulfill responsibilities specified in job description» | Ítems en primera persona, respondidos por los subordinados (p04-b11) |
| 94 | Wu et al. (2014) | Self perception | Alta | p02-b14 | «Questionnaires about Undergraduates Subjective Well-being and Work Performance are sent to the former participants» | El cuestionario de desempeño lo responde el mismo participante |
| 98 | Shanmugam y Ganapathi (2019) | Self perception | Media | p02-b05 | «structured questionnaire is used to gather data from 300 employee of MSME» | Única fuente; la escala de desempeño no se describe |
| 122 | Alahbabi et al. (2021) | Self perception | Media | p03-b02 | «A self-administered questionnaire is used in this research to collect empirical data from the respondents» | Cuestionario autoadministrado; sin evaluadores externos |
| 123–128 | Awada et al. (2019) | Self perception | Media | p01-b10 | «The data was collected from 319 employees working in Abu Dhabi and Dubai using a questionnaire» | Única fuente (EP de 20 ítems, Hassna y Raza) |
| 129 | Magnier-Watanabe et al. (2020) | Self perception | Alta | p08-b04 | «asked for the respondents’ levels of agreement with the following statements» | Ítems dirigidos al encuestado («You are proficient…»); p09-b06 habla de cómo se evalúan a sí mismos |
| 131 | Li et al. (2022) | Self perception | Baja | p07-b07 | «Only gig workers were invited to answer the questionnaire» | El trabajador califica a la empresa: es percepción propia, no autoevaluación individual |
| 132 | Sarfraz et al. (2023) | Self perception | Alta | p07-b06 | «A self‐administered questionnaire and an empty envelope were provided to the employees» | Ítem en primera persona («I adequately performed my assigned duties») |
| 133 | Soyalin (2023) | Self perception | Media | p10-b03 | «Data were collected using the survey method» | Encuesta a 180 empleados; Kirkman y Rosen (1999) es, en origen, una escala para jefes |
| 135 | Al-shami et al. (2023) | Self perception | Media | p05-b03 | «The respondents in this study encompassed lecturers from two public universities in Malaysia» | Responden los docentes |
| 137 | Kara y Çetinel (2023) | Self perception | Media | p10-b04 | «The survey form includes demographical questions to gather information about employees» | Formulario a empleados con los ítems de desempeño |
| 140–142 | Oswald et al. (2015) | Cifras organizacionales | Alta | p08-b08 | «The subjects were asked to answer correctly as many different additions of five two-digit numbers as possible in 10 minutes» | Medida objetiva: sumas correctas contadas por el experimentador |
| 143 | Ma et al. (2021) | Self perception | Media | p04-b03 | «farm information such as land size and crop yields» | Rendimiento (kg/mu) declarado por el hogar en la encuesta CHFS |
| 145 | Kinderen y Khapova (2020) | No indica | Alta | p17-b04 | «A small selection of cross-sectional studies linked flourishing to employee job performance» | Revisión de la literatura: no hay medida propia |

Resumen: 20 Self perception, 3 Cifras organizacionales, 1 No indica. Confianza: 9 Alta, 14 Media, 1 Baja.

**Efecto en BH (79 filas):** Self perception 51, Supervisor/manager 14, Cifras organizacionales 10, Directivo sobre la
unidad 2, Clientes 1, No indica 1. Dos de cada tres efectos tienen felicidad y desempeño de la misma fuente
(autoinforme), que es el caso que infla r por sesgo de método común.

## 3. Pendientes para el responsable

1. Verificar las 24 inferencias de BH (en la app quedan `CORREGIDA`, con confianza, bloque y cita en el historial).
2. Decidir las 4 vacías de BE y las incongruencias de la sección 1.
3. Decidir si BE debe exigir evidencia (ADR 0008, punto 3); hoy la cita solo está en el historial.
4. Kozusznik, Peiró, Santoso y Bryson ya separaban filas por fuente; con BH se puede abrir el moderador «misma fuente»
   que el libro recomienda en AC.
