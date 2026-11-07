// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-procesamiento',
  imports: [RouterLink],
  templateUrl: './procesamiento.html',
  host: { class: 'page-host' },
})
export class ProcesamientoPage extends DcPage {
  constructor() { super(); this.state = { cur: 1, queued: {} }; }
  renderVals() {
    const s = this.state;
    const ST = { ok: ['Completado · DEMO', '#DDF2EE', '#0B7A6D'], err: ['Fallido', '#F9DCDC', '#A32A2A'], pend: ['Pendiente', '#EEF1F5', '#4A5A70'], q: ['En cola', '#E8F0FD', '#1D5FD1'] };
    const P = [
      ['Homogeneización de CRS', 'Reproyectar todas las capas a un sistema común.', [['CRS de destino', 'EPSG:32717 · UTM 17S'], ['Método', 'pyproj / GDAL warp'], ['Capas', '5 seleccionadas'], ['Validar', 'extensión tras reproyección']], 'Capas con CRS mixtos (4326, 32717, sin CRS).', 'Capas en EPSG:32717.', 'ok'],
      ['Remuestreo', 'Llevar los raster a una resolución común.', [['Resolución destino', '30 m'], ['Continuas', 'bilineal'], ['Categóricas', 'vecino más cercano'], ['Alineación', 'grilla del DEM']], 'DEM 30 m, PISCO 0.1°, cobertura 1:100 000.', 'Raster alineados a 30 m.', 'err'],
      ['Rasterización', 'Convertir vectores en raster alineados.', [['Capas', 'ríos, vías, cobertura'], ['Atributo', 'clase / distancia'], ['Todo-tocado', 'no'], ['Resolución', '30 m']], 'SHP y GeoJSON.', 'Raster de clases y distancias.', 'pend'],
      ['Integración de capas', 'Apilar variables en un cubo común por celda.', [['Extensión', 'Piura, Tumbes, Lambayeque'], ['Máscara', 'límite regional'], ['Formato', 'Zarr'], ['Bloques', '512 × 512']], 'Raster alineados.', 'Cubo multivariable.', 'pend'],
      ['Tratamiento de faltantes', 'Decidir cómo tratar celdas sin dato.', [['Continuas', 'interpolación IDW'], ['Umbral', 'excluir si > 20 %'], ['Categóricas', 'clase «sin dato»'], ['Registrar', 'máscara de imputación']], 'Cubo con huecos.', 'Cubo completo + máscara.', 'pend'],
      ['Normalización', 'Escalar variables cuando el algoritmo lo requiere.', [['Método', 'z-score'], ['Ajuste', 'solo con datos de entrenamiento'], ['Árboles', 'sin escalar'], ['CNN + LSTM', 'min-max']], 'Cubo completo.', 'Parámetros de escala guardados.', 'pend'],
      ['Ingeniería de características', 'Derivar variables con sentido físico.', [['TWI', 'desde DEM'], ['Acumulación de flujo', 'D8'], ['Distancia a ríos', 'euclidiana'], ['Lluvia acumulada', '1, 3, 7 días']], 'DEM, red hidrográfica, PISCO.', 'Variables derivadas versionadas.', 'pend'],
      ['Dataset final', 'Generar la tabla de modelado con etiquetas.', [['Muestreo', 'estratificado por clase'], ['Etiquetas', 'eventos INDECI'], ['Bloques espaciales', '10 km'], ['Versión', 'costa_norte_v1']], 'Cubo + etiquetas.', 'Dataset versionado para el laboratorio.', 'pend']
    ];
    const statusOf = (i) => s.queued[i] ? 'q' : P[i][5];
    const steps = P.map((p, i) => { const st = ST[statusOf(i)]; return { n: String(i + 1).padStart(2, '0'), t: p[0], st: st[0], bg: st[1], fg: st[2], sel: String(s.cur === i), border: s.cur === i ? '2px solid #1D5FD1' : '1px solid #DDE3EA', pick: () => this.setState({ cur: i }) }; });
    const p = P[s.cur]; const st = ST[statusOf(s.cur)];
    return {
      steps,
      cur: { n: String(s.cur + 1).padStart(2, '0'), t: p[0], d: p[1], cfg: p[2].map(([k, v]) => ({ k, v })), in: p[3], out: p[4], st: st[0], bg: st[1], fg: st[2], failed: statusOf(s.cur) === 'err' },
      queued: !!s.queued[s.cur],
      runLabel: P[s.cur][5] === 'err' ? 'Reintentar paso' : (P[s.cur][5] === 'ok' ? 'Volver a ejecutar' : 'Ejecutar paso'),
      run: () => this.setState({ queued: { ...s.queued, [s.cur]: true } }),
      layers: [{ n: 'dem_piura.tif', crs: 'sin CRS' }, { n: 'pisco_pr_diaria.nc', crs: 'EPSG:4326' }, { n: 'red_hidrografica.shp', crs: 'EPSG:32717' }, { n: 'cobertura_vegetal.shp', crs: 'EPSG:32717' }, { n: 'emergencias_sinpad.csv', crs: 'EPSG:4326' }],
      history: [['PRC-0112', 'Remuestreo', 'Analista', '07/11 09:31', '00:02:14', 'err'], ['PRC-0109', 'Homogeneización de CRS', 'Analista', '06/11 18:30', '00:12:40', 'ok'], ['PRC-0098', 'Actualización PISCO', 'Sistema', '02/10 06:00', '00:41:05', 'ok'], ['PRC-0080', 'Remuestreo (1 km)', 'Analista', '18/09 14:05', '00:00:52', 'err']].map(([id, pp, u, f, d, k]) => ({ id, p: pp, u, f, d, s: ST[k][0].replace(' · DEMO', ''), bg: ST[k][1], fg: ST[k][2] }))
    };
  }
}
