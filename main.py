import oracledb
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

def connect_to_oracle():
    """
    Establece una conexión con la base de datos Oracle.
    Asegúrate de configurar las variables de entorno en un archivo .env
    """
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    dsn = os.getenv("DB_DSN")

    try:
        # En modo Thin (no requiere Instant Client)
        connection = oracledb.connect(
            user=user,
            password=password,
            dsn=dsn
        )
        print("✅ Conexión exitosa a Oracle Database")
        return connection
    except oracledb.Error as e:
        print(f"❌ Error al conectar: {e}")
        return None

def execute_plsql_procedure(connection):
    """
    Ejemplo de cómo llamar a un procedimiento almacenado PL/SQL
    """
    if connection:
        cursor = connection.cursor()
        try:
            # Ejemplo: Llamada a un procedimiento con parámetros
            # cursor.callproc("MI_PROCEDIMIENTO", [param1, param2])
            print("ℹ️ Listo para ejecutar procedimientos PL/SQL")
        finally:
            cursor.close()

if __name__ == "__main__":
    conn = connect_to_oracle()
    if conn:
        execute_plsql_procedure(conn)
        conn.close()
