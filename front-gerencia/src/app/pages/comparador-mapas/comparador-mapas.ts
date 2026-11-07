// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-comparador-mapas',
  imports: [RouterLink],
  templateUrl: './comparador-mapas.html',
  host: { class: 'page-host' },
})
export class ComparadorMapasPage extends DcPage {
  constructor() { super(); this.state = { mode: 'layers', view: 'side', left: 'sus', right: 'precip', split: 10, sync: true }; }
  renderVals() {
    const s = this.state;
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const nz = (x, y) => ((x * 73 + y * 151) % 17) / 17;
    const sus = (x, y) => { const n = nz(x, y), d = x - R[y][0];
      if (y <= 6 && d <= 3) return n < 0.5 ? 4 : 3; if (y >= 7 && y <= 10 && d <= 2) return n < 0.4 ? 3 : 2;
      if (x >= 10 && y <= 9) return (x + y) % 5 === 0 ? 3 : (n < 0.5 ? 2 : 1); if (d <= 1) return n < 0.3 ? 2 : 1; return n < 0.6 ? 0 : 1; };
    const L = {
      sus: { label: 'Susceptibilidad', unit: 'Nivel', pal: ['#B7E1EE','#3FAE9C','#F2C94C','#EE8434','#C62E2E'], t: ['Muy bajo','Bajo','Moderado','Alto','Muy alto'], f: sus, src: 'Índice por reglas' },
      precip: { label: 'Precipitación anual', unit: 'mm/año', pal: ['#EAF3FB','#BBD8F0','#7FB4E0','#3D86C6','#1A4F8A'], t: ['<100','100–500','500–1000','1000–2000','>2000'], f: (x, y) => { const d = x - R[y][0]; if (x >= 10 && y <= 12) return nz(x, y) < 0.5 ? 4 : 3; if (d <= 1) return y <= 5 ? 1 : 0; return y > 12 ? 1 : 2; }, src: 'PISCO · SENAMHI' },
      elev: { label: 'Elevación', unit: 'm s.n.m.', pal: ['#E8F0E0','#BFD8A6','#D9C38E','#B08B5A','#7A5A3A'], t: ['<200','200–1000','1000–2500','2500–4000','>4000'], f: (x, y) => { const d = x - R[y][0]; if (d <= 1) return 0; if (x >= 11 && y <= 12) return nz(x, y) < 0.7 ? 0 : 1; if (d <= 3) return 2; return nz(x, y) < 0.5 ? 4 : 3; }, src: 'DEM SRTM 30 m' },
      hist: { label: 'Inundaciones históricas', unit: 'Eventos', pal: ['#E6EBF1','#E6EBF1','#9FB0C4','#3D5A80','#0B1F3A'], t: ['0','0','1–2','3–5','>5'], f: (x, y) => { const l = sus(x, y); return l >= 4 && nz(x, y) < 0.4 ? 4 : l >= 3 ? 3 : l >= 2 && nz(x, y) < 0.3 ? 2 : 0; }, src: 'INDECI' },
      expo: { label: 'Exposición', unit: 'Hab/km²', pal: ['#F1ECFA','#D3C6F0','#A891DE','#7A5BC4','#4E3394'], t: ['<5','5–50','50–200','200–1000','>1000'], f: (x, y) => { const d = x - R[y][0]; if (d <= 1) return nz(x, y) < 0.4 ? 4 : 3; if (x >= 10) return nz(x, y) < 0.15 ? 2 : 0; return 1; }, src: 'INEI 2017' }
    };
    const grid = (f, pal, shift) => { const out = []; for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) { const inside = x >= R[y][0] && x <= R[y][1]; if (!inside) { out.push('transparent'); continue; } let l = f(x, y); if (shift && l >= 2 && nz(x, y) < 0.55) l = Math.min(4, l + 1); out.push(pal[l]); } return out; };
    const legend = (k) => L[k].pal.map((c, i) => ({ c, t: L[k].t[i] })).filter((v, i, a) => i === 0 || a[i - 1].t !== v.t);
    const mode = s.mode;
    let panes, diffs, diffTitle, diffInterp, swipeL, swipeR, fl, fr, shiftR = false, palL, palR;
    if (mode === 'scen') {
      const k = 'sus'; palL = palR = L.sus.pal; fl = fr = L.sus.f; shiftR = true;
      panes = [
        { title: 'Escenario de referencia', sub: 'Precipitación observada 2000–2025', cells: grid(L.sus.f, L.sus.pal, false), unit: L.sus.unit, legend: legend(k) },
        { title: 'Precipitación +20 % · SIMULACIÓN', sub: 'Escenario hipotético, no oficial', cells: grid(L.sus.f, L.sus.pal, true), unit: L.sus.unit, legend: legend(k) }
      ];
      swipeL = 'Referencia'; swipeR = 'Precipitación +20 %';
      diffTitle = 'Diferencias entre escenarios';
      diffs = [{ k: 'Área Alto + Muy alto', v: '+18 %', s: 'respecto a la referencia' }, { k: 'Distritos que suben de nivel', v: '214', s: 'de 1 874 analizados' }, { k: 'Población adicional expuesta', v: '+96 000', s: 'en celdas Alto o Muy alto' }, { k: 'Departamento más sensible', v: 'Piura', s: 'mayor variación relativa' }];
      diffInterp = 'Interpretación: el aumento de lluvia amplía sobre todo las zonas ya moderadas de la costa norte. Es una simulación de sensibilidad, no un pronóstico.';
    } else {
      const a = L[s.left], b = L[s.right]; fl = a.f; fr = b.f; palL = a.pal; palR = b.pal;
      panes = [
        { title: a.label, sub: 'Fuente: ' + a.src, cells: grid(a.f, a.pal, false), unit: a.unit, legend: legend(s.left) },
        { title: b.label, sub: 'Fuente: ' + b.src, cells: grid(b.f, b.pal, false), unit: b.unit, legend: legend(s.right) }
      ];
      swipeL = a.label; swipeR = b.label;
      diffTitle = 'Relación entre ' + a.label.toLowerCase() + ' y ' + b.label.toLowerCase();
      diffs = [{ k: 'Celdas comparadas', v: '1 284 000', s: 'grilla de 1 km' }, { k: 'Correlación espacial (Spearman)', v: '0.42', s: 'entre ambas capas' }, { k: 'Coincidencia en extremos', v: '61 %', s: 'celdas en el quintil superior de ambas' }, { k: 'Mayor discrepancia', v: 'Loreto', s: 'lluvia alta, exposición baja' }];
      diffInterp = 'Interpretación: la relación entre capas orienta la selección de variables; una correlación moderada indica información complementaria, no redundante.';
    }
    const swipeCells = []; const gl = grid(fl, palL, false), gr = grid(fr, palR, shiftR);
    for (let i = 0; i < gl.length; i++) swipeCells.push((i % 20) < s.split ? gl[i] : gr[i]);
    const keys = ['sus','precip','elev','hist','expo'];
    const opts = (cur) => keys.map(id => ({ id, label: L[id].label, sel: cur === id }));
    return {
      modes: [['layers','Capas'],['scen','Escenarios'],['models','Modelos']].map(([id, label]) => ({ label, sel: String(mode === id), bg: mode === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ mode: id }) })),
      views: [['side','Lado a lado'],['swipe','Cortina']].map(([id, label]) => ({ label, sel: String(s.view === id), bg: s.view === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ view: id }) })),
      isLayers: mode === 'layers', isScen: mode === 'scen', isModels: mode === 'models', showMaps: mode !== 'models',
      isSide: s.view === 'side', isSwipe: s.view === 'swipe',
      panes, diffs, diffTitle, diffInterp, swipeCells, swipeL, swipeR, split: s.split,
      left: s.left, right: s.right,
      setLeft: (e) => this.setState({ left: e.target.value }), setRight: (e) => this.setState({ right: e.target.value }),
      setSplit: (e) => this.setState({ split: Number(e.target.value) }),
      sync: s.sync, toggleSync: () => this.setState({ sync: !s.sync })
    };
  }
}
