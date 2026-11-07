// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-dashboard',
  imports: [RouterLink],
  templateUrl: './dashboard.html',
  host: { class: 'page-host' },
})
export class DashboardPage extends DcPage {
  constructor() { super(); this.state = { tab: 'year' }; }
  renderVals() {
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const pal = ['#B7E1EE','#3FAE9C','#F2C94C','#EE8434','#C62E2E'];
    const lvl = (x, y) => {
      const n = ((x * 73 + y * 151) % 17) / 17; const d = x - R[y][0];
      if (y <= 6 && d <= 3) return n < 0.5 ? 4 : 3;
      if (y >= 7 && y <= 10 && d <= 2) return n < 0.4 ? 3 : 2;
      if (x >= 10 && y <= 9) return (x + y) % 5 === 0 ? 3 : (n < 0.5 ? 2 : 1);
      if (d <= 1) return n < 0.3 ? 2 : 1;
      return n < 0.6 ? 0 : 1;
    };
    const cells = [];
    for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) cells.push({ bg: (x >= R[y][0] && x <= R[y][1]) ? pal[lvl(x, y)] : 'transparent' });
    const names = ['Muy bajo','Bajo','Moderado','Alto','Muy alto'];
    const risk = names.map((name, i) => ({ name, hex: pal[i] }));
    const sv = [520, 410, 210, 92, 48]; const tot = sv.reduce((a, b) => a + b, 0);
    const surface = sv.map((v, i) => ({ name: names[i], hex: pal[i], value: v, pct: Math.round(v / tot * 100) + '%', w: Math.round(v / 520 * 100) + '%' })).reverse();

    const byYear = [['2015',38],['2016',44],['2017',121],['2018',52],['2019',61],['2020',35],['2021',48],['2022',57],['2023',96],['2024',63],['2025',58]];
    const byDep = [['Piura',214],['Tumbes',96],['Lambayeque',118],['La Libertad',102],['Loreto',143]];
    const isYear = this.state.tab === 'year';
    const src = isYear ? byYear : byDep; const max = isYear ? 140 : 240;
    const bars = src.map(([label, v]) => ({ label, short: label, v, h: Math.round(v / max * 100) + '%', color: '#1D5FD1' }));
    const tabs = [['year','Por año'],['dep','Por departamento']].map(([id, label]) => ({ label, sel: String(this.state.tab === id), bg: this.state.tab === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ tab: id }) }));

    return {
      cells, risk, surface, bars, tabs,
      yMax: String(max), yMid: String(max / 2),
      chartScope: isYear ? '2015–2025 · 5 departamentos' : 'acumulado 2015–2025',
      interp: isYear ? 'Interpretación: los picos coinciden con años de lluvias extraordinarias en la costa norte; la tendencia debe leerse junto con la calidad del registro histórico.' : 'Interpretación: Piura y Loreto concentran más eventos; la cifra depende de la densidad de registro de cada región.',
      kpis: [
        { label: 'Eventos históricos', value: '673', sub: '2015–2025 · 5 departamentos', demo: true, size: '28px', color: '#0F1B2D' },
        { label: 'Zonas analizadas', value: '1 874', sub: 'distritos', demo: true, size: '28px', color: '#0F1B2D' },
        { label: 'Elementos expuestos', value: '12 406', sub: 'viviendas, salud, educación, vías', demo: true, size: '28px', color: '#0F1B2D' },
        { label: 'Predicciones realizadas', value: '0', sub: 'requiere un modelo publicado', demo: false, size: '28px', color: '#0F1B2D' },
        { label: 'Última actualización de datasets', value: '05 nov 2026', sub: 'Precipitación diaria · DEMO', demo: true, size: '18px', color: '#0F1B2D' },
        { label: 'Modelo activo', value: 'Ninguno', sub: 'pendiente de entrenamiento real', demo: false, size: '18px', color: '#8A5A00' }
      ],
      alerts: [
        { t: 'Error de procesamiento', d: 'Remuestreo de DEM Piura detenido: CRS incompatible.', time: 'Hace 12 min', bg: '#FFF6F6', dot: '#C62E2E' },
        { t: 'Dataset actualizado', d: 'Precipitación diaria agregó registros de octubre.', time: 'Hace 2 h', bg: '#F6F8FB', dot: '#4BA3E3' },
        { t: 'Validación pendiente', d: 'Centros poblados: 3 columnas sin coordenadas.', time: 'Ayer', bg: '#FFF9EC', dot: '#B8860B' },
        { t: 'Sin modelo activo', d: 'Publica un modelo para habilitar predicciones.', time: 'Sistema', bg: '#F6F8FB', dot: '#5B6B80' }
      ],
      activity: [
        { u: 'Investigador/a', a: 'Creó experimento', res: 'EXP-0001 · borrador', f: 'Hoy 09:42' },
        { u: 'Analista', a: 'Importó dataset', res: 'red_hidrografica.shp', f: 'Hoy 08:15' },
        { u: 'Analista', a: 'Ejecutó procesamiento', res: 'PRC-0112 · fallido', f: 'Ayer 17:03' },
        { u: 'Administrador/a', a: 'Asignó rol', res: 'usuario → Investigador', f: 'Ayer 11:20' }
      ]
    };
  }
}
