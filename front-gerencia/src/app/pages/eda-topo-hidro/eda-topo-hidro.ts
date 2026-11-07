// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-topo-hidro',
  imports: [],
  templateUrl: './eda-topo-hidro.html',
  host: { class: 'page-host' },
})
export class EdaTopoHidroPage extends DcPage {
  constructor() { super(); this.state = { v: 'elev' }; }
  renderVals() {
    const greens = ['#E8F0E0','#BFD8A6','#D9C38E','#B08B5A','#7A5A3A'];
    const blues = ['#EAF3FB','#BBD8F0','#7FB4E0','#3D86C6','#1A4F8A'];
    const V = {
      elev: { n: 'Elevación', u: 'm s.n.m.', lo: '0', hi: '600+', src: 'DEM SRTM 30 m', how: 'Altura sobre el nivel del mar', pal: greens, f: (d) => d < 3 ? 0 : d < 6 ? 1 : d < 10 ? 2 : d < 14 ? 3 : 4, neg: [20, 28, 35, 42, 50, 58, 62, 66, 70, 72, 74, 76], pos: [100, 82, 56, 30, 16, 8, 4, 2, 1, 1, 0, 0], i: 'Interpretación: las celdas inundadas se concentran bajo los 100 m, en la llanura del río.' },
      pend: { n: 'Pendiente', u: 'grados', lo: '0', hi: '30+', src: 'Derivado del DEM', how: 'Ángulo del terreno por celda', pal: greens, f: (d) => d < 4 ? 0 : d < 8 ? 1 : d < 11 ? 2 : d < 14 ? 3 : 4, neg: [30, 40, 50, 58, 64, 70, 72, 70, 66, 60, 54, 48], pos: [100, 74, 40, 18, 8, 4, 2, 1, 0, 0, 0, 0], i: 'Interpretación: casi todos los eventos ocurren con pendiente menor a 3°.' },
      twi: { n: 'TWI', u: 'adimensional', lo: '2', hi: '20', src: 'Índice topográfico de humedad, desde DEM', how: 'ln(área de drenaje / tan pendiente)', pal: blues, f: (d) => d < 2 ? 4 : d < 4 ? 3 : d < 7 ? 2 : d < 11 ? 1 : 0, neg: [40, 62, 78, 84, 80, 70, 56, 42, 30, 20, 12, 6], pos: [2, 4, 8, 14, 24, 38, 56, 74, 90, 100, 82, 60], i: 'Interpretación: valores altos de TWI indican zonas donde el agua tiende a acumularse; separan bien las clases.' },
      flow: { n: 'Acumulación de flujo', u: 'log₁₀ celdas', lo: '0', hi: '7', src: 'Algoritmo D8 sobre DEM', how: 'Celdas que drenan hacia cada celda', pal: blues, f: (d) => d === 3 ? 4 : d < 2 ? 3 : d < 5 ? 2 : d < 9 ? 1 : 0, neg: [100, 80, 60, 44, 30, 20, 14, 10, 6, 4, 2, 1], pos: [10, 16, 24, 32, 42, 52, 62, 72, 82, 90, 96, 100], i: 'Interpretación: las celdas inundadas reciben drenaje de áreas grandes; la variable es muy sesgada, conviene usarla en escala logarítmica.' },
      dist: { n: 'Distancia a ríos', u: 'km', lo: '0', hi: '12+', src: 'Red hidrográfica ANA', how: 'Distancia euclidiana al cauce más cercano', pal: blues, f: (d) => d < 2 ? 4 : d < 4 ? 3 : d < 7 ? 2 : d < 11 ? 1 : 0, neg: [18, 26, 34, 44, 52, 60, 66, 70, 74, 76, 78, 80], pos: [100, 70, 44, 26, 14, 8, 5, 3, 2, 1, 1, 0], i: 'Interpretación: la proporción de celdas inundadas cae rápido al alejarse del cauce.' },
      dd: { n: 'Densidad de drenaje', u: 'km/km²', lo: '0', hi: '3', src: 'Red hidrográfica ANA', how: 'Longitud de cauces por unidad de área', pal: blues, f: (d) => d < 4 ? 3 : d < 9 ? 2 : 1, neg: [40, 56, 70, 76, 72, 64, 52, 40, 30, 20, 12, 8], pos: [20, 30, 44, 58, 70, 78, 80, 74, 62, 48, 34, 20], i: 'Interpretación: diferencia moderada entre clases; aporta información complementaria a la distancia a ríos.' }
    };
    const c = V[this.state.v];
    const cells = []; for (let y = 0; y < 12; y++) for (let x = 0; x < 18; x++) { const rx = 3 + Math.sin(y / 2) * 1.2; const d = Math.abs(x - rx) + (((x * 31 + y * 17) % 11) / 11) * 1.5; cells.push(c.pal[c.f(d)]); }
    return {
      cur: c, cells, pal: c.pal,
      bins: c.neg.map((n, i) => ({ neg: n + '%', pos: c.pos[i] + '%' })),
      tabs: Object.keys(V).map(k => ({ label: V[k].n, sel: String(this.state.v === k), bg: this.state.v === k ? '#0B1F3A' : '#FFFFFF', fg: this.state.v === k ? '#FFFFFF' : '#0F1B2D', border: this.state.v === k ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ v: k }) })),
      table: [['Elevación', 'm', '28', '118', 1.21], ['Pendiente', '°', '0.9', '4.6', 1.05], ['TWI', '—', '11.2', '7.1', 1.34], ['Acumulación de flujo', 'log₁₀', '4.8', '2.1', 1.12], ['Distancia a ríos', 'km', '0.7', '3.9', 1.42], ['Densidad de drenaje', 'km/km²', '1.4', '1.0', 0.46]].map(([n, u, a, b, d]) => ({ n, u, a, b, d: d.toFixed(2), w: Math.min(100, d / 1.5 * 100) + '%' }))
    };
  }
}
