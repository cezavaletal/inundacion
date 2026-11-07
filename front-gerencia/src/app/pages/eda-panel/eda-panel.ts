// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-eda-panel',
  imports: [RouterLink],
  templateUrl: './eda-panel.html',
  host: { class: 'page-host' },
})
export class EdaPanelPage extends DcPage {
  constructor() { super(); this.state = { v: 'elev' }; }
  renderVals() {
    const V = {
      elev: { n: 'Elevación', u: 'm s.n.m.', min: '0', max: '600', neg: [20, 28, 35, 42, 50, 58, 62, 66, 70, 72, 74, 76], pos: [100, 82, 56, 30, 16, 8, 4, 2, 1, 1, 0, 0], i: 'Interpretación: las celdas inundadas se concentran bajo los 100 m; la elevación separa bien las clases, pero se correlaciona con la pendiente.' },
      pend: { n: 'Pendiente', u: 'grados', min: '0', max: '30', neg: [30, 40, 50, 58, 64, 70, 72, 70, 66, 60, 54, 48], pos: [100, 74, 40, 18, 8, 4, 2, 1, 0, 0, 0, 0], i: 'Interpretación: casi todos los eventos ocurren con pendiente menor a 3°; terrenos planos acumulan agua.' },
      dist: { n: 'Distancia a ríos', u: 'km', min: '0', max: '12', neg: [18, 26, 34, 44, 52, 60, 66, 70, 74, 76, 78, 80], pos: [100, 70, 44, 26, 14, 8, 5, 3, 2, 1, 1, 0], i: 'Interpretación: la probabilidad de inundación cae rápido con la distancia al cauce; es la variable más discriminante en el EDA.' },
      pmax: { n: 'Precipitación máx. diaria', u: 'mm', min: '0', max: '180', neg: [100, 80, 58, 40, 26, 16, 10, 6, 4, 2, 1, 1], pos: [30, 42, 56, 64, 70, 66, 58, 46, 34, 22, 14, 8], i: 'Interpretación: las celdas inundadas presentan lluvias extremas más altas, aunque con solapamiento: la lluvia sola no explica el evento.' }
    };
    const c = V[this.state.v];
    return {
      v: this.state.v, curVar: c.n, unit: c.u, xMin: c.min, xMax: c.max, interp: c.i,
      bins: c.neg.map((n, i) => ({ neg: n + '%', pos: c.pos[i] + '%' })),
      setV: (e) => this.setState({ v: e.target.value }),
      kpis: [{ k: 'Muestras', v: '120 000', s: 'celdas de 30 m · DEMO' }, { k: 'Variables', v: '18', s: '4 grupos + objetivo' }, { k: 'Clase positiva', v: '6.2 %', s: 'inundado = 1' }, { k: 'Periodo', v: '2000–2025', s: 'eventos y lluvia' }, { k: 'Región', v: '3 dptos.', s: 'Piura, Tumbes, Lambayeque' }],
      stats: [
        ['Elevación', 'Topográfica', 'm', '214.6', '62.0', '381.2', '0.0', '3 120.0', '0.0 %'],
        ['Pendiente', 'Topográfica', '°', '6.8', '2.1', '9.4', '0.0', '61.3', '0.0 %'],
        ['TWI', 'Hidrológica', '—', '7.9', '7.4', '2.6', '1.2', '22.8', '0.1 %'],
        ['Distancia a ríos', 'Hidrológica', 'km', '4.3', '2.8', '4.6', '0.0', '38.5', '0.0 %'],
        ['Precip. acumulada anual', 'Climática', 'mm', '412.0', '286.0', '398.5', '8.0', '3 210.0', '1.8 %'],
        ['Precip. máx. diaria', 'Climática', 'mm', '41.6', '33.0', '29.8', '0.0', '187.0', '1.8 %'],
        ['Densidad poblacional', 'Territorial', 'hab/km²', '96.3', '12.0', '412.7', '0.0', '18 400', '0.0 %'],
        ['Cobertura vegetal', 'Territorial', 'clase', '—', '—', '—', '—', '—', '2.1 %']
      ].map(([n, g, u, mean, med, sd, min, max, na]) => ({ n, g, u, mean, med, sd, min, max, na })),
      links: [['14', 'Análisis climático', 'Lluvia acumulada, máxima, intensidad y estacionalidad.', 'EDAClimatico.dc.html'], ['15', 'Topográfico e hidrológico', 'Elevación, pendiente, TWI, flujo y drenaje.', 'EDATopoHidro.dc.html'], ['16', 'Análisis territorial', 'Uso del suelo, población e infraestructura.', 'EDATerritorial.dc.html'], ['17', 'Correlaciones', 'Matriz, dispersión, boxplots y multicolinealidad.', 'EDACorrelaciones.dc.html'], ['18', 'Distribución espacial', 'Puntos, clusters y concentración de eventos.', 'EDAEspacial.dc.html']].map(([n, t, d, href]) => ({ n, t, d, href }))
    };
  }
}
