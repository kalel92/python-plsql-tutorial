import time
from src.core.connection import OracleConnectionManager
from src.monitoring.deadlock_detector import DeadlockDetector
from src.utils.logger import setup_logger

logger = setup_logger("MainOrchestrator")

def main():
    """
    Punto de entrada principal del programa.
    Coordina la conexión, el inicio del detector y el cierre seguro de recursos.
    """
    logger.info("🚀 Iniciando monitor de rendimiento DB Oracle...")
    
    # Obtenemos la instancia única (Singleton) del manejador de base de datos
    db_manager = OracleConnectionManager()
    conn = db_manager.connect()

    if not conn:
        logger.error("No se pudo iniciar el monitoreo debido a fallas en la conexión.")
        return

    try:
        # Instanciamos el detector pasando la conexión activa (Inyección de dependencia)
        detector = DeadlockDetector(conn)
        
        # Simulación de un loop de monitoreo controlado
        iterations = 1
        for i in range(iterations):
            logger.info(f"--- Ciclo de Monitoreo {i+1} ---")
            detector.report_deadlocks()
            # Nota técnica: En entornos reales, aquí se usaría un sleep prolongado
            # o se delegaría la ejecución a un cron job del sistema operativo.
            
    except KeyboardInterrupt:
        logger.info("Monitor detenido manualmente por el usuario.")
    except Exception as e:
        logger.error(f"Ocurrió un error inesperado durante el monitoreo: {e}")
    finally:
        # IMPORTANTE: Aseguramos el cierre de la conexión pase lo que pase
        db_manager.close()
        logger.info("Ejecución finalizada con seguridad.")

if __name__ == "__main__":
    main()
