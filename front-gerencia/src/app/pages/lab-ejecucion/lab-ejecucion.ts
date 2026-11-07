// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-ejecucion',
  imports: [RouterLink],
  templateUrl: './lab-ejecucion.html',
  host: { class: 'page-host' },
})
export class LabEjecucionPage extends DcPage {
  constructor() { super(); this.state = { st: 'train' }; }
  renderVals() {
    const st = this.state.st;
    const S = {
      pend: ['Pendiente', '#EEF1F5', '#4A5A70'], prep: ['Preparando datos', '#E5F1FB', '#1F6FA8'], train: ['Entrenando', '#E8F0FD', '#1D5FD1'], valid: ['Validando', '#E8F0FD', '#1D5FD1'],
      eval: ['Evaluando', '#EFEAFB', '#5B3FB0'], done: ['Completado', '#DDF2EE', '#0B7A6D'], fail: ['Fallido', '#F9DCDC', '#A32A2A'], cancel: ['Cancelado', '#EEF1F5', '#5B6B80']
    };
    const P = { pend: [0, -1, '—', '00:00:00', '—', '—'], prep: [8, 0, 'Todos', '00:03:12', '—', '—'], train: [42, 1, 'XGBoost', '00:21:47', '312 / 800', '0.61'], valid: [68, 2, 'LightGBM', '00:36:05', 'fold 2 / 5', '0.58'], eval: [88, 3, 'RF + XGBoost', '00:48:30', '—', '0.63'], done: [100, 4, '—', '00:54:12', '—', '—'], fail: [37, 2, 'LightGBM', '00:19:58', 'fold 3 / 5', '—'], cancel: [51, 1, 'XGBoost', '00:26:40', '410 / 800', '—'] }[st];
    const stageNames = ['Preparando datos', 'Entrenando', 'Validando', 'Evaluando'];
    const stages = stageNames.map((t, i) => { const done = i < P[1]; const cur = i === P[1] && P[1] < 4; const bad = cur && (st === 'fail' || st === 'cancel'); return { t, mark: done ? '✓' : (bad ? '!' : String(i + 1)), dot: done ? '#0E9F8E' : bad ? '#A32A2A' : cur ? '#1D5FD1' : '#B8C3D1', border: cur ? '#1D5FD1' : '#DDE3EA', bg: cur ? '#E8F0FD' : '#FFFFFF', w: cur ? '700' : '500' }; });
    const MS = { ok: ['Completado', '#DDF2EE', '#0B7A6D'], run: ['En curso', '#E8F0FD', '#1D5FD1'], wait: ['En cola', '#EEF1F5', '#4A5A70'], err: ['Fallido', '#F9DCDC', '#A32A2A'], stop: ['Cancelado', '#EEF1F5', '#5B6B80'] };
    const order = ['Random Forest', 'XGBoost', 'LightGBM', 'RF + XGBoost', 'Índice por reglas'];
    const mstat = { pend: ['wait', 'wait', 'wait', 'wait', 'wait'], prep: ['wait', 'wait', 'wait', 'wait', 'wait'], train: ['ok', 'run', 'wait', 'wait', 'ok'], valid: ['ok', 'ok', 'run', 'wait', 'ok'], eval: ['ok', 'ok', 'ok', 'run', 'ok'], done: ['ok', 'ok', 'ok', 'ok', 'ok'], fail: ['ok', 'ok', 'err', 'wait', 'ok'], cancel: ['ok', 'stop', 'stop', 'stop', 'ok'] }[st];
    const mpct = { ok: '100 %', run: '—', wait: '0 %', err: '—', stop: '—' };
    const fv = { pend: [], prep: [], train: [0.58, 0.63, 0.55], valid: [0.59, 0.56], eval: [0.62, 0.66, 0.60, 0.64, 0.61], done: [0.62, 0.66, 0.60, 0.64, 0.61], fail: [0.57, 0.54], cancel: [0.58, 0.63] }[st];
    const folds = [0, 1, 2, 3, 4].map(i => fv[i] !== undefined ? { t: fv[i].toFixed(2), h: (fv[i] * 100) + '%', c: '#1D5FD1' } : { t: '—', h: '8%', c: '#D5DDE6' });
    const baseLogs = [['09:00:02 INFO  RUN-0001 encolado · 4 modelos + índice por reglas', '#9FB4CF'], ['09:00:05 INFO  cargando loreto_v0 · 120 000 filas · 12 variables', '#C9D6E8'], ['09:03:14 INFO  bloques espaciales 10 km generados · 5 folds', '#C9D6E8']];
    const extra = {
      pend: [], prep: [],
      train: [['09:03:20 INFO  Random Forest finalizado · 5 folds', '#7FD8C8'], ['09:12:41 INFO  XGBoost iter 300 · val aucpr 0.61 (DEMO)', '#C9D6E8'], ['09:12:58 INFO  XGBoost iter 312 · val aucpr 0.61 (DEMO)', '#C9D6E8']],
      valid: [['09:03:20 INFO  Random Forest finalizado', '#7FD8C8'], ['09:25:02 INFO  XGBoost finalizado · parada temprana iter 640', '#7FD8C8'], ['09:36:05 INFO  LightGBM validando fold 2 / 5', '#C9D6E8']],
      eval: [['09:41:10 INFO  LightGBM finalizado', '#7FD8C8'], ['09:48:30 INFO  stacking RF + XGBoost · evaluando en prueba', '#C9D6E8']],
      done: [['09:54:12 INFO  evaluación final completada · resultados listos', '#7FD8C8']],
      fail: [['09:19:58 ERROR LightGBM fold 3: sin ejemplos positivos', '#F5A3A3'], ['09:19:58 WARN  ejecución detenida; modelos previos conservados', '#F2D38A']],
      cancel: [['09:26:40 WARN  cancelado por Investigador/a · XGBoost iter 410', '#F2D38A']]
    }[st];
    const logs = (st === 'pend' ? baseLogs.slice(0, 1) : baseLogs).concat(extra).map(([t, c]) => ({ t, c }));
    return {
      states: Object.keys(S).map(k => ({ label: S[k][0], sel: String(st === k), bg: st === k ? '#0B1F3A' : '#FFFFFF', fg: st === k ? '#FFFFFF' : '#0F1B2D', border: st === k ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ st: k }) })),
      cur: {
        label: S[st][0], bg: S[st][1], fg: S[st][2], model: P[2], pct: P[0], w: P[0] + '%', bar: st === 'fail' ? '#C62E2E' : st === 'cancel' ? '#9FB0C4' : st === 'done' ? '#0E9F8E' : '#1D5FD1',
        facts: [{ k: 'Tiempo transcurrido', v: P[3] }, { k: 'Etapa actual', v: P[1] >= 0 && P[1] < 4 ? stageNames[P[1]] : (st === 'done' ? 'Finalizado' : '—') }, { k: 'Iteración', v: P[4] }, { k: 'Métrica actual (AUC-PR val.)', v: P[5] === '—' ? '—' : P[5] + ' DEMO' }],
        stages, isFail: st === 'fail',
        models: order.map((n, i) => ({ n, s: MS[mstat[i]][0], bg: MS[mstat[i]][1], fg: MS[mstat[i]][2], p: mpct[mstat[i]] })),
        folds, logs
      },
      canCancel: ['pend', 'prep', 'train', 'valid', 'eval'].includes(st), canRetry: st === 'fail' || st === 'cancel', isDone: st === 'done',
      cancel: () => this.setState({ st: 'cancel' }), retry: () => this.setState({ st: 'prep' })
    };
  }
}
