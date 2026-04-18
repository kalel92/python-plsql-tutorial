# Python & PL/SQL Tutorial

Este repositorio contiene un tutorial completo sobre cómo integrar **Python** con **PL/SQL** de Oracle, utilizando las mejores prácticas de la industria.

## 🚀 Inicio Rápido

### Requisitos Previos
- Python 3.8+
- Base de Datos Oracle (Local o Cloud)

### Instalación
```bash
pip install -r requirements.txt
```

## 🛠️ Estructura del Proyecto
- `src/core/`: Gestión de infraestructura (Conexión Singleton).
- `src/monitoring/`: Lógica de negocio para detección de interbloqueos.
- `src/utils/`: Utilidades transversales (Logging centralizado).
- `main.py`: Orquestador principal del monitor.

## 📚 Funcionalidades Implementadas
1. **Conexión Robusta**: Patrón Singleton con salud de conexión dinámica.
2. **Detección de Deadlocks**: Consulta proactiva a `V$SESSION` y `V$LOCK` para identificar bloqueos de sesiones.
3. **Logging Senior**: Reportes en consola con niveles de severidad y marcas de tiempo.
4. **Seguridad**: Gestión de credenciales mediante variables de entorno (.env).

---
Desarrollado con ❤️ para la comunidad de desarrolladores.
