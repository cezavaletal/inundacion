// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-catalogo',
  imports: [RouterLink],
  templateUrl: './catalogo.html',
  host: { class: 'page-host' },
})
export class CatalogoPage extends DcPage {
  constructor() { super(); this.state = { q: '', type: 'Todos', st: 'all' }; }
  renderVals() {
    const s = this.state;
    const V = { 'Validado': ['#DDF2EE', '#0B7A6D'], 'En revisión': ['#FDF3D2', '#6B4F00'], 'Con errores': ['#F9DCDC', '#A32A2A'] };
    const D = [
      ['Precipitación diaria PISCO','SENAMHI','Climático','NetCDF','0.1°','Nacional','1981–2026','05/11/2026','Validado','16 800 000'],
      ['Modelo digital de elevación SRTM','NASA / USGS','Topográfico','GeoTIFF','30 m','Nacional','2000','12/08/2026','Validado','1 420 000 000'],
      ['Red hidrográfica','ANA','Hidrológico','SHP','1:100 000','Nacional','2021','02/09/2026','Validado','48 210'],
      ['Cobertura vegetal','MINAM','Territorial','SHP','1:100 000','Nacional','2015','20/07/2026','En revisión','31 554'],
      ['Límites político-administrativos','INEI','Territorial','GeoJSON','Distrital','Nacional','2023','15/06/2026','Validado','1 891'],
      ['Centros poblados','INEI · Censo 2017','Exposición','CSV','Puntual','Nacional','2017','06/11/2026','Con errores','94 922'],
      ['Establecimientos de salud','MINSA · RENIPRESS','Exposición','CSV','Puntual','Nacional','2026','28/10/2026','Validado','24 310'],
      ['Locales educativos','MINEDU · ESCALE','Exposición','CSV','Puntual','Nacional','2025','11/10/2026','En revisión','56 870'],
      ['Red vial nacional','MTC','Exposición','SHP','1:100 000','Nacional','2024','19/09/2026','Validado','12 640'],
      ['Emergencias por inundación','INDECI · SINPAD','Eventos','CSV','Puntual','Nacional','2003–2026','01/11/2026','En revisión','8 412']
    ];
    const types = ['Todos','Climático','Topográfico','Hidrológico','Territorial','Exposición','Eventos'];
    const q = s.q.trim().toLowerCase();
    const list = D.filter(d => (s.type === 'Todos' || d[2] === s.type) && (s.st === 'all' || d[8] === s.st) && (!q || (d[0] + ' ' + d[1]).toLowerCase().includes(q)));
    const rows = list.map(d => ({ n: d[0], src: d[1], t: d[2], f: d[3], res: d[4], geo: d[5], tmp: d[6], upd: d[7], v: d[8], rec: d[9], bg: V[d[8]][0], fg: V[d[8]][1] }));
    return {
      rows, hasRows: rows.length > 0, noRows: rows.length === 0, q: s.q, st: s.st,
      countText: rows.length + ' de ' + D.length + ' datasets',
      chips: types.map(t => ({ label: t, sel: String(s.type === t), bg: s.type === t ? '#0B1F3A' : '#FFFFFF', fg: s.type === t ? '#FFFFFF' : '#0F1B2D', border: s.type === t ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ type: t }) })),
      stats: [{ k: 'Datasets', v: String(D.length), c: '#0F1B2D' }, { k: 'Validados', v: String(D.filter(d => d[8] === 'Validado').length), c: '#0B7A6D' }, { k: 'En revisión', v: String(D.filter(d => d[8] === 'En revisión').length), c: '#6B4F00' }, { k: 'Con errores', v: String(D.filter(d => d[8] === 'Con errores').length), c: '#A32A2A' }],
      setQ: (e) => this.setState({ q: e.target.value }),
      setSt: (e) => this.setState({ st: e.target.value }),
      reset: () => this.setState({ q: '', type: 'Todos', st: 'all' })
    };
  }
}
