# Análisis General: PEE Forecast Studio

## 1. Visión General del Sistema
**PEE Forecast Studio** es una aplicación de escritorio desarrollada en Python para la predicción de matriculados en programas educativos (CU y C5). Utiliza un enfoque de Machine Learning con múltiples modelos y una interfaz gráfica amigable basada en `ttkbootstrap`.

## 2. Arquitectura de Software
El proyecto sigue un patrón similar a **MVC (Modelo-Vista-Controlador)** desacoplado:

*   **Estado Centralizado (`app/state.py`):** Utiliza `dataclasses` para mantener el `AppState`, que es la única fuente de verdad.
*   **Orquestador (`app/controller.py`):** El `AppController` gestiona la lógica de negocio y la navegación, actuando como puente entre la UI y el Core.
*   **Configuración (`app/config.py`):** Centraliza todas las constantes, rutas y parámetros del modelo.

## 3. Motor de Predicción (Core)
El motor de procesamiento es el corazón de la aplicación y se divide en etapas claras:

| Módulo | Función |
| :--- | :--- |
| `loader.py` | Carga de datos desde Excel (`openpyxl`). |
| `validator.py` | Limpieza inicial y validación de columnas requeridas. |
| `cleaner.py` | Estandarización de nombres de programas usando TF-IDF y similitud de coseno para evitar duplicados por errores de escritura. |
| `features.py` | Ingeniería de características (Lags, tendencias, estadísticas de presencia). |
| `models.py` | Implementación de 5 algoritmos: Linear Regression, Ridge, Random Forest, Gradient Boosting y XGBoost. |
| `predictor.py` | Orquestación del pipeline: Validación cruzada temporal y predicciones con Ensemble (mediana). |
| `exporter.py` | Generación de reportes complejos en Excel con múltiples hojas de métricas y sustento. |

## 4. Interfaz de Usuario (UI)
La UI es una aplicación de escritorio robusta con un flujo guiado:
*   **Gestión de Ventanas:** `main_window.py` implementa un "stepper" de 9 pasos.
*   **Componentes:** `base_view.py` define estilos y componentes reutilizables (tablas, alertas, navegación).
*   **Flujo de Usuario:**
    1.  Bienvenida -> Carga -> Validación -> Vista Previa -> Configuración -> Entrenamiento -> Métricas -> Predicciones -> Exportación.

## 5. Aspectos Destacados y Calidad
*   **Prevención de Data Leakage:** El pipeline de features asegura que cada predicción solo use datos pasados.
*   **Robustez:** Implementa logging detallado (`logs/app.log`) y manejo de excepciones en el controlador.
*   **Validación:** Uso de `TimeSeriesSplit` para una evaluación realista del rendimiento del modelo.
*   **Escalabilidad:** La separación clara de responsabilidades permite añadir nuevos modelos o pantallas con facilidad.

## 6. Conclusión
El programa está muy bien estructurado, siguiendo buenas prácticas de ingeniería de software. La lógica de Machine Learning es sólida y el flujo de la aplicación está diseñado para guiar al usuario de manera intuitiva a través de un proceso complejo de análisis de datos.
