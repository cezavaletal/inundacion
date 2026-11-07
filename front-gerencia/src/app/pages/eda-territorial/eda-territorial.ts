// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-territorial',
  imports: [],
  templateUrl: './eda-territorial.html',
  host: { class: 'page-host' },
})
export class EdaTerritorialPage extends DcPage {
  constructor() { super(); this.state = { dep: 'all' }; }
  renderVals() {
    const s = this.state;
    const D = ['Tumbes', 'Piura', 'Lambayeque', 'La Libertad', 'Loreto'];
    const cats = [['Urbano', '#1D5FD1'], ['Agrícola', '#B08B5A'], ['Matorral seco', '#D9C38E'], ['Bosque', '#3F7D4E'], ['Cuerpos de agua', '#4BA3E3'], ['Otros', '#9FB0C4']];
    const comp = s.dep === 'Loreto' ? { pos: [8, 6, 0, 52, 30, 4], neg: [1, 3, 0, 88, 4, 4] } : { pos: [34, 38, 12, 2, 9, 5], neg: [6, 18, 48, 10, 2, 16] };
    const mk = (arr) => arr.map((v, i) => ({ t: cats[i][0], c: cats[i][1], v, w: v + '%' }));
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const purples = ['#F1ECFA','#D3C6F0','#A891DE','#7A5BC4','#4E3394'];
    const pop = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) { if (x < R[y][0] || x > R[y][1]) { pop.push('transparent'); continue; } const d = x - R[y][0], n = ((x * 73 + y * 151) % 17) / 17; pop.push(purples[d <= 1 ? (n < 0.4 ? 4 : 3) : x >= 10 ? (n < 0.15 ? 2 : 0) : (n < 0.3 ? 2 : 1)]); }
    const U = { Tumbes: [4.1, 38], Piura: [2.6, 24], Lambayeque: [3.4, 18], 'La Libertad': [2.2, 21], Loreto: [0.2, 92] };
    const I = { Tumbes: ['62 (31 %)', '540 (27 %)', '820 (14 %)', '41 (39 %)'], Piura: ['412 (22 %)', '3 960 (19 %)', '5 340 (11 %)', '186 (28 %)'], Lambayeque: ['228 (16 %)', '2 410 (14 %)', '2 980 (9 %)', '74 (21 %)'], 'La Libertad': ['310 (9 %)', '3 870 (8 %)', '4 650 (6 %)', '128 (12 %)'], Loreto: ['486 (18 %)', '4 120 (15 %)', '1 210 (7 %)', '52 (24 %)'] };
    const on = (d) => s.dep === 'all' || s.dep === d;
    return {
      depName: s.dep === 'all' ? 'costa norte' : s.dep,
      deps: [['all', 'Todos']].concat(D.map(d => [d, d])).map(([id, label]) => ({ label, sel: String(s.dep === id), bg: s.dep === id ? '#0B1F3A' : '#FFFFFF', fg: s.dep === id ? '#FFFFFF' : '#0F1B2D', border: s.dep === id ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ dep: id }) })),
      landRows: [{ k: 'Inundado', parts: mk(comp.pos) }, { k: 'No inundado', parts: mk(comp.neg) }],
      landLegend: cats.map(([t, c]) => ({ t, c })),
      pop, purples,
      urb: D.map(d => ({ d, u: U[d][0], v: U[d][1], uw: (U[d][0] / 5 * 100 * 0.6) + '%', vw: (U[d][1] * 0.6) + '%', bg: on(d) && s.dep !== 'all' ? '#E8F0FD' : 'transparent', w: on(d) && s.dep !== 'all' ? '700' : '500' })),
      infra: D.map(d => ({ d, s: I[d][0], e: I[d][1], v: I[d][2], p: I[d][3], bg: on(d) && s.dep !== 'all' ? '#E8F0FD' : 'transparent', w: on(d) && s.dep !== 'all' ? '700' : '500' }))
    };
  }
}
