import pandas as pd
import sqlite3
import os

archivo_excel = 'Proyecto 2.xlsx'
base_datos = 'incendios.db'

# 1. Asegurarnos de tener una base limpia
if os.path.exists(base_datos):
    os.remove(base_datos)
    print(f"Base de datos anterior '{base_datos}' eliminada para carga limpia.")

# 2. Conectar a SQLite
conn = sqlite3.connect(base_datos)

# 3. Mapeo de las hojas del Excel a los nombres de tabla en la base de datos
# El diccionario usa { 'Nombre_Hoja_Excel': 'Nombre_Tabla_BD' }
tablas_a_cargar = {
    'dim_jurisdiccion': 'dim_jurisdiccion',
    'dim_region': 'dim_region',
    'dim_mes': 'dim_mes',
    'dim_año': 'dim_año',
    'Hechos_foco_calor': 'Hechos_focos_calor', # Ajuste de la "s" faltante en el nombre de la hoja
    'Hechos_incendios_superficie': 'Hechos_incendios_superficie',
    'Hechos_incendios_mes': 'Hechos_incendios_mes',
    'Hechos_incendios_region': 'Hechos_incendios_region'
}

print(f"Iniciando lectura de {archivo_excel}...")

try:
    for hoja, tabla_bd in tablas_a_cargar.items():
        print(f"Procesando hoja: {hoja} -> cargando como tabla: {tabla_bd}")
        
        # Leer la hoja específica del Excel
        df = pd.read_excel(archivo_excel, sheet_name=hoja)
        
        # Volcar los datos en SQLite
        # if_exists='replace' creará la tabla automáticamente con los tipos de datos correctos
        df.to_sql(tabla_bd, conn, if_exists='replace', index=False)
        
    print(f"\n✅ ¡Carga completada con éxito! Los datos reales están en '{base_datos}'.")
    
except Exception as e:
    print(f"\n❌ Ocurrió un error: {e}")
    print("Asegúrate de que el archivo 'Proyecto 2.xlsx' esté cerrado en Excel y en la misma carpeta.")
    
finally:
    conn.close()