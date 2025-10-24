import requests
from cerebras.cloud.sdk import Cerebras
import time
import json

# ==================== CONFIGURACION DE APIS Y LIMITES ====================
CEREBRAS_API_KEY = "csk_fkwtvjm2449r92wc84kkchmn3r3jepnmkeytdtkv82e39p55"
MERCADO_PUBLICO_TICKET = "62717521-0531-4267-A07E-957E3F40A4A9"
LIMITE_LICITACIONES = 100

# Inicializar cliente de Cerebras
client = Cerebras(api_key=CEREBRAS_API_KEY)

# ==================== PROMPT PARA EL LLM ====================

PROMPT_CLASIFICACION = """Clasifica si esta licitación es de CONSTRUCCIÓN.

Título: {titulo}

Criterios:
✓ Construcción: obras civiles, edificación, infraestructura, remodelación de inmuebles
✗ NO construcción: solo compra materiales, servicios de aseo, equipamiento sin obra

Ejemplos:
- "Construcción puente" → {{"es_construccion": true, "confianza": 100, "motivo": "Obra civil"}}
- "Compra cemento" → {{"es_construccion": false, "confianza": 90, "motivo": "Solo materiales"}}

Responde solo JSON:
{{"es_construccion": true/false, "confianza": 0-100, "motivo": "max 10 palabras"}}"""

# ==================== FUNCIONES ====================

def obtener_licitaciones_activas():
    """
    Consulta la API de Mercado Público para obtener licitaciones activas.
    Retorna una lista con máximo LIMITE_LICITACIONES (100) resultados.
    """
    base_url = "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"
    params = {
        "ticket": MERCADO_PUBLICO_TICKET,
        "estado": "activas"
    }
    
    try:
        print("Consultando licitaciones activas...")
        response = requests.get(base_url, params=params, timeout=30)
        
        if response.status_code != 200:
            print(f"Error HTTP {response.status_code}")
            return []
        
        data = response.json()
        
        if "Listado" in data and data["Listado"]:
            licitaciones = data["Listado"][:LIMITE_LICITACIONES]
            print(f"{len(licitaciones)} licitaciones obtenidas")
            return licitaciones
        else:
            print("No hay licitaciones activas")
            return []
            
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")
        return []


def obtener_detalle_licitacion(codigo_externo):
    """
    Obtiene el detalle completo de una licitación específica.
    Incluye: Monto, Organismo, Región, etc.
    
    Args:
        codigo_externo (str): Código identificador de la licitación
        
    Returns:
        dict: Datos completos de la licitación o None si hay error
    """
    base_url = f"https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"
    params = {
        "ticket": MERCADO_PUBLICO_TICKET,
        "codigo": codigo_externo
    }
    
    try:
        response = requests.get(base_url, params=params, timeout=30)
        
        if response.status_code != 200:
            return None
        
        data = response.json()
        
        if "Listado" in data and len(data["Listado"]) > 0:
            return data["Listado"][0]
        
        return None
        
    except Exception as e:
        print(f"Error obteniendo detalle: {e}")
        return None


def clasificar_con_ia(titulo):
    """
    Clasifica una licitación usando Cerebras LLM (Llama 3.1 8B).
    
    Args:
        titulo (str): Título de la licitación a clasificar
        
    Returns:
        dict: {
            "es_construccion": bool,
            "confianza": int (0-100),
            "motivo": str
        }
    """
    # Preparar el prompt con el título específico
    prompt = PROMPT_CLASIFICACION.format(titulo=titulo)
    
    try:
        # Llamar a la API de Cerebras
        response = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama3.1-8b",
            stream=False,
            max_completion_tokens=150,
            temperature=0.3  # Temperatura baja para respuestas más consistentes y directas
        )
        
        respuesta = response.choices[0].message.content.strip()
        
        # Intentar parsear como JSON
        try:
            resultado = json.loads(respuesta)
            return {
                "es_construccion": resultado.get("es_construccion", False),
                "confianza": resultado.get("confianza", 0),
                "motivo": resultado.get("motivo", "Sin motivo")
            }
        except json.JSONDecodeError:
            # Fallback: clasificación básica si la respuesta no es JSON válido
            es_construccion = "true" in respuesta.lower() or "sí" in respuesta.lower() or "si" in respuesta.lower()
            return {
                "es_construccion": es_construccion,
                "confianza": 50,
                "motivo": "Clasificación básica (respuesta no estructurada)"
            }
        
    except Exception as e:
        print(f"Error en clasificación IA: {e}")
        return {
            "es_construccion": False,
            "confianza": 0,
            "motivo": f"Error: {str(e)}"
        }


