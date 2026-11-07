// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-climatico',
  imports: [],
  templateUrl: './eda-climatico.html',
  host: { class: 'page-host' },
})
export class EdaClimaticoPage extends DcPage {
  constructor() { super(); this.state = { dep: 'Piura', m: 'acum' }; }
  renderVals() {
    const s = this.state;
    const scale = { Piura: 1, Tumbes: 1.3, Lambayeque: 0.6, 'La Libertad': 0.5, Loreto: 6.5 }[s.dep];
    const amazon = s.dep === 'Loreto';
    const base = [210, 340, 260, 180, 230, 150, 290, 200, 520, 310, 240, 190, 260, 300, 220, 410, 280, 1650, 330, 360, 210, 250, 320, 1120, 380, 300];
    const yrs = base.map((v, i) => amazon ? 2600 + ((i * 37) % 9) * 60 + (i === 12 ? 400 : 0) : v * scale);
    const M = {
      acum: { t: 'Precipitación acumulada anual', u: 'mm/año', f: (v) => v },
      max: { t: 'Precipitación máxima diaria', u: 'mm/día', f: (v) => amazon ? v / 28 : Math.pow(v, 0.62) * 1.6 },
      int: { t: 'Intensidad media en días de lluvia', u: 'mm/día', f: (v) => amazon ? v / 160 : Math.pow(v, 0.45) * 0.9 }
    }[s.m];
    const vals = yrs.map(M.f);
    const top = Math.ceil(Math.max(...vals) * 1.1 / 10) * 10;
    const pts = vals.map((v, i) => [(i / (vals.length - 1)) * 500, 180 - v / top * 180]);
    const linePath = 'M' + pts.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' L');
    const avg = vals.reduce((a, b) => a + b, 0) / vals.length; const ay = (180 - avg / top * 180).toFixed(1);
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const blues = ['#EAF3FB','#BBD8F0','#7FB4E0','#3D86C6','#1A4F8A'];
    const pmap = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) { if (x < R[y][0] || x > R[y][1]) { pmap.push('transparent'); continue; } const d = x - R[y][0]; const n = ((x * 73 + y * 151) % 17) / 17; let l = (x >= 10 && y <= 12) ? (n < 0.5 ? 4 : 3) : d <= 1 ? (y <= 5 ? 1 : 0) : (y > 12 ? 1 : 2); pmap.push(blues[l]); }
    const ms = ['E','F','M','A','M','J','J','A','S','O','N','D'];
    const mon = amazon ? [290, 300, 330, 310, 240, 170, 150, 160, 190, 230, 250, 280] : [40, 70, 90, 35, 6, 1, 0, 0, 0, 1, 2, 10].map(v => v * scale);
    const bmax = Math.max(...mon) * 2.2;
    const pc = (v) => Math.min(100, v / bmax * 100).toFixed(1) + '%';
    const box = mon.map((m, i) => ({ m: ms[i], med: Math.round(m), q1: pc(m * 0.55), iqr: pc(m * 0.9), mp: pc(m), wlo: pc(m * 0.15), wh: pc(m * 1.9) }));
    const heat = []; for (let y = 2015; y <= 2025; y++) { const k = y - 2000; const f = yrs[k] / (yrs.reduce((a, b) => a + b, 0) / yrs.length); heat.push({ y: String(y), cells: mon.map((m, i) => { const v = m * f * (0.8 + ((i * 7 + y) % 5) / 10); const a = Math.min(1, (v / (m + 1)) / 3); const l = a < 0.2 ? 0 : a < 0.35 ? 1 : a < 0.5 ? 2 : a < 0.75 ? 3 : 4; return { bg: m < 2 && !amazon ? '#F3F5F8' : blues[l], t: y + '-' + ms[i] + ': ' + Math.round(v) + ' mm' }; }) }); }
    const fmt = (v) => v >= 100 ? String(Math.round(v)) : v.toFixed(0);
    return {
      dep: s.dep, linePath, avgPath: 'M0 ' + ay + ' L500 ' + ay, lineTitle: M.t, lineUnit: M.u, yMax: fmt(top), yMid: fmt(top / 2),
      lineInterp: amazon ? 'Interpretación: en Loreto la lluvia es alta y regular; las inundaciones responden más a la creciente de los ríos que a años extremos.' : 'Interpretación: dos años (2017 y 2023) superan varias veces el promedio; en la costa norte los eventos se asocian a estos extremos y no a la lluvia media.',
      seasonInterp: amazon ? 'Interpretación: régimen lluvioso casi todo el año, con máximo entre diciembre y abril.' : 'Interpretación: casi toda la lluvia cae de enero a abril; la amplitud de las cajas en marzo refleja la variabilidad entre años.',
      metrics: [['acum', 'Acumulada'], ['max', 'Máxima'], ['int', 'Intensidad']].map(([id, label]) => ({ label, sel: String(s.m === id), bg: s.m === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ m: id }) })),
      setDep: (e) => this.setState({ dep: e.target.value }),
      pmap, blues, box, heat, months: ms
    };
  }
}
