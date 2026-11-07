// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-detalle-dataset',
  imports: [RouterLink],
  templateUrl: './detalle-dataset.html',
  host: { class: 'page-host' },
})
export class DetalleDatasetPage extends DcPage {
  constructor() { super(); this.state = { tab: 'meta', v: 'pr_diaria' }; }
  renderVals() {
    const s = this.state;
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const cov = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) cov.push(x >= R[y][0] && x <= R[y][1] ? '#4BA3E3' : 'transparent');
    const T = [['meta','Metadatos y cobertura'],['vars','Variables y distribución'],['qual','Calidad'],['hist','Historial'],['rel','Relacionados']];
    const VARS = [
      { n: 'pr_diaria', u: 'mm/día', m: '2.4', x: '187.0', na: '1.8 %', hist: [100, 62, 41, 28, 19, 13, 9, 6, 4, 3, 2, 1.5, 1, 0.6], max: '187 mm' },
      { n: 'pr_acum_3d', u: 'mm', m: '7.1', x: '312.5', na: '1.8 %', hist: [90, 70, 52, 36, 26, 18, 12, 8, 6, 4, 3, 2, 1.2, 0.7], max: '313 mm' },
      { n: 'pr_acum_7d', u: 'mm', m: '16.3', x: '498.2', na: '1.9 %', hist: [80, 72, 58, 44, 33, 24, 17, 12, 8, 6, 4, 2.5, 1.5, 1], max: '498 mm' },
      { n: 'pr_p99', u: 'mm/día', m: '41.6', x: '187.0', na: '0.0 %', hist: [20, 46, 70, 82, 64, 40, 26, 15, 9, 5, 3, 2, 1, 0.5], max: '187 mm' }
    ];
    const cur = VARS.find(v => v.n === s.v);
    const missing = []; for (let y = 1981; y <= 2026; y++) { const v = y < 1990 ? 8 - (y - 1981) * 0.5 : y < 2000 ? 3.2 - (y - 1990) * 0.15 : 1 + ((y * 7) % 5) / 5; const val = Math.max(0.4, v); missing.push({ y, v: val.toFixed(1), h: Math.round(val / 9 * 100) + '%', c: val > 5 ? '#EE8434' : '#4BA3E3' }); }
    const SS = { ok: ['Completado', '#DDF2EE', '#0B7A6D'], err: ['Fallido', '#F9DCDC', '#A32A2A'] };
    const H = [['2026-11-05 06:00', 'PRC-0110', 'Actualización mensual: registros de octubre', 'Sistema', 'ok'], ['2026-10-02 06:00', 'PRC-0098', 'Actualización mensual: registros de septiembre', 'Sistema', 'ok'], ['2026-09-18 14:22', 'PRC-0081', 'Recorte a Piura, Tumbes, Lambayeque', 'Analista', 'ok'], ['2026-09-18 14:05', 'PRC-0080', 'Remuestreo a 1 km (bilineal)', 'Analista', 'err'], ['2026-08-30 10:11', 'IMP-0004', 'Importación inicial v2.1', 'Administrador/a', 'ok']];
    return {
      tabs: T.map(([id, label]) => ({ label, sel: String(s.tab === id), line: s.tab === id ? '#1D5FD1' : 'transparent', fg: s.tab === id ? '#1D5FD1' : '#4A5A70', pick: () => this.setState({ tab: id }) })),
      tMeta: s.tab === 'meta', tVars: s.tab === 'vars', tQual: s.tab === 'qual', tHist: s.tab === 'hist', tRel: s.tab === 'rel',
      cov, missing,
      meta: [{ k: 'Producto', v: 'PISCO precipitación diaria' }, { k: 'Institución', v: 'SENAMHI' }, { k: 'Tipo de información', v: 'Climático · grilla' }, { k: 'Formato', v: 'NetCDF-4' }, { k: 'Resolución espacial', v: '0.1° (~10 km)' }, { k: 'Resolución temporal', v: 'Diaria' }, { k: 'CRS', v: 'EPSG:4326' }, { k: 'Registros', v: '16 800 000 celdas-día · DEMO' }, { k: 'Licencia', v: 'Uso con atribución a la fuente' }],
      vars: VARS.map(v => ({ ...v, sel: String(s.v === v.n), bg: s.v === v.n ? '#E8F0FD' : 'transparent', pick: () => this.setState({ v: v.n }) })),
      curVar: cur.n, curUnit: cur.u, histMax: cur.max,
      hist: cur.hist.map(h => Math.max(2, Math.round(Math.log10(h + 1) / 2.01 * 100)) + '%'),
      history: H.map(([f, id, a, u, st]) => ({ f, id, a, u, s: SS[st][0], bg: SS[st][1], fg: SS[st][2] })),
      related: [{ n: 'Modelo digital de elevación SRTM', src: 'NASA / USGS · GeoTIFF 30 m', why: 'Se integra con la lluvia para calcular TWI y acumulación de flujo.' }, { n: 'Red hidrográfica', src: 'ANA · SHP', why: 'Distancia a ríos y densidad de drenaje.' }, { n: 'Emergencias por inundación', src: 'INDECI · SINPAD', why: 'Etiquetas de eventos para la variable objetivo.' }, { n: 'Cobertura vegetal', src: 'MINAM · SHP', why: 'Modula la escorrentía en la misma celda.' }]
    };
  }
}
