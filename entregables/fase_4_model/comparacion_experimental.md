# Comparación experimental

Resultados reproducibles de `reports/model_comparison.json`, usando la validación agrupada de 83 muestras.

| Modelo | Parámetros seleccionados | Accuracy validación | Macro F1 | Weighted F1 |
|---|---|---:|---:|---:|
| Random Forest | `n_estimators=100`, `max_depth=None`, `min_samples_split=2` | 0.5542 | 0.7268 | 0.5377 |
| SVM calibrada | `C=0.5` | 0.7590 | 0.8782 | 0.7170 |
| Regresión logística | `C=0.5` | 0.7470 | 0.8593 | 0.7599 |

La SVM calibrada es el modelo campeón porque maximiza Macro F1 en validación. Los valores pueden regenerarse con `python -m src.semma.run_pipeline`.
