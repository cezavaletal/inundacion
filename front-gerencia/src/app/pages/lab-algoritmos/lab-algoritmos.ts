// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-algoritmos',
  imports: [RouterLink],
  templateUrl: './lab-algoritmos.html',
  host: { class: 'page-host' },
})
export class LabAlgoritmosPage extends DcPage {
  constructor() { super(); this.state = { on: { rf: true, xgb: true, lgbm: true, ens: true, cnn: false }, focus: 'rf' }; }
  renderVals() {
    const s = this.state;
    const A = {
      rf: { n: 'Random Forest', family: 'Ensamble · bagging de árboles', d: 'Combina cientos de árboles de decisión entrenados sobre muestras distintas del dataset y promedia sus votos.', how: 'Cada árbol ve una muestra bootstrap y un subconjunto aleatorio de variables en cada división; la predicción es la proporción de árboles que votan «inundado».', pros: ['Robusto al ruido y a variables irrelevantes', 'Poco sensible a hiperparámetros', 'Compatible con SHAP TreeExplainer'], cons: ['Tiende a sobreestimar probabilidades en clases raras', 'Modelos pesados con muchos árboles', 'No captura dependencias temporales'], input: 'Tabla: una fila por celda, columnas numéricas y categóricas codificadas.', req: 'Desde ~10 000 muestras; no requiere escalado.', params: ['n_estimators', 'max_depth', 'min_samples_leaf', 'max_features', 'class_weight'] },
      xgb: { n: 'XGBoost', family: 'Ensamble · gradient boosting', d: 'Construye árboles en secuencia; cada uno corrige los errores del anterior, con regularización explícita.', how: 'Minimiza una función de pérdida logística sumando árboles pequeños ponderados por la tasa de aprendizaje; admite pesos por clase.', pros: ['Alto desempeño en datos tabulares', 'Regularización L1/L2 contra sobreajuste', 'Maneja valores faltantes de forma nativa'], cons: ['Más hiperparámetros sensibles', 'Puede sobreajustar sin validación espacial', 'Entrenamiento secuencial'], input: 'Tabla: una fila por celda.', req: 'Desde ~10 000 muestras; parada temprana con conjunto de validación.', params: ['n_estimators', 'learning_rate', 'max_depth', 'subsample', 'colsample_bytree', 'scale_pos_weight'] },
      lgbm: { n: 'LightGBM', family: 'Ensamble · gradient boosting por hojas', d: 'Variante de boosting que crece los árboles por hojas y agrupa valores en histogramas para entrenar rápido.', how: 'Usa histogramas de variables y crecimiento hoja a hoja; muestrea gradientes para acelerar con millones de celdas.', pros: ['Muy rápido con datasets grandes', 'Bajo consumo de memoria', 'Soporte nativo de categóricas'], cons: ['Árboles profundos sobreajustan con pocos datos', 'Sensible a num_leaves', 'Menos estable con clases muy raras'], input: 'Tabla: una fila por celda.', req: 'Recomendado sobre 100 000 muestras.', params: ['num_leaves', 'learning_rate', 'n_estimators', 'min_child_samples', 'is_unbalance'] },
      ens: { n: 'Random Forest + XGBoost', family: 'Ensamble de modelos', d: 'Combina las probabilidades de Random Forest y XGBoost mediante promedio ponderado o un meta-modelo.', how: 'Ambos modelos se entrenan con los mismos folds; un meta-modelo logístico (stacking) o un promedio ponderado combina sus salidas.', pros: ['Suele reducir la varianza de cada modelo', 'Aprovecha fortalezas complementarias'], cons: ['Doble costo de entrenamiento', 'Explicación más compleja', 'Riesgo de fuga si el stacking no usa folds'], input: 'Probabilidades de RF y XGBoost por celda.', req: 'Requiere RF y XGBoost entrenados en el mismo experimento.', params: ['método (promedio | stacking)', 'peso_rf', 'peso_xgb', 'meta_modelo'] },
      cnn: { n: 'CNN + LSTM', family: 'Aprendizaje profundo · espacio-temporal', d: 'Una red convolucional extrae patrones espaciales de parches raster y una LSTM modela la secuencia de lluvia previa.', how: 'La CNN procesa parches multicapa (DEM, TWI, cobertura) y la LSTM la serie de precipitación de los días anteriores; ambas salidas se concatenan para predecir.', pros: ['Captura contexto espacial alrededor de la celda', 'Modela la acumulación temporal de lluvia'], cons: ['Necesita muchos datos y GPU', 'Menos interpretable', 'Mayor riesgo de sobreajuste con pocas etiquetas'], input: 'Parches raster 32 × 32 × capas + secuencias de precipitación de 7 días.', req: 'Decenas de miles de ejemplos positivos; GPU recomendada.', params: ['filtros', 'kernel_size', 'unidades_lstm', 'dropout', 'learning_rate', 'épocas', 'batch_size'], warn: true }
    };
    const keys = Object.keys(A);
    const c = A[s.focus];
    const on = !!s.on[s.focus];
    return {
      count: keys.filter(k => s.on[k]).length,
      algos: keys.map(k => ({ n: A[k].n, family: A[k].family, on: !!s.on[k], border: s.focus === k ? '2px solid #1D5FD1' : '1px solid #DDE3EA', bg: s.on[k] ? '#FFFFFF' : '#F6F8FB', toggle: () => this.setState({ on: { ...s.on, [k]: !s.on[k] } }), focus: () => this.setState({ focus: k }) })),
      cur: { ...c, warn: !!c.warn, st: on ? 'Incluido en la comparación' : 'No incluido', stBg: on ? '#DDF2EE' : '#EEF1F5', stFg: on ? '#0B7A6D' : '#4A5A70' }
    };
  }
}