def formatear_monto(monto):
    """
    Formatea un monto numérico con separadores de miles.
    Ejemplo: 15000000 -> $15.000.000
    """
    if not monto or monto == 0:
        return "No especificado"
    
    try:
        return f"${monto:,.0f}".replace(",", ".")
    except:
        return str(monto)


def extraer_datos_basicos(lic):
    """
    Extrae los datos esenciales del JSON de licitación.
    
    Args:
        lic (dict): Objeto JSON de licitación desde la API
        
    Returns:
        dict: Datos básicos (nombre, código, fecha_cierre)
    """
    return {
        "nombre": lic.get("Nombre", "Sin título"),
        "codigo": lic.get("CodigoExterno", "N/A"),
        "fecha_cierre": lic.get("FechaCierre", "No especificada"),
    }


def enriquecer_con_detalle(datos_basicos):
    """
    Obtiene el detalle completo de una licitación y agrega:
    - Monto
    - Organismo
    - Región
    
    Args:
        datos_basicos (dict): Datos básicos de la licitación
        
    Returns:
        dict: Datos básicos + información de detalle
    """
    print(f"Obteniendo detalle de {datos_basicos['codigo']}...")
    
    detalle = obtener_detalle_licitacion(datos_basicos["codigo"])
    
    if detalle:
        datos_basicos["monto"] = detalle.get("Monto", 0)
        
        # Extraer información del organismo
        organismo = detalle.get("Organismo", {})
        if isinstance(organismo, dict):
            datos_basicos["organismo"] = organismo.get("Nombre", "No especificado")
            datos_basicos["region"] = organismo.get("Region", "No especificada")
        else:
            datos_basicos["organismo"] = "No especificado"
            datos_basicos["region"] = "No especificada"
    else:
        # Valores por defecto si no se obtiene detalle
        datos_basicos["monto"] = 0
        datos_basicos["organismo"] = "No especificado"
        datos_basicos["region"] = "No especificada"
    
    time.sleep(0.5)  # Delay para evitar saturar la API
    
    return datos_basicos


# ==================== PROGRAMA PRINCIPAL ====================

