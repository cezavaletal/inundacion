// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-mapa-nacional',
  imports: [RouterLink],
  templateUrl: './mapa-nacional.html',
  host: { class: 'page-host' },
})
export class MapaNacionalPage extends DcPage {
  constructor() { super(); this.state = { sel: 'Piura', zoom: 1, base: 'claro', tool: 'pan', minLvl: 0, layers: { sus: true, rios: true, ev: true, lim: true } }; }
  renderVals() {
    const s = this.state;
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const pal = ['#B7E1EE','#3FAE9C','#F2C94C','#EE8434','#C62E2E'];
    const soft = ['#E3F3F8','#DDF2EE','#FDF3D2','#FDE6D3','#F9DCDC'];
    const ink = ['#1E5466','#1C5D53','#6B4F00','#8A3E06','#8C1D1D'];
    const names = ['Muy bajo','Bajo','Moderado','Alto','Muy alto'];
    const lvl = (x, y) => {
      const n = ((x * 73 + y * 151) % 17) / 17; const d = x - R[y][0];
      if (y <= 6 && d <= 3) return n < 0.5 ? 4 : 3;
      if (y >= 7 && y <= 10 && d <= 2) return n < 0.4 ? 3 : 2;
      if (x >= 10 && y <= 9) return (x + y) % 5 === 0 ? 3 : (n < 0.5 ? 2 : 1);
      if (d <= 1) return n < 0.3 ? 2 : 1;
      return n < 0.6 ? 0 : 1;
    };
    const cellPx = [18, 24, 30][s.zoom];
    const cells = [];
    for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) {
      const inside = x >= R[y][0] && x <= R[y][1];
      const l = inside ? lvl(x, y) : 0;
      const shown = inside && s.layers.sus && l >= s.minLvl;
      cells.push({ bg: !inside ? 'transparent' : (shown ? pal[l] : '#D5DDE6'), op: inside ? '1' : '0' });
    }
    const step = cellPx + 1;
    const pos = (x, y) => ({ left: (x * step + cellPx / 2) + 'px', top: (y * step + cellPx / 2) + 'px' });
    const D = [
      { name: 'Tumbes', x: 1.2, y: 2.2, l: 4, high: '41 %', events: '96', pop: '78 500', dist: '13', factors: 'Precipitación máxima diaria, cercanía al río Tumbes y baja pendiente.' },
      { name: 'Piura', x: 2.5, y: 4.4, l: 4, high: '36 %', events: '214', pop: '312 000', dist: '65', factors: 'Precipitación acumulada, acumulación de flujo del río Piura y urbanización en llanura.' },
      { name: 'Lambayeque', x: 3.4, y: 6.6, l: 3, high: '29 %', events: '118', pop: '146 000', dist: '38', factors: 'Baja elevación, drenaje deficiente y uso agrícola intensivo.' },
      { name: 'La Libertad', x: 4.6, y: 8.8, l: 2, high: '17 %', events: '102', pop: '98 400', dist: '83', factors: 'Quebradas activas, pendiente media y precipitación estacional.' },
      { name: 'Loreto', x: 13.5, y: 3.6, l: 2, high: '22 %', events: '143', pop: '121 000', dist: '53', factors: 'Distancia a ríos amazónicos, TWI alto y llanuras de inundación estacional.' }
    ];
    const pick = (n) => () => this.setState({ sel: n });
    const deps = D.map(d => ({ name: d.name, level: names[d.l], soft: soft[d.l], ink: ink[d.l], sel: String(s.sel === d.name), bg: s.sel === d.name ? '#E8F0FD' : '#FFFFFF', border: s.sel === d.name ? '#1D5FD1' : '#DDE3EA', pick: pick(d.name) }));
    const labels = s.layers.lim ? D.map(d => ({ name: d.name, ...pos(d.x, d.y), pick: pick(d.name), bg: s.sel === d.name ? '#0B1F3A' : '#FFFFFF', fg: s.sel === d.name ? '#FFFFFF' : '#0F1B2D', border: s.sel === d.name ? '#0B1F3A' : '#9FB0C4' })) : [];
    const events = [[1.5,3],[2,4.8],[3,4.2],[3.6,6.2],[4.2,7.4],[5,9.2],[12,5],[14,4.4],[11,7]].map(([x, y]) => pos(x, y));
    const sel = D.find(d => d.name === s.sel);
    const L = s.layers;
    const tog = (k) => () => this.setState({ layers: { ...L, [k]: !L[k] } });
    const layers = [['sus','Susceptibilidad','DEMO'],['rios','Red hidrográfica','ANA'],['ev','Eventos históricos','DEMO'],['lim','Límites departamentales','INEI']].map(([k, label, src]) => ({ label, src, on: !!L[k], toggle: tog(k) }));
    const bases = [['claro','Claro','#E9EEF3'],['topo','Topo','#E7E2D6'],['oscuro','Oscuro','#1B2B40']].map(([id, label]) => ({ label, sel: String(s.base === id), border: s.base === id ? '2px solid #1D5FD1' : '1px solid #C9D3DF', pick: () => this.setState({ base: id }) }));
    const baseBg = { claro: '#E9EEF3', topo: '#E7E2D6', oscuro: '#1B2B40' }[s.base];
    const T = [['pan','Desplazar','M12 2v20M2 12h20M12 2l-3 3M12 2l3 3M12 22l-3-3M12 22l3-3M2 12l3-3M2 12l3 3M22 12l-3-3M22 12l-3 3','Arrastra para desplazar el mapa'],['measure','Medir distancia','M3 17L17 3l4 4L7 21zM7 13l2 2M10 10l2 2M13 7l2 2','Haz clic en dos puntos para medir'],['area','Seleccionar área','M4 4h4M12 4h4M20 4v4M20 12v4M20 20h-4M12 20H8M4 20v-4M4 12V8','Dibuja un polígono para seleccionar un área']];
    const tools = T.map(([id, label, d]) => ({ label, d, sel: String(s.tool === id), bg: s.tool === id ? '#1D5FD1' : '#FFFFFF', fg: s.tool === id ? '#FFFFFF' : '#0F1B2D', pick: () => this.setState({ tool: id }) }));
    return {
      cells, cell: cellPx + 'px', labels, deps, layers, bases, baseBg, tools,
      toolHint: T.find(t => t[0] === s.tool)[3],
      events, showEvents: L.ev, showRivers: L.rios,
      risk: names.map((name, i) => ({ name, hex: pal[i] })),
      hasSel: !!sel,
      sel: sel ? { ...sel, level: names[sel.l], soft: soft[sel.l], ink: ink[sel.l] } : {},
      clearSel: () => this.setState({ sel: null }),
      zoomIn: () => this.setState({ zoom: Math.min(2, s.zoom + 1) }),
      zoomOut: () => this.setState({ zoom: Math.max(0, s.zoom - 1) }),
      setMin: (e) => this.setState({ minLvl: Number(e.target.value) }),
      scaleKm: String([200, 150, 120][s.zoom]),
      coords: sel ? ({ Tumbes: '-3.5669°, -80.4515°', Piura: '-5.1945°, -80.6328°', Lambayeque: '-6.7011°, -79.9061°', 'La Libertad': '-8.1116°, -79.0288°', Loreto: '-3.7491°, -73.2538°' })[sel.name] : '-9.1900°, -75.0152°'
    };
  }
}
