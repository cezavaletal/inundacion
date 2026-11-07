// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-entrenamiento',
  imports: [RouterLink],
  templateUrl: './lab-entrenamiento.html',
  host: { class: 'page-host' },
})
export class LabEntrenamientoPage extends DcPage {
  constructor() { super(); this.state = { tr: 70, va: 15, te: 15, val: 'spatial', cv: true, folds: 5, m: 'rf' }; }
  renderVals() {
    const s = this.state;
    const sum = s.tr + s.va + s.te;
    const mk = (k, label, c) => ({ label, c, v: s[k], dec: () => this.setState({ [k]: Math.max(5, s[k] - 5) }), inc: () => this.setState({ [k]: Math.min(90, s[k] + 5) }) });
    const HP = {
      rf: [['n_estimators', '500', '100 – 800', 'Número de árboles'], ['max_depth', 'None', '6 – 30', 'Profundidad máxima'], ['min_samples_leaf', '5', '1 – 20', 'Muestras mínimas por hoja'], ['max_features', 'sqrt', 'sqrt | log2 | 0.3–0.8', 'Variables por división'], ['class_weight', 'balanced', 'balanced | balanced_subsample', 'Peso de la clase minoritaria']],
      xgb: [['n_estimators', '600', '200 – 1500', 'Árboles con parada temprana'], ['learning_rate', '0.05', '0.01 – 0.3 (log)', 'Tasa de aprendizaje'], ['max_depth', '6', '3 – 10', 'Profundidad máxima'], ['subsample', '0.8', '0.5 – 1.0', 'Fracción de filas por árbol'], ['scale_pos_weight', '15', '5 – 20', 'Compensa el desbalance 1 : 15']],
      lgbm: [['num_leaves', '63', '15 – 127', 'Hojas por árbol'], ['learning_rate', '0.05', '0.01 – 0.3 (log)', 'Tasa de aprendizaje'], ['n_estimators', '800', '200 – 2000', 'Iteraciones'], ['min_child_samples', '50', '10 – 200', 'Muestras mínimas por hoja'], ['is_unbalance', 'true', 'true | false', 'Ajuste automático del desbalance']],
      ens: [['método', 'stacking', 'promedio | stacking', 'Forma de combinar'], ['peso_rf', '0.5', '0.2 – 0.8', 'Peso de Random Forest'], ['peso_xgb', '0.5', '0.2 – 0.8', 'Peso de XGBoost'], ['meta_modelo', 'logístico', 'logístico', 'Modelo de segundo nivel']]
    };
    const V = [['spatial', 'Espacial', 'GroupKFold por bloques de 10 km'], ['temporal', 'Temporal', 'Ventana deslizante por años'], ['strat', 'Stratified K-Fold', 'Solo si no hay estructura espacial']];
    const MT = ['Recall', 'AUC-PR', 'F1', 'AUC-ROC', 'Precision', 'Especificidad', 'Accuracy'];
    return {
      sum, valid: sum === 100, invalid: sum !== 100,
      tw: (s.tr / Math.max(sum, 100) * 100) + '%', vw: (s.va / Math.max(sum, 100) * 100) + '%', sw: (s.te / Math.max(sum, 100) * 100) + '%',
      parts: [mk('tr', 'Entrenamiento', '#1D5FD1'), mk('va', 'Validación', '#4BA3E3'), mk('te', 'Prueba', '#0B1F3A')],
      vals: V.map(([id, t, d]) => ({ t, d, sel: String(s.val === id), border: s.val === id ? '2px solid #1D5FD1' : '1px solid #DDE3EA', bg: s.val === id ? '#E8F0FD' : '#FFFFFF', pick: () => this.setState({ val: id }) })),
      cv: s.cv, toggleCv: () => this.setState({ cv: !s.cv }), folds: s.folds,
      foldDec: () => this.setState({ folds: Math.max(3, s.folds - 1) }), foldInc: () => this.setState({ folds: Math.min(10, s.folds + 1) }),
      metrics: MT.map((n, i) => ({ n: i === 6 ? n + ' (solo referencia)' : n, bg: i < 2 ? '#0B1F3A' : '#EEF1F5', fg: i < 2 ? '#FFFFFF' : '#2B3A50' })),
      mtabs: [['rf', 'Random Forest'], ['xgb', 'XGBoost'], ['lgbm', 'LightGBM'], ['ens', 'RF + XGBoost']].map(([id, label]) => ({ label, sel: String(s.m === id), bg: s.m === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ m: id }) })),
      hp: HP[s.m].map(([p, v, r, d]) => ({ p, v, r, d }))
    };
  }
}
