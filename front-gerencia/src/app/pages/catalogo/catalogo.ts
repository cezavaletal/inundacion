import { Component, OnInit, OnDestroy } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { DcPage } from '../../shared/dc-page';
import { DatasetsApiService, DatasetsResponse, DatasetItem } from '../../services/datasets-api.service';

@Component({
  selector: 'app-catalogo',
  imports: [RouterLink],
  templateUrl: './catalogo.html',
  host: { class: 'page-host' },
})
export class CatalogoPage extends DcPage implements OnInit, OnDestroy {
  private sub: Subscription | null = null;

  constructor(private datasetsApi: DatasetsApiService) {
    super();
    this.state = {
      q: '',
      type: 'Todos',
      st: 'all',
      datasetsData: null as DatasetsResponse | null,
    };
  }

  ngOnInit(): void {
    this.loadCatalog();
  }

  ngOnDestroy(): void {
    if (this.sub) this.sub.unsubscribe();
  }

  loadCatalog(): void {
    this.sub = this.datasetsApi.getDatasets().subscribe({
      next: (data) => {
        if (data) {
          this.setState({ datasetsData: data });
        }
      },
      error: (err) => {
        console.warn('[CatalogoPage] Error al obtener catálogo:', err);
      },
    });
  }

  renderVals() {
    const s = this.state;
    const catalogData: DatasetsResponse | null = s.datasetsData;
    const registered: DatasetItem[] = catalogData?.registered_datasets || [];

    const defaultDatasets = [
      ['Precipitación diaria PISCO', 'SENAMHI', 'Climático', 'NetCDF / GeoTIFF', '0.1° (~10 km)', 'Nacional', '1981–2026', '2026-10-31', 'Validado', '800 celdas'],
      ['Modelo digital de elevación SRTM', 'NASA / USGS', 'Topográfico', 'GeoTIFF 32-bit', '30 m', 'Nacional', '2000–2025', '2026-10-31', 'Validado', '800 celdas'],
      ['Red hidrográfica oficial', 'ANA', 'Hidrológico', 'Shapefile / GeoJSON', '1:100 000', 'Nacional', '2021–2026', '2026-10-31', 'Validado', '800 celdas'],
      ['Susceptibilidad física y geología', 'INGEMMET', 'Territorial', 'Shapefile / Vector', '1:50 000', 'Nacional', '2020–2026', '2026-10-31', 'Validado', '800 celdas'],
      ['Emergencias por inundación SINPAD', 'INDECI / CENEPRED', 'Eventos', 'CSV / Base de datos', 'Puntual', 'Nacional', '2003–2026', '2026-10-31', 'Validado', '579 eventos'],
      ['Centros poblados y demografía', 'INEI (Censo Nacional)', 'Exposición', 'CSV / GeoJSON', 'Puntual', 'Nacional', '2017–2026', '2026-10-31', 'Validado', '12 406 elem.'],
      ['Establecimientos de salud', 'MINSA (RENIPRESS)', 'Exposición', 'CSV / Tabular', 'Puntual', 'Nacional', '2026', '2026-10-31', 'Validado', '420 est.'],
      ['Locales educativos', 'MINEDU (ESCALE)', 'Exposición', 'CSV / Tabular', 'Puntual', 'Nacional', '2025–2026', '2026-10-31', 'Validado', '1 890 loc.'],
    ];

    let D: string[][];
    if (registered.length > 0) {
      D = registered.map((item) => {
        let cat = 'Territorial';
        if (item.dataset_code.includes('precip')) cat = 'Climático';
        else if (item.dataset_code.includes('dem')) cat = 'Topográfico';
        else if (item.dataset_code.includes('hidro')) cat = 'Hidrológico';
        else if (item.dataset_code.includes('historico')) cat = 'Eventos';

        return [
          item.name,
          item.source_institution,
          cat,
          item.format,
          item.spatial_resolution,
          'Nacional (10 cuencas)',
          item.temporal_coverage,
          item.updated_at.split('T')[0],
          'Validado',
          `${item.row_count} registros`,
        ];
      });
    } else {
      D = defaultDatasets;
    }

    const V: { [key: string]: [string, string] } = {
      Validado: ['#DDF2EE', '#0B7A6D'],
      'En revisión': ['#FDF3D2', '#6B4F00'],
      'Con errores': ['#F9DCDC', '#A32A2A'],
    };

    const types = ['Todos', 'Climático', 'Topográfico', 'Hidrológico', 'Territorial', 'Exposición', 'Eventos'];
    const q = s.q.trim().toLowerCase();
    const list = D.filter(
      (d) =>
        (s.type === 'Todos' || d[2] === s.type) &&
        (s.st === 'all' || d[8] === s.st) &&
        (!q || (d[0] + ' ' + d[1]).toLowerCase().includes(q))
    );

    const rows = list.map((d) => ({
      n: d[0],
      src: d[1],
      t: d[2],
      f: d[3],
      res: d[4],
      geo: d[5],
      tmp: d[6],
      upd: d[7],
      v: d[8],
      rec: d[9],
      bg: V[d[8]] ? V[d[8]][0] : '#DDF2EE',
      fg: V[d[8]] ? V[d[8]][1] : '#0B7A6D',
    }));

    return {
      rows,
      hasRows: rows.length > 0,
      noRows: rows.length === 0,
      q: s.q,
      st: s.st,
      countText: rows.length + ' de ' + D.length + ' datasets oficiales',
      chips: types.map((t) => ({
        label: t,
        sel: String(s.type === t),
        bg: s.type === t ? '#0B1F3A' : '#FFFFFF',
        fg: s.type === t ? '#FFFFFF' : '#0F1B2D',
        border: s.type === t ? '#0B1F3A' : '#C9D3DF',
        pick: () => this.setState({ type: t }),
      })),
      stats: [
        { k: 'Datasets Oficiales', v: String(D.length), c: '#0F1B2D' },
        { k: 'Validados (Calidad > 99%)', v: String(D.filter((d) => d[8] === 'Validado').length), c: '#0B7A6D' },
        { k: 'Variables Predictoras', v: '14', c: '#1D5FD1' },
        { k: 'Cuencas Calibradas', v: '10', c: '#0F1B2D' },
      ],
      setQ: (e: any) => this.setState({ q: e.target.value }),
      setSt: (e: any) => this.setState({ st: e.target.value }),
      reset: () => this.setState({ q: '', type: 'Todos', st: 'all' }),
    };
  }
}
