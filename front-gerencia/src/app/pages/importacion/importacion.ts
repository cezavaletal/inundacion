// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-importacion',
  imports: [RouterLink],
  templateUrl: './importacion.html',
  host: { class: 'page-host' },
})
export class ImportacionPage extends DcPage {
  constructor() { super(); this.state = { step: 0, fmt: 'CSV', file: false, exclude: false }; }
  renderVals() {
    const s = this.state;
    const labels = ['Subir archivo', 'Validar estructura', 'Previsualizar y CRS', 'Confirmar'];
    const steps = labels.map((label, i) => {
      const done = i < s.step || s.step === 4, cur = i === s.step;
      return { label, mark: done ? '✓' : String(i + 1), w: cur ? '700' : '500', border: cur ? '#1D5FD1' : '#DDE3EA', dotBg: done ? '#0E9F8E' : (cur ? '#1D5FD1' : '#EEF1F5'), dotFg: done || cur ? '#FFFFFF' : '#4A5A70' };
    });
    const F = [['CSV', 'Tablas con coordenadas'], ['GeoJSON', 'Vectores ligeros'], ['SHP', 'Shapefile en .zip'], ['GeoTIFF', 'Raster DEM, coberturas'], ['NetCDF', 'Series climáticas']];
    const formats = F.map(([id, d]) => ({ id, d, sel: String(s.fmt === id), border: s.fmt === id ? '2px solid #1D5FD1' : '1px solid #DDE3EA', bg: s.fmt === id ? '#E8F0FD' : '#FFFFFF', pick: () => this.setState({ fmt: id }) }));
    const ok = ['✓', '#DDF2EE', '#0B7A6D'], er = ['!', '#F9DCDC', '#A32A2A'], wa = ['!', '#FDF3D2', '#6B4F00'];
    const C = [
      [ok, 'Estructura de columnas', '8 columnas reconocidas; tipos inferidos correctamente.'],
      [ok, 'Codificación y separador', 'UTF-8, separador coma.'],
      [er, 'Coordenadas fuera del límite', '31 filas con lat/lon fuera del departamento de Piura (posible inversión de ejes).'],
      [er, 'Valores no numéricos', '6 filas con texto en pob_2017.'],
      [wa, 'Duplicados', '12 filas con ubigeo repetido; se conservará la primera aparición.'],
      [ok, 'CRS', 'Coordenadas geográficas compatibles con EPSG:4326.']
    ];
    const checks = C.map(([st, t, d]) => ({ icon: st[0], bg: st[1], fg: st[2], t, d }));
    const blocked = (s.step === 0 && !s.file) || (s.step === 1 && !s.exclude);
    return {
      steps, formats, checks,
      is0: s.step === 0, is1: s.step === 1, is2: s.step === 2, is3: s.step === 3, isDone: s.step === 4, showNav: s.step < 4,
      hint: 'Formato ' + s.fmt + ' seleccionado', hasFile: s.file, exclude: s.exclude, blocked,
      nextLabel: s.step === 3 ? 'Importar dataset' : 'Continuar →',
      nextBg: blocked ? '#E3E8EF' : '#1D5FD1', nextFg: blocked ? '#5B6B80' : '#FFFFFF',
      choose: () => this.setState({ file: true }), removeFile: () => this.setState({ file: false }),
      toggleExclude: () => this.setState({ exclude: !s.exclude }),
      back: () => this.setState({ step: Math.max(0, s.step - 1) }),
      next: () => { if (!blocked) this.setState({ step: s.step + 1 }); },
      preview: [
        { u: '200101', n: 'Piura', lat: '-5.1945', lon: '-80.6328', pop: '158 495', viv: '41 220' },
        { u: '200104', n: 'Castilla', lat: '-5.2004', lon: '-80.6181', pop: '160 201', viv: '39 870' },
        { u: '200105', n: 'Catacaos', lat: '-5.2667', lon: '-80.6833', pop: '75 870', viv: '18 410' },
        { u: '200601', n: 'Sullana', lat: '-4.9039', lon: '-80.6853', pop: '162 434', viv: '40 105' },
        { u: '200401', n: 'Chulucanas', lat: '-5.0925', lon: '-80.1625', pop: '76 215', viv: '19 330' }
      ],
      summary: [{ k: 'Archivo', v: 'centros_poblados_piura.csv' }, { k: 'Formato', v: s.fmt }, { k: 'Filas a importar', v: '2 863 (37 excluidas)' }, { k: 'CRS de destino', v: 'EPSG:32717 · UTM 17S' }, { k: 'Estado inicial', v: 'En revisión' }]
    };
  }
}
