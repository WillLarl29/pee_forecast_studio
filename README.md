# PEE Forecast Studio

**Motor de predicción de matriculados por convocatoria**  
Versión: 1.0.0

---

## Descripción

PEE Forecast Studio es una aplicación de escritorio que automatiza el proceso
completo de predicción de matriculados para programas CU (Cursos) y C5 (Diplomas)
del PEE, desde la carga de datos hasta la exportación del Excel final con métricas,
predicciones y sustento histórico.

---

## Requisitos

- Python 3.10 o superior
- Windows 10 / 11 (para el ejecutable .exe)
- Los archivos de entrada: `db_final_Cu_Ok.xlsx` y `db_final_C5_Ok.xlsx`

---

## Instalación (modo desarrollo)

```bash
git clone <repo>
cd pee_forecast_studio
pip install -r requirements.txt
python main.py
```

---

## Generar ejecutable

```bash
pyinstaller build.spec
```

El ejecutable queda en `dist/pee_forecast.exe`.

---

## Estructura del proyecto

```
pee_forecast_studio/
├── app/          → Lógica de la aplicación (controller, state, config)
├── core/         → Motor de procesamiento (sin UI)
├── ui/           → Pantallas de la interfaz gráfica
├── assets/       → Recursos visuales (logo, icono, tema)
├── data/         → Datos de sesión (input, output, cache, catálogo)
├── logs/         → Registro de ejecuciones
└── tests/        → Pruebas unitarias del core
```

---

## Flujo de la aplicación

```
Pantalla 0: Bienvenida
Pantalla 1: Carga de archivos
Pantalla 2: Validación y limpieza
Pantalla 3: Vista previa de datos limpios
Pantalla 4: Configuración del modelo
Pantalla 5: Entrenamiento en vivo
Pantalla 6: Métricas y gráficos
Pantalla 7: Vista previa de predicciones
Pantalla 8: Exportación del Excel final
```

---

## Archivos de entrada requeridos

| Archivo               | Descripción                        |
|-----------------------|------------------------------------|
| `db_final_Cu_Ok.xlsx` | Data histórica de Cursos (CU)      |
| `db_final_C5_Ok.xlsx` | Data histórica de Diplomas (C5)    |
| `catalog.xlsx`        | Catálogo maestro (opcional)        |

---

## Contacto

Proyecto interno PEE — v1.0.0
