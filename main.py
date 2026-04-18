import time
from src.core.connection import OracleConnectionManager
from src.monitoring.deadlock_detector import DeadlockDetector
from src.utils.logger import setup_logger

logger = setup_logger("MainOrchestrator")

def main():
    """Punto de entrada principal para el monitor de rendimiento."""
    logger.info("🚀 Iniciando monitor de rendimiento DB Oracle...")
    
    db_manager = OracleConnectionManager()
    conn = db_manager.connect()

    if not conn:
        logger.error("No se pudo iniciar el monitoreo debido a fallas en la conexión.")
        return

    try:
        detector = DeadlockDetector(conn)
        
        # Simulación de un loop de monitoreo
        # En producción, esto podría ser un proceso daemon o una tarea programada
        iterations = 1
        for i in range(iterations):
            logger.info(f"--- Ciclo de Monitoreo {i+1} ---")
            detector.report_deadlocks()
            # time.sleep(10) # Frecuencia de chequeo
            
    except KeyboardInterrupt:
        logger.info("Monitor detenido por el usuario.")
    finally:
        db_manager.close()
        logger.info("Ejecución finalizada.")

if __name__ == "__main__":
    main()
