// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-correlaciones',
  imports: [RouterLink],
  templateUrl: './eda-correlaciones.html',
  host: { class: 'page-host' },
})
export class EdaCorrelacionesPage extends DcPage {
  constructor() { super(); this.state = { i: 2, j: 3, method: 'spearman' }; }
  renderVals() {
    const s = this.state;
    const N = [['Elevación', 'Elev'], ['Pendiente', 'Pend'], ['TWI', 'TWI'], ['Acumulación de flujo', 'Flujo'], ['Distancia a ríos', 'DRío'], ['Densidad de drenaje', 'DDren'], ['Precip. acumulada', 'PAc'], ['Precip. máxima', 'PMax'], ['Densidad poblacional', 'Pob']];
    const U = [[0.71, -0.62, -0.38, 0.55, -0.12, 0.18, 0.10, -0.35], [-0.78, -0.30, 0.42, 0.05, 0.12, 0.08, -0.28], [0.83, -0.58, 0.22, -0.04, 0.02, 0.21], [-0.66, 0.31, 0.03, 0.05, 0.12], [-0.41, -0.06, -0.03, -0.30], [0.15, 0.12, 0.06], [0.88, 0.04], [0.03]];
    const f = s.method === 'pearson' ? 0.92 : 1;
    const r = (a, b) => { if (a === b) return 1; const i = Math.min(a, b), j = Math.max(a, b); return U[i][j - i - 1] * f; };
    const color = (v) => { const t = Math.abs(v); const mix = (c) => Math.round(255 + (c - 255) * t); return v >= 0 ? 'rgb(' + mix(194) + ',' + mix(87) + ',' + mix(12) + ')' : 'rgb(' + mix(29) + ',' + mix(95) + ',' + mix(209) + ')'; };
    const rows = N.map((n, a) => ({ n: n[1], cells: N.map((m, b) => { const v = r(a, b); const sel = (s.i === a && s.j === b) || (s.i === b && s.j === a); return { t: a === b ? '1' : v.toFixed(2).replace('0.', '.'), bg: color(v), fg: Math.abs(v) > 0.55 ? '#FFFFFF' : '#0F1B2D', border: sel ? '2px solid #0B1F3A' : '0', label: n[0] + ' y ' + m[0] + ': ' + v.toFixed(2), pick: () => { if (a !== b) this.setState({ i: a, j: b }); } }; }) }));
    const rv = r(s.i, s.j);
    let seed = 7 + s.i * 13 + s.j * 31; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const pts = []; for (let k = 0; k < 150; k++) { const u1 = rnd() || 0.01, u2 = rnd(); const z1 = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2); const u3 = rnd() || 0.01, u4 = rnd(); const z2 = Math.sqrt(-2 * Math.log(u3)) * Math.cos(2 * Math.PI * u4); const y = rv * z1 + Math.sqrt(1 - rv * rv) * z2; const pos = rnd() < 0.08; pts.push({ x: Math.max(1, Math.min(99, 50 + z1 * 16)).toFixed(1) + '%', y: Math.max(1, Math.min(99, 50 + y * 16)).toFixed(1) + '%', c: pos ? '#C62E2E' : '#3FAE9C' }); }
    const strength = Math.abs(rv) >= 0.8 ? 'muy fuerte' : Math.abs(rv) >= 0.5 ? 'fuerte' : Math.abs(rv) >= 0.3 ? 'moderada' : 'débil';
    const B = [['Distancia a ríos', [-1.6, -1.2, -0.9, -0.4, 0.4], [-1.2, -0.3, 0.2, 0.8, 2.2]], ['TWI', [-0.2, 0.6, 1.1, 1.6, 2.6], [-1.6, -0.7, -0.2, 0.4, 1.4]], ['Elevación', [-1.4, -1.1, -0.9, -0.6, 0.2], [-1.0, -0.4, 0.1, 0.7, 2.4]], ['Pendiente', [-1.2, -1.0, -0.8, -0.5, 0.1], [-1.0, -0.5, -0.1, 0.6, 2.2]], ['Precip. máxima', [-0.8, 0.0, 0.5, 1.0, 2.0], [-1.4, -0.6, -0.1, 0.4, 1.6]]];
    const p = (z) => ((z + 3) / 6 * 100).toFixed(1) + '%';
    const w = (a, b) => ((b - a) / 6 * 100).toFixed(1) + '%';
    const boxes = B.map(([n, a, b]) => ({ n, pw1: p(a[0]), pww: w(a[0], a[4]), pq1: p(a[1]), pqw: w(a[1], a[3]), pm: p(a[2]), nw1: p(b[0]), nww: w(b[0], b[4]), nq1: p(b[1]), nqw: w(b[1], b[3]), nm: p(b[2]) }));
    const VIF = [['TWI', 6.8], ['Acumulación de flujo', 5.9], ['Precip. máxima', 5.1], ['Precip. acumulada', 4.8], ['Pendiente', 4.2], ['Elevación', 3.9], ['Distancia a ríos', 2.7], ['Densidad de drenaje', 1.4], ['Densidad poblacional', 1.3]];
    return {
      method: s.method, methodName: s.method === 'pearson' ? 'Pearson' : 'Spearman',
      setMethod: (e) => this.setState({ method: e.target.value }),
      names: N.map(n => ({ s: n[1] })), rows, pts, boxes,
      pairName: N[s.i][0] + ' vs ' + N[s.j][0], xName: N[s.i][0], yName: N[s.j][0], pairR: rv.toFixed(2),
      pairInterp: 'Interpretación: relación ' + (rv >= 0 ? 'positiva' : 'negativa') + ' ' + strength + '. ' + (Math.abs(rv) >= 0.8 ? 'Ambas variables aportan casi la misma información; considerar excluir una.' : 'Las variables aportan información distinta y pueden convivir en el modelo.'),
      vif: VIF.map(([n, v]) => ({ n, v: v.toFixed(1), w: Math.min(100, v / 8 * 100) + '%', c: v > 5 ? '#EE8434' : '#1D5FD1', tc: v > 5 ? '#8A3E06' : '#0F1B2D', fw: v > 5 ? '700' : '400' }))
    };
  }
}
