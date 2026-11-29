# Fase 5: Assess

## Resultados reproducibles

La evaluación actual usa 78 muestras de test aisladas por `group_id` y hash normalizado. Esto evita que variantes de una misma familia aparezcan en entrenamiento y prueba.

| Métrica | Resultado |
|---|---:|
| Accuracy | 0.8590 |
| Macro F1 | 0.8794 |
| Weighted F1 | 0.8401 |
| Precision binaria | 0.8800 |
| Recall binario | 0.8980 |
| F1 binario | 0.8889 |

## Análisis de errores

- Verdaderos positivos: 44.
- Verdaderos negativos: 23.
- Falsos positivos: 6.
- Falsos negativos: 5.
- `SECURITY_MISCONFIG` requiere más diversidad de ejemplos, pues su F1 actual es 0.00.

Las métricas por clase, matriz de confusión y catálogo evaluado/no evaluado se generan en `reports/eval_metrics.json` y `reports/figures/confusion_matrix.png` al ejecutar `python -m src.semma.run_pipeline`.

## Generalización

`test_microservices` es un fixture interno y no demuestra generalización externa. La única evidencia pendiente es ejecutar `python -m src.semma.external_assess <repositorio-autorizado>` con el repositorio del docente, que no debe participar en el dataset ni en el entrenamiento.
