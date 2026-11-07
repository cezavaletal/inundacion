// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-historial-geo',
  imports: [RouterLink],
  templateUrl: './historial-geo.html',
  host: { class: 'page-host' },
})
export class HistorialGeoPage extends DcPage {
  constructor() { super(); this.state = { year: null, dep: 'all', sel: 'e1' }; }
  renderVals() {
    const s = this.state;
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const base = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) base.push(x >= R[y][0] && x <= R[y][1] ? '#D5DEE8' : 'transparent');
    const SV = { 'Muy alta': ['#C62E2E', '#F9DCDC', '#8C1D1D'], 'Alta': ['#EE8434', '#FDE6D3', '#8A3E06'], 'Moderada': ['#F2C94C', '#FDF3D2', '#6B4F00'], 'Sin dato': ['#7A889B', '#EEF1F5', '#4A5A70'] };
    const E = [
      { id: 'e1', y: 2017, f: '2017-03-27', place: 'Castilla, Piura', dep: 'Piura', s: 'Muy alta', a: '18.6 km²', km: 18.6, x: 2.6, yy: 4.6, src: 'INDECI-SINPAD', cause: 'Desborde del río Piura' },
      { id: 'e2', y: 2017, f: '2017-03-14', place: 'Tumbes, Tumbes', dep: 'Tumbes', s: 'Alta', a: '7.9 km²', km: 7.9, x: 1.3, yy: 2.4, src: 'INDECI-SINPAD', cause: 'Lluvias intensas' },
      { id: 'e3', y: 2017, f: '2017-02-20', place: 'Chiclayo, Lambayeque', dep: 'Lambayeque', s: 'Alta', a: '5.1 km²', km: 5.1, x: 3.6, yy: 6.5, src: 'INDECI-SINPAD', cause: 'Anegamiento urbano' },
      { id: 'e4', y: 2023, f: '2023-03-10', place: 'Trujillo, La Libertad', dep: 'La Libertad', s: 'Moderada', a: '2.3 km²', km: 2.3, x: 4.4, yy: 8.7, src: 'INDECI-SINPAD', cause: 'Activación de quebradas' },
      { id: 'e5', y: 2023, f: '2023-03-08', place: 'Sullana, Piura', dep: 'Piura', s: 'Alta', a: '4.7 km²', km: 4.7, x: 2.4, yy: 3.6, src: 'INDECI-SINPAD', cause: 'Lluvias intensas' },
      { id: 'e6', y: 2019, f: '2019-04-02', place: 'Iquitos, Loreto', dep: 'Loreto', s: 'Moderada', a: '9.4 km²', km: 9.4, x: 13.2, yy: 3.4, src: 'INDECI-SINPAD', cause: 'Creciente del río Amazonas' },
      { id: 'e7', y: 2022, f: '2022-03-21', place: 'Yurimaguas, Loreto', dep: 'Loreto', s: 'Sin dato', a: '—', km: 3, x: 10.8, yy: 6.2, src: 'Reporte municipal', cause: 'Creciente del río Huallaga' },
      { id: 'e8', y: 2024, f: '2024-02-18', place: 'Ferreñafe, Lambayeque', dep: 'Lambayeque', s: 'Moderada', a: '1.2 km²', km: 1.2, x: 3.9, yy: 6.0, src: 'INDECI-SINPAD', cause: 'Lluvias intensas' }
    ];
    const counts = { 2015: 38, 2016: 44, 2017: 121, 2018: 52, 2019: 61, 2020: 35, 2021: 48, 2022: 57, 2023: 96, 2024: 63, 2025: 58 };
    const years = Object.keys(counts).map(y => { const n = counts[y]; const sel = s.year === Number(y); return { y, n, sel: String(sel), h: Math.round(n / 125 * 100) + '%', c: s.year === null || sel ? '#1D5FD1' : '#C9D6E8', lc: sel ? '#0F1B2D' : '#5B6B80', w: sel ? '700' : '400', pick: () => this.setState({ year: Number(y) }) }; });
    const list = E.filter(e => (s.year === null || e.y === s.year) && (s.dep === 'all' || e.dep === s.dep));
    const step = 21, cell = 20;
    const pts = list.map(e => { const sz = Math.round(10 + Math.min(e.km, 20)); return { label: e.place + ', ' + e.f, left: (e.x * step + cell / 2) + 'px', top: (e.yy * step + cell / 2) + 'px', size: sz + 'px', c: SV[e.s][0], ring: s.sel === e.id ? '0 0 0 3px #0B1F3A' : 'none', pick: () => this.setState({ sel: e.id }) }; });
    const rows = list.map(e => ({ ...e, sbg: SV[e.s][1], sfg: SV[e.s][2], bg: s.sel === e.id ? '#E8F0FD' : '#FFFFFF', pick: () => this.setState({ sel: e.id }) }));
    const se = list.find(e => e.id === s.sel);
    return {
      base, years, pts, rows, dep: s.dep,
      hasRows: rows.length > 0, noRows: rows.length === 0,
      countText: (s.year ? s.year : '2015–2025') + ' · ' + (s.dep === 'all' ? '5 departamentos' : s.dep) + ' · ' + list.length + ' eventos de muestra (DEMO)',
      sev: [['Muy alta', '#C62E2E'], ['Alta', '#EE8434'], ['Moderada', '#F2C94C'], ['Sin dato', '#7A889B']].map(([t, c]) => ({ t, c })),
      hasSel: !!se, noSel: !se,
      sel: se ? { place: se.place, s: se.s, bg: SV[se.s][1], fg: SV[se.s][2], rows: [{ k: 'Fecha', v: se.f }, { k: 'Causa reportada', v: se.cause }, { k: 'Área afectada', v: se.a }, { k: 'Coordenadas', v: '-' + (2.9 + se.yy * 0.55).toFixed(2) + '°, -' + (81.0 - se.x * 0.6).toFixed(2) + '°' }, { k: 'Fuente', v: se.src + ' · DEMO' }] } : {},
      allYears: () => this.setState({ year: null }),
      setDep: (e) => this.setState({ dep: e.target.value })
    };
  }
}
