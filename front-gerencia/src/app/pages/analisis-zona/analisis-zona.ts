// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-analisis-zona',
  imports: [RouterLink],
  templateUrl: './analisis-zona.html',
  host: { class: 'page-host' },
})
export class AnalisisZonaPage extends DcPage {
  constructor() { super(); this.state = { xt: 'rules' }; }
  renderVals() {
    const pal = ['#B7E1EE','#3FAE9C','#F2C94C','#EE8434','#C62E2E'];
    const names = ['Muy bajo','Bajo','Moderado','Alto','Muy alto'];
    const cells = [];
    for (let y = 0; y < 12; y++) for (let x = 0; x < 18; x++) {
      const river = Math.abs(x - (3 + Math.round(Math.sin(y / 2) * 1.2))) === 0;
      const d = Math.abs(x - (3 + Math.sin(y / 2) * 1.2));
      const n = ((x * 31 + y * 17) % 11) / 11;
      let l = d < 2 ? 4 : d < 4 ? 3 : d < 7 ? (n < 0.5 ? 2 : 3) : d < 11 ? (n < 0.5 ? 1 : 2) : (n < 0.6 ? 0 : 1);
      cells.push({ bg: river ? '#1F6FA8' : pal[l] });
    }
    const rainV = [38, 62, 78, 31, 6, 1, 0, 0, 0, 1, 2, 9];
    const ms = ['E','F','M','A','M','J','J','A','S','O','N','D'];
    const rain = rainV.map((v, i) => ({ m: ms[i], v, h: Math.max(1, Math.round(v / 80 * 100)) + '%' }));
    const C = [['Distancia al río', 0.31], ['Pendiente', 0.22], ['Elevación', 0.17], ['Precipitación máx.', 0.14], ['Urbanización', 0.06], ['Cobertura vegetal', -0.08]];
    const contrib = C.map(([k, v]) => ({ k, v: (v > 0 ? '+' : '') + v.toFixed(2), pos: v > 0 ? Math.round(v / 0.35 * 100) + '%' : '0%', neg: v < 0 ? Math.round(-v / 0.35 * 100) + '%' : '0%' }));
    const xt = this.state.xt;
    return {
      cells, rain, contrib,
      risk: names.map((name, i) => ({ name, hex: pal[i] })),
      isRules: xt === 'rules', isShap: xt === 'shap',
      xtabs: [['rules','Índice por reglas'],['shap','Modelo IA (SHAP)']].map(([id, label]) => ({ label, sel: String(xt === id), bg: xt === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ xt: id }) })),
      exposed: [
        { k: 'Población', v: '41 200' }, { k: 'Viviendas', v: '9 850' }, { k: 'Centros educativos', v: '27' },
        { k: 'Establecimientos de salud', v: '6' }, { k: 'Vías (km)', v: '58.4' }, { k: 'Puentes', v: '3' }
      ],
      factors: [
        { k: 'Información territorial', v: '662 km²', d: 'Superficie del distrito · población censada INEI 2017', src: 'INEI · DEMO' },
        { k: 'Elevación media', v: '34 m s.n.m.', d: 'Llanura aluvial, 70 % bajo 50 m', src: 'DEM SRTM 30 m · DEMO' },
        { k: 'Pendiente media', v: '1.8°', d: 'Terreno casi plano: drena lento', src: 'Derivado del DEM · DEMO' },
        { k: 'Red hidrográfica', v: '0.6 km', d: 'Distancia media al río Piura en zona urbana', src: 'ANA · DEMO' },
        { k: 'Precipitación máx. diaria', v: '112 mm', d: 'Percentil 99 de la serie 2000–2025', src: 'PISCO SENAMHI · DEMO' },
        { k: 'Uso del suelo', v: '46 % urbano', d: '31 % agrícola · 23 % matorral seco', src: 'MINAM · DEMO' }
      ],
      history: [
        { f: '2017-03', d: 'Desborde del río Piura (El Niño costero)', s: 'Muy alta', bg: '#F9DCDC', fg: '#8C1D1D', a: '18.6 km²', src: 'INDECI · DEMO' },
        { f: '2023-03', d: 'Lluvias intensas, anegamiento urbano', s: 'Alta', bg: '#FDE6D3', fg: '#8A3E06', a: '6.2 km²', src: 'INDECI · DEMO' },
        { f: '2019-02', d: 'Activación de quebradas', s: 'Moderada', bg: '#FDF3D2', fg: '#6B4F00', a: '1.4 km²', src: 'INDECI · DEMO' }
      ]
    };
  }
}
