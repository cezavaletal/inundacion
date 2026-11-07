// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-espacial',
  imports: [],
  templateUrl: './eda-espacial.html',
  host: { class: 'page-host' },
})
export class EdaEspacialPage extends DcPage {
  constructor() { super(); this.state = { mode: 'points' }; }
  renderVals() {
    const mode = this.state.mode;
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const C = [{ x: 2.5, y: 4.4, n: 214, id: 'C1', c: 'Piura – Castilla – Catacaos', d: 'Piura', r: '28 km' }, { x: 1.3, y: 2.3, n: 96, id: 'C2', c: 'Tumbes – Zarumilla', d: 'Tumbes', r: '19 km' }, { x: 3.6, y: 6.5, n: 118, id: 'C3', c: 'Chiclayo – Ferreñafe', d: 'Lambayeque', r: '22 km' }, { x: 4.5, y: 8.8, n: 102, id: 'C4', c: 'Trujillo – Virú', d: 'La Libertad', r: '25 km' }, { x: 13, y: 3.5, n: 143, id: 'C5', c: 'Iquitos – Nauta', d: 'Loreto', r: '41 km' }];
    const heatPal = ['#FFF5E6', '#FCD9A8', '#F6A65A', '#E2712A', '#A9410E'];
    const cells = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) { const inside = x >= R[y][0] && x <= R[y][1]; if (!inside) { cells.push('transparent'); continue; } if (mode !== 'density') { cells.push('#D5DEE8'); continue; } let v = 0; C.forEach(k => { const d = Math.hypot(x + 0.5 - k.x, y + 0.5 - k.y); v += k.n / 100 * Math.exp(-d * d / 2.2); }); cells.push(heatPal[v > 1.5 ? 4 : v > 0.9 ? 3 : v > 0.45 ? 2 : v > 0.15 ? 1 : 0]); }
    const step = 21, cell = 20;
    let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const points = []; C.forEach(k => { const m = Math.round(k.n / 8); for (let i = 0; i < m; i++) { const a = rnd() * Math.PI * 2, rr = Math.sqrt(rnd()) * (k.id === 'C5' ? 1.6 : 1.1); points.push({ l: ((k.x + Math.cos(a) * rr) * step).toFixed(1) + 'px', t: ((k.y + Math.sin(a) * rr) * step).toFixed(1) + 'px' }); } });
    for (let i = 0; i < 14; i++) { const y = Math.floor(rnd() * 20), x = R[y][0] + Math.floor(rnd() * (R[y][1] - R[y][0])); points.push({ l: ((x + 0.5) * step) + 'px', t: ((y + 0.5) * step) + 'px' }); }
    const clusters = C.map(k => ({ l: (k.x * step) + 'px', t: (k.y * step) + 'px', s: Math.round(28 + k.n / 6) + 'px', n: k.n }));
    const M = { points: ['Mapa de puntos históricos', 'Cada punto es un evento registrado', 'Unidades: eventos'], clusters: ['Clusters espaciales', 'Tamaño proporcional al número de eventos', 'Unidades: eventos por cluster'], density: ['Mapa de calor de concentración', 'Densidad kernel gaussiana', 'Unidades: eventos por 100 km²'] }[mode];
    const dep = [['Piura', 214], ['Loreto', 143], ['Lambayeque', 118], ['La Libertad', 102], ['Tumbes', 96]];
    const mon = [92, 128, 156, 109, 38, 14, 9, 8, 11, 22, 31, 55]; const ms = ['E','F','M','A','M','J','J','A','S','O','N','D'];
    return {
      cells, points, clusters, heatPal,
      isPoints: mode === 'points', isClusters: mode === 'clusters', isDensity: mode === 'density',
      mapTitle: M[0], mapSub: M[1], mapUnit: M[2],
      modes: [['points', 'Puntos'], ['clusters', 'Clusters'], ['density', 'Densidad']].map(([id, label]) => ({ label, sel: String(mode === id), bg: mode === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ mode: id }) })),
      byDep: dep.map(([n, v]) => ({ n, v, w: (v / 214 * 100) + '%' })),
      byMonth: mon.map((v, i) => ({ m: ms[i], v, h: (v / 156 * 100) + '%' })),
      clusterRows: C.map(k => ({ id: k.id, c: k.c, d: k.d, n: k.n, r: k.r }))
    };
  }
}
