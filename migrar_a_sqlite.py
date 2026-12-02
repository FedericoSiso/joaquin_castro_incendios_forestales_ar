import pandas as pd
from sqlalchemy import create_engine
import sqlite3
import pyodbc
import urllib.parse

# 1. DETECCIÓN AUTOMÁTICA DEL CONTROLADOR ODBC
print("Buscando controladores ODBC instalados en Windows...")
drivers = [d for d in pyodbc.drivers() if 'SQL Server' in d]

if not drivers:
    raise Exception("❌ No se encontró ningún controlador de SQL Server. Necesitas descargar 'ODBC Driver for SQL Server' de Microsoft.")

# Toma el último de la lista (suele ser la versión más reciente, ej. 'ODBC Driver 17' o 'SQL Server Native Client')
driver_seleccionado = drivers[-1]
print(f"✅ Controlador detectado y seleccionado: {driver_seleccionado}")

# Codifica el nombre de forma segura para la URL (convierte espacios en %20 o +)
driver_url = urllib.parse.quote_plus(driver_seleccionado)

# =====================================================================
# 2. CONEXIÓN A SQL SERVER
# =====================================================================
# La 'r' evita que la barra invertida se lea como carácter de escape
SERVER = r'localhost\SQLEXPRESS' 
DATABASE = 'BD_incendios' 

# Driver 18 exige explícitamente TrustServerCertificate=yes en entornos de desarrollo local
connection_string = f"mssql+pyodbc://@{SERVER}/{DATABASE}?driver={driver_url}&Trusted_Connection=yes&TrustServerCertificate=yes"
engine_sql = create_engine(connection_string)
# =====================================================================
# 3. EXTRACCIÓN Y CARGA A SQLITE
# =====================================================================
conn_sqlite = sqlite3.connect('incendios.db')

tablas = [
    'dim_jurisdiccion', 'dim_region', 'dim_mes', 'dim_año',
    'Hechos_focos_calor', 'Hechos_incendios_superficie',
    'Hechos_incendios_mes', 'Hechos_incendios_region'
]

print("Iniciando extracción desde SQL Server y carga en SQLite...")
try:
    for tabla in tablas:
        print(f"Migrando tabla: {tabla}...")
        query = f"SELECT * FROM dbo.[{tabla}]"
        df = pd.read_sql(query, engine_sql)
        
        # Volcar a SQLite
        df.to_sql(tabla, conn_sqlite, if_exists='replace', index=False)
        
    print("✅ Migración completada con éxito. Ya puedes levantar el dashboard.")
except Exception as e:
    print(f"❌ Error durante la migración: {e}")
    print("\n💡 TIP: Si el error dice 'No se pudo abrir la conexión' o 'Servidor no encontrado',")
    print("abre este script y cambia la línea 23 a: SERVER = 'localhost\\SQLEXPRESS'")
finally:
    conn_sqlite.close()
    engine_sql.dispose()