def main():
    print("=" * 80)
    print("CLASIFICADOR INTELIGENTE DE LICITACIONES - CONSTRUCCION")
    print("=" * 80)
    
    # PASO 1: Obtener licitaciones activas
    licitaciones = obtener_licitaciones_activas()
    
    if len(licitaciones) == 0:
        print("\nNo se obtuvieron licitaciones.")
        return
    
    print(f"\nSe analizaran {len(licitaciones)} licitaciones activas\n")
    
    # Mostrar el prompt que se utilizará
    print("=" * 80)
    print("PROMPT UTILIZADO PARA CLASIFICACION:")
    print("=" * 80)
    print(PROMPT_CLASIFICACION.format(titulo="[TITULO DE LA LICITACION]"))
    print("=" * 80)
    
    input("\nPresiona Enter para iniciar el analisis...")
    
    # PASO 2: Clasificar todas las licitaciones con IA
    print("\n" + "="*80)
    print("FASE 1: CLASIFICACION CON IA (CEREBRAS - LLAMA 3.1 8B)")
    print("="*80)
    
    construccion_basica = []
    
    for i, lic in enumerate(licitaciones, 1):
        datos = extraer_datos_basicos(lic)
        titulo = datos["nombre"]
        
        print(f"\n[{i}/{len(licitaciones)}] {titulo[:65]}...")
        
        # Clasificar con IA
        clasificacion = clasificar_con_ia(titulo)
        
        if clasificacion["es_construccion"]:
            print(f"  > CONSTRUCCION (Confianza: {clasificacion['confianza']}%)")
            
            # Guardar resultado con clasificación
            construccion_basica.append({
                **datos,
                **clasificacion
            })
        else:
            print(f"  > Otra categoria")
        
        time.sleep(0.3)  # Delay entre clasificaciones
    
    if len(construccion_basica) == 0:
        print("\nNo se detectaron licitaciones de construccion")
        return
    
    # PASO 3: Enriquecer las TOP 5 con detalles completos
    print("\n" + "="*80)
    print("FASE 2: OBTENIENDO DETALLES COMPLETOS DE TOP 5")
    print("="*80)
    
    # Ordenar por confianza (de mayor a menor)
    construccion_basica_ordenada = sorted(
        construccion_basica, 
        key=lambda x: x["confianza"], 
        reverse=True
    )
    top_5_basico = construccion_basica_ordenada[:5]
    
    print(f"\nObteniendo detalles de las {len(top_5_basico)} mas relevantes...")
    
    top_5_completo = []
    for datos in top_5_basico:
        datos_completos = enriquecer_con_detalle(datos)
        top_5_completo.append(datos_completos)
    
    # PASO 4: Mostrar resultados
    print("\n" + "="*80)
    print("TOP 5 LICITACIONES MAS RELEVANTES - CONSTRUCCION")
    print("="*80)
    
    print(f"\nTotal de construccion detectadas: {len(construccion_basica)}")
    print(f"Mostrando las {len(top_5_completo)} mas relevantes:\n")
    
    for i, lic in enumerate(top_5_completo, 1):
        print(f"\n{'='*80}")
        print(f"#{i} - {lic['nombre']}")
        print(f"{'='*80}")
        print(f"Codigo:      {lic['codigo']}")
        print(f"Monto:       {formatear_monto(lic['monto'])}")
        print(f"Organismo:   {lic['organismo']}")
        print(f"Region:      {lic['region']}")
        print(f"Confianza:   {lic['confianza']}%")
        print(f"Motivo:      {lic['motivo']}")
        print(f"Cierre:      {lic['fecha_cierre']}")
    
    # PASO 5: Resumen estadístico
    print("\n" + "="*80)
    print("RESUMEN ESTADISTICO")
    print("="*80)
    print(f"Total analizado:              {len(licitaciones)}")
    print(f"Construccion detectadas:      {len(construccion_basica)}")
    print(f"Porcentaje de construccion:   {len(construccion_basica)*100//len(licitaciones)}%")
    
    if len(top_5_completo) > 0:
        confianza_promedio = sum(l['confianza'] for l in top_5_completo) // len(top_5_completo)
        print(f"Confianza promedio (top 5):   {confianza_promedio}%")
    
    # PASO 6: Opción de guardar resultados en archivo
    print("\n" + "="*80)
    guardar = input("\nGuardar resultados en archivo? (s/n): ").strip().lower()
    
    if guardar == 's':
        with open("ranking_construccion.txt", "w", encoding="utf-8") as f:
            f.write("PROMPT UTILIZADO:\n")
            f.write("="*80 + "\n")
            f.write(PROMPT_CLASIFICACION.format(titulo="[TITULO DE LA LICITACION]"))
            f.write("\n\n" + "="*80 + "\n\n")
            
            f.write("TOP 5 LICITACIONES DE CONSTRUCCION\n")
            f.write("="*80 + "\n\n")
            
            for i, lic in enumerate(top_5_completo, 1):
                f.write(f"#{i} - {lic['nombre']}\n")
                f.write(f"{'='*80}\n")
                f.write(f"Codigo:      {lic['codigo']}\n")
                f.write(f"Monto:       {formatear_monto(lic['monto'])}\n")
                f.write(f"Organismo:   {lic['organismo']}\n")
                f.write(f"Region:      {lic['region']}\n")
                f.write(f"Confianza:   {lic['confianza']}%\n")
                f.write(f"Motivo:      {lic['motivo']}\n")
                f.write(f"Cierre:      {lic['fecha_cierre']}\n")
                f.write("\n" + "="*80 + "\n\n")
        
        print("Resultados guardados en 'ranking_construccion.txt'")


if __name__ == "__main__":
    main()
