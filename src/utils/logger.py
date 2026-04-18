import logging
import sys

def setup_logger(name: str) -> logging.Logger:
    """
    Configura un logger estandarizado para todo el proyecto.
    Define el formato de salida y los manejadores (handlers).
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Definimos el formato: Fecha - Nombre del Módulo - Nivel de Error - Mensaje
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler para imprimir logs directamente en la consola (sys.stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Evitamos duplicar handlers si la función se llama varias veces para el mismo logger
    if not logger.handlers:
        logger.addHandler(console_handler)
        
    return logger
