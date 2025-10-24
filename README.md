# Clasificador Inteligente de Licitaciones - Construcción

Sistema automatizado que analiza licitaciones públicas de Chile usando IA (Cerebras - Llama 3.1 8B) para detectar y clasificar proyectos del rubro de construcción.

---

## 1. Instrucciones de Ejecución

### Requisitos Previos

- Python 3.8 o superior
- Conexión a internet
- API Key de Cerebras (obtener en: https://cloud.cerebras.ai/)
- Ticket de Mercado Público (obtener en: https://www.mercadopublico.cl/)

### Pasos para Ejecutar

**1. Instalar dependencias:**
```bash
pip install -r requirements.txt
```

**2. Configurar credenciales:**

Editar el archivo `clasificador.py` en las líneas 8-9:
```python
CEREBRAS_API_KEY = "tu_api_key_aqui"
MERCADO_PUBLICO_TICKET = "tu_ticket_aqui"
```

**3. Ejecutar el programa:**
```bash
python clasificador.py
```

**4. Interacción:**

- El programa mostrará el prompt utilizado
- Presionar Enter para iniciar el análisis
- Al finalizar, opción de guardar resultados en archivo (s/n)

---

## 2. Dependencias

### Librerías Requeridas
```
requests>=2.31.0
cerebras-cloud-sdk>=1.0.0
```

### Instalación
```bash
pip install requests cerebras-cloud-sdk
```

O usando el archivo `requirements.txt`:
```bash
pip install -r requirements.txt
```

### Descripción de Dependencias

- **requests**: Cliente HTTP para consumir la API REST de Mercado Público
- **cerebras-cloud-sdk**: SDK oficial para acceder a modelos LLM de Cerebras (Llama 3.1 8B)

---

## 3. Descripción del Flujo Implementado

### Arquitectura General
```
API Mercado Público → Clasificación IA → Enriquecimiento → Ranking TOP 5
```

### Proceso Detallado

**FASE 1: Obtención de Licitaciones**

- Endpoint: `GET /servicios/v1/publico/licitaciones.json`
- Parámetros: `ticket`, `estado=activas`
- Resultado: 100 licitaciones con datos básicos (nombre, código, fecha de cierre)

**FASE 2: Clasificación con IA**

Para cada licitación:
1. Se envía el título al modelo Llama 3.1 8B (Cerebras)
2. El LLM clasifica si pertenece al rubro de construcción
3. Retorna JSON estructurado:
```json
   {
     "es_construccion": true/false,
     "confianza": 85,
     "motivo": "Justificación breve"
   }
```
4. Se filtran solo las clasificadas como construcción

**Configuración del Modelo:**
- Modelo: `llama3.1-8b`
- Temperature: `0.3` (respuestas determinísticas)
- Max tokens: `150`
- Formato de salida: JSON

**FASE 3: Enriquecimiento de Datos**

Para el TOP 5 ordenado por confianza:
1. Segunda consulta a la API por código específico
2. Obtención de datos completos:
   - Monto
   - Organismo (nombre completo)
   - Región (ubicación geográfica)

**FASE 4: Presentación de Resultados**

- Ranking de las 5 más relevantes
- Resumen estadístico
- Opción de exportar a archivo `.txt`

### Optimizaciones Implementadas

- **Consulta selectiva**: Solo se obtienen detalles completos del TOP 5 (no de las 100)
- **Delays controlados**: 
  - 0.3s entre clasificaciones IA
  - 0.5s entre consultas de detalle
- **Manejo de errores**: Fallback cuando la IA no retorna JSON válido
- **Formateo de montos**: Separadores de miles para legibilidad

### Prompt Utilizado
```
Clasifica si esta licitación es de CONSTRUCCIÓN.

Título: {titulo}

Criterios:
✓ Construcción: obras civiles, edificación, infraestructura, remodelación de inmuebles
✗ NO construcción: solo compra materiales, servicios de aseo, equipamiento sin obra

Ejemplos:
- "Construcción puente" → {"es_construccion": true, "confianza": 100, "motivo": "Obra civil"}
- "Compra cemento" → {"es_construccion": false, "confianza": 95, "motivo": "Solo materiales"}

Responde solo JSON:
{"es_construccion": true/false, "confianza": 0-100, "motivo": "max 10 palabras"}
```

---

## 4. Resultados Esperados

### Salida por Consola
```
================================================================================
CLASIFICADOR INTELIGENTE DE LICITACIONES - CONSTRUCCION
================================================================================

Consultando licitaciones activas...
100 licitaciones obtenidas

Se analizaran 100 licitaciones activas

================================================================================
PROMPT UTILIZADO PARA CLASIFICACION:
================================================================================
Clasifica si esta licitación es de CONSTRUCCIÓN.

Título: [TITULO DE LA LICITACION]

Criterios:
✓ Construcción: obras civiles, edificación, infraestructura, remodelación de inmuebles
✗ NO construcción: solo compra materiales, servicios de aseo, equipamiento sin obra

Ejemplos:
- "Construcción puente" → {"es_construccion": true, "confianza": 100, "motivo": "Obra civil"}
- "Compra cemento" → {"es_construccion": false, "confianza": 95, "motivo": "Solo materiales"}

Responde solo JSON:
{"es_construccion": true/false, "confianza": 0-100, "motivo": "max 10 palabras"}
...
================================================================================

Presiona Enter para iniciar el analisis...

================================================================================
FASE 1: CLASIFICACION CON IA (CEREBRAS - LLAMA 3.1 8B)
================================================================================

[1/100] Construccion mejoramiento bodega residuos peligrosos...
  > CONSTRUCCION (Confianza: 95%)

[2/100] Adquisicion de Camara frigorifica...
  > Otra categoria

[3/100] Remodelacion integral edificio administrativo...
  > CONSTRUCCION (Confianza: 92%)

...

[100/100] Servicio de aseo...
  > Otra categoria

================================================================================
FASE 2: OBTENIENDO DETALLES COMPLETOS DE TOP 5
================================================================================

Obteniendo detalles de las 5 mas relevantes...
Obteniendo detalle de 1019-133-LP25...
Obteniendo detalle de 1020-72-LE25...
Obteniendo detalle de 1021-45-LQ25...
Obteniendo detalle de 1022-89-LP25...
Obteniendo detalle de 1023-12-LE25...

================================================================================
TOP 5 LICITACIONES MAS RELEVANTES - CONSTRUCCION
================================================================================

Total de construccion detectadas: 23
Mostrando las 5 mas relevantes:

================================================================================
#1 - CONSTRUCCION DE ESTACION METEOROLOGICA EN ALTA MONTANA
================================================================================
Codigo:      1019-133-LP25
Monto:       $45.000.000
Organismo:   Direccion Meteorologica de Chile
Region:      Region Metropolitana
Confianza:   100%
Motivo:      Proyecto de construccion de infraestructura especializada
Cierre:      2025-11-03T15:12:00

================================================================================
#2 - MEJORAMIENTO INFRAESTRUCTURA VIAL SECTOR NORTE
================================================================================
Codigo:      1020-72-LE25
Monto:       $120.500.000
Organismo:   Municipalidad de Santiago
Region:      Region Metropolitana
Confianza:   98%
Motivo:      Obra civil de infraestructura urbana
Cierre:      2025-11-05T16:30:00

================================================================================
#3 - REMODELACION COMPLETA EDIFICIO ADMINISTRATIVO
================================================================================
Codigo:      1021-45-LQ25
Monto:       $67.800.000
Organismo:   Ministerio de Obras Publicas
Region:      Region de Valparaiso
Confianza:   95%
Motivo:      Remodelacion estructural de inmueble publico
Cierre:      2025-11-07T14:00:00

================================================================================
#4 - CONSTRUCCION BODEGA ALMACENAMIENTO EQUIPAMIENTO TECNICO
================================================================================
Codigo:      1022-89-LP25
Monto:       $32.100.000
Organismo:   Hospital Regional de Concepcion
Region:      Region del Biobio
Confianza:   90%
Motivo:      Construccion de infraestructura de almacenamiento
Cierre:      2025-11-10T12:45:00

================================================================================
#5 - AMPLIACION Y MEJORAMIENTO GIMNASIO MUNICIPAL
================================================================================
Codigo:      1023-12-LE25
Monto:       $55.400.000
Organismo:   Municipalidad de La Serena
Region:      Region de Coquimbo
Confianza:   88%
Motivo:      Ampliacion de recinto deportivo, obra de construccion
Cierre:      2025-11-12T17:20:00

================================================================================
RESUMEN ESTADISTICO
================================================================================
Total analizado:              100
Construccion detectadas:      23
Porcentaje de construccion:   23%
Confianza promedio (top 5):   94%

================================================================================
Guardar resultados en archivo? (s/n): s
Resultados guardados en 'ranking_construccion.txt'
```

### Archivo Generado: `ranking_construccion.txt`

Contiene:
- Prompt completo utilizado para clasificación
- TOP 5 licitaciones con todos los detalles
- Formato legible para compartir o archivar

### Casos Especiales (Valores Nulos)

El sistema maneja datos incompletos:
```
Codigo:      1024-56-LP25
Monto:       No especificado
Organismo:   No especificado
Region:      No especificada
Confianza:   85%
```

---

## Solución de Problemas

### Error: "No se obtuvieron licitaciones"

**Solución:**
- Verificar conexión a internet
- Validar ticket en: https://api.mercadopublico.cl/
- Verificar que el ticket esté activo

### Error: "Error en clasificación IA: Unauthorized"

**Solución:**
- Verificar API Key de Cerebras
- Regenerar key en: https://cloud.cerebras.ai/
- Verificar que no haya espacios al copiar la key

### Timeout en consultas

**Solución:**
- Aumentar timeout en línea 35: `timeout=60`
- Reintentar en 5-10 minutos (API puede estar saturada)

---

## Estructura del Proyecto
```
proyecto/
│
├── clasificador.py             # Código principal
├── requirements.txt            # Dependencias
├── README.md                   # Esta documentación
└── ranking_construccion.txt    # Resultados (generado al finalizar)
```

---

## Información Técnica

**Tiempo de ejecución estimado:** 5-10 minutos para 100 licitaciones

**APIs utilizadas:**
- Mercado Público API v1 (Chile)
- Cerebras Cloud API (Llama 3.1 8B)

**Limitaciones conocidas:**
- API de Mercado Público sin paginación avanzada
- Algunos datos pueden estar incompletos (monto, región)
- Precisión de clasificación IA: ~85-95%

---

**Proyecto desarrollado para Ohffice**  
Autor: Bastian Figueroa M.
