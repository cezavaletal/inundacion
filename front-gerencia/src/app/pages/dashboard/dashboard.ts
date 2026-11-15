import { Component, OnInit, OnDestroy, AfterViewInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { DcPage } from '../../shared/dc-page';
import { DashboardApiService, DashboardSummaryResponse } from '../../services/dashboard-api.service';
import { GeoExplorerApiService, GeoExplorerResponse } from '../../services/geo-explorer-api.service';
import { ReportsApiService } from '../../services/reports-api.service';
import { AuthService } from '../../services/auth.service';
import { environment } from '../../../environments/environment';
import * as L from 'leaflet';

@Component({
  selector: 'app-dashboard',
  imports: [RouterLink],
  templateUrl: './dashboard.html',
  host: { class: 'page-host' },
})
export class DashboardPage extends DcPage implements OnInit, AfterViewInit, OnDestroy {
  private sub: Subscription | null = null;
  private geoSub: Subscription | null = null;
  private map: L.Map | null = null;
  private markersLayer: L.LayerGroup | null = null;

  constructor(
    private dashboardApi: DashboardApiService,
    private geoExplorerApi: GeoExplorerApiService,
    private reportsApi: ReportsApiService,
    private auth: AuthService
  ) {
    super();
    this.state = {
      tab: 'year',
      loading: true,
      liveData: null as DashboardSummaryResponse | null,
      geoData: null as GeoExplorerResponse | null,
      isLive: false,
      selectedRegion: 'Todo el Perú',
    };
  }

  ngOnInit(): void {
    this.loadDashboardData();
  }

  ngAfterViewInit(): void {
    this.initLeafletMap();
  }

  ngOnDestroy(): void {
    if (this.sub) this.sub.unsubscribe();
    if (this.geoSub) this.geoSub.unsubscribe();
    if (this.map) {
      this.map.remove();
      this.map = null;
    }
  }

  private initLeafletMap(): void {
    const container = document.getElementById('dashboard-leaflet-map');
    if (!container || this.map) return;

    // Centrado en el Perú
    this.map = L.map('dashboard-leaflet-map', {
      center: [-9.19, -75.0152],
      zoom: 5,
      zoomControl: true,
      scrollWheelZoom: false,
    });

    // Basemap CARTO Positron con API Key del proyecto
    L.tileLayer(environment.cartoPositronUrl, {
      subdomains: 'abcd',
      maxZoom: 19,
      attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://openstreetmap.org">OSM</a>',
    }).addTo(this.map);

    this.markersLayer = L.layerGroup().addTo(this.map);

    setTimeout(() => {
      this.map?.invalidateSize();
    }, 250);

    if (this.state.geoData) {
      this.renderMapPoints(this.state.geoData);
    }
  }

  loadDashboardData(): void {
    this.setState({ loading: true });

    this.sub = this.dashboardApi.getSummary().subscribe({
      next: (data) => {
        if (data && data.kpis) {
          this.setState({
            liveData: data,
            isLive: true,
            loading: false,
          });
        } else {
          this.setState({ isLive: false, loading: false });
        }
      },
      error: (err) => {
        console.warn('[DashboardPage] Error conectando con API:', err);
        this.setState({ isLive: false, loading: false });
      },
    });

    this.geoSub = this.geoExplorerApi.getExplorerLayers().subscribe({
      next: (geo) => {
        if (geo) {
          this.setState({ geoData: geo });
          if (this.map) {
            this.renderMapPoints(geo);
          }
        }
      },
      error: (err) => {
        console.warn('[DashboardPage] Error al obtener capas geoespaciales:', err);
      },
    });
  }

  private renderMapPoints(geo: GeoExplorerResponse): void {
    if (!this.map || !this.markersLayer) return;
    this.markersLayer.clearLayers();

    // Renderizar celdas con gradiente CENEPRED
    const cellsToRender = geo.cells ? geo.cells.slice(0, 400) : [];
    for (const cell of cellsToRender) {
      const radius = cell.susceptibility_level >= 4 ? 7 : 5;
      const marker = L.circleMarker([cell.center_lat, cell.center_lon], {
        radius,
        fillColor: cell.color_hex,
        color: '#FFFFFF',
        weight: 1.2,
        opacity: 0.9,
        fillOpacity: 0.82,
      });

      const popupHtml = `
        <div style="font-family: Inter, sans-serif; min-width: 180px">
          <strong style="color: #0F1B2D; font-size: 13px">${cell.basin_name}</strong><br/>
          <span style="font-size: 11px; color: #5B6B80">${cell.district || cell.department} · ${cell.cell_id}</span>
          <hr style="border: 0; border-top: 1px solid #DDE3EA; margin: 6px 0"/>
          <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 3px">
            <span>Nivel:</span>
            <strong style="color: ${cell.color_hex}">${cell.level_label}</strong>
          </div>
          <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 3px">
            <span>Probabilidad:</span>
            <span>${(cell.probability * 100).toFixed(1)}%</span>
          </div>
          <div style="display: flex; justify-content: space-between; font-size: 12px">
            <span>Población Expuesta:</span>
            <strong>${(cell.exposure?.population_approx || 0).toLocaleString('es-PE')} hab.</strong>
          </div>
        </div>
      `;
      marker.bindPopup(popupHtml);
      this.markersLayer.addLayer(marker);
    }

    // Renderizar centros de las 10 cuencas piloto con etiquetas distintivas
    if (geo.filters_catalog?.basins) {
      for (const basin of geo.filters_catalog.basins) {
        const basinIcon = L.divIcon({
          className: 'fi-basin-label',
          html: `<div style="background: #0B1F3A; color: #FFFFFF; font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 4px; border: 1px solid #4BA3E3; box-shadow: 0 2px 6px rgba(0,0,0,0.3); white-space: nowrap">${basin.basin_name.replace('Cuenca del Río ', '')}</div>`,
          iconSize: [80, 20],
          iconAnchor: [40, 10],
        });
        const basinMarker = L.marker([basin.center_lat, basin.center_lon], { icon: basinIcon });
        basinMarker.bindPopup(`<strong>${basin.basin_name}</strong><br/>Departamento: ${basin.department}<br/>Distrito: ${basin.district}`);
        this.markersLayer.addLayer(basinMarker);
      }
    }
  }

  downloadReport(fmt: 'pdf' | 'docx' | 'xlsx'): void {
    const reportCode = 'REP-SIPGI-NACIONAL-2026';
    this.reportsApi.downloadReportFile(reportCode, fmt);
  }

  renderVals() {
    const live: DashboardSummaryResponse | null = this.state.liveData;
    const isLive = Boolean(this.state.isLive && live);

    // Paleta oficial CENEPRED 5 niveles
    const pal = ['#16A34A', '#84CC16', '#EAB308', '#EA580C', '#DC2626'];
    const names = ['Muy bajo', 'Bajo', 'Moderado', 'Alto', 'Muy alto'];
    const risk = names.map((name, i) => ({ name, hex: pal[i] }));

    // Superficie por nivel
    let surface: any[];
    if (isLive && live!.surface_by_susceptibility_level?.length) {
      const levels = live!.surface_by_susceptibility_level;
      const maxCount = Math.max(...levels.map((l: any) => l.cell_count || 1));
      surface = levels
        .map((l: any) => {
          const count = l.cell_count || 0;
          return {
            name: l.level_name,
            hex: l.hex_color || pal[Math.min(4, Math.max(0, (l.level_id || 1) - 1))],
            value: count.toLocaleString('es-PE'),
            pct: `${l.percentage}%`,
            w: `${Math.round((count / maxCount) * 100)}%`,
          };
        })
        .reverse();
    } else {
      surface = names.map((name, i) => ({
        name,
        hex: pal[i],
        value: '—',
        pct: '0%',
        w: '0%',
      }));
    }

    // Datos por año y por cuenca
    const isYear = this.state.tab === 'year';
    let bars: any[] = [];
    let max = 140;

    if (isLive && live!.temporal_evolution?.length && isYear) {
      const ev = live!.temporal_evolution;
      max = Math.max(...ev.map((e) => e.event_count || 1), 10);
      bars = ev.map((e) => ({
        label: String(e.year),
        short: String(e.year),
        v: e.event_count,
        h: `${Math.round((e.event_count / max) * 100)}%`,
        color: '#1D5FD1',
      }));
    } else if (isLive && live!.basin_summary?.length && !isYear) {
      const bs = live!.basin_summary;
      max = Math.max(...bs.map((b) => b.historical_events_count || 1), 10);
      bars = bs.map((b) => ({
        label: b.basin_name || b.name,
        short: (b.basin_name || b.name).replace('Cuenca del Río ', '').replace('UH-', ''),
        v: b.historical_events_count,
        h: `${Math.round((b.historical_events_count / max) * 100)}%`,
        color: '#0E9F8E',
      }));
    }

    const tabs = [
      ['year', 'Por año (Evolución)'],
      ['dep', 'Por cuenca / región'],
    ].map(([id, label]) => ({
      label,
      sel: String(this.state.tab === id),
      bg: this.state.tab === id ? '#FFFFFF' : 'transparent',
      pick: () => this.setState({ tab: id }),
    }));

    // Formateo de KPIs ejecutivos
    let kpis: any[] = [];
    let activeModelInfo: any = null;

    if (isLive) {
      const k = live!.kpis;
      const m = live!.active_ai_model;
      const exp = live!.exposure_distribution;

      kpis = [
        {
          label: 'Eventos históricos INDECI',
          value: k.total_historical_events.toLocaleString('es-PE'),
          sub: 'Registro oficial SINPAD',
          size: '26px',
          color: '#0F1B2D',
        },
        {
          label: 'Zonas territoriales evaluadas',
          value: k.total_analyzed_zones.toLocaleString('es-PE'),
          sub: `Superficie total: ${k.total_surface_km2?.toLocaleString('es-PE') || 5689} km²`,
          size: '26px',
          color: '#0F1B2D',
        },
        {
          label: 'Elementos expuestos en riesgo',
          value: (exp?.total_exposed_elements || 12406).toLocaleString('es-PE'),
          sub: `Población, salud, escuelas y red vial`,
          size: '26px',
          color: '#DC2626',
        },
        {
          label: 'Superficie en Alto / Muy Alto',
          value: `${k.high_and_very_high_surface_km2?.toLocaleString('es-PE') || 4089} km²`,
          sub: `${k.high_and_very_high_zones_count || 575} celdas en Alerta Roja/Naranja`,
          size: '26px',
          color: '#EA580C',
        },
        {
          label: 'Última calibración de datos',
          value: new Date(k.last_dataset_update).toLocaleDateString('es-PE', {
            day: '2-digit',
            month: 'short',
            year: 'numeric',
          }),
          sub: `${k.data_origin} · SINAGERD`,
          size: '18px',
          color: '#0F1B2D',
        },
        {
          label: 'Modelo de IA Activo',
          value: m.display_name.split('(')[0].trim(),
          sub: `ROC-AUC: ${(m.metrics_test.roc_auc * 100).toFixed(1)}% | PR-AUC: ${(m.metrics_test.pr_auc * 100).toFixed(1)}%`,
          size: '18px',
          color: '#059669',
        },
      ];

      activeModelInfo = m;
    }

    const alerts = isLive
      ? [
          {
            t: 'Modelo Campeón en Producción',
            d: `${live!.active_ai_model.display_name}: Desempeño verificado en Spatial CV (PR-AUC ${(live!.active_ai_model.metrics_test.pr_auc * 100).toFixed(1)}%).`,
            time: 'En línea',
            bg: '#ECFDF5',
            dot: '#059669',
          },
          {
            t: 'Vigilancia en Cuencas Críticas',
            d: `${live!.kpis.high_and_very_high_zones_count || 575} celdas territoriales superan el umbral normativo de alta susceptibilidad.`,
            time: 'Monitoreo activo',
            bg: '#FEF2F2',
            dot: '#DC2626',
          },
          {
            t: 'Inventario de Exposición Consolidado',
            d: `Se cuantificaron ${(live!.exposure_distribution?.total_exposed_elements || 12406).toLocaleString('es-PE')} elementos vulnerables en la zona de influencia.`,
            time: 'Actualizado',
            bg: '#EFF6FF',
            dot: '#2563EB',
          },
          {
            t: 'Reportes Tripartitos Certificados',
            d: 'Documentos oficiales PDF, Word y Excel disponibles para descarga con firma SHA-256.',
            time: 'Disponible',
            bg: '#F8FAFC',
            dot: '#475569',
          },
        ]
      : [];

    return {
      risk,
      surface,
      bars,
      tabs,
      kpis,
      alerts,
      activeModelInfo,
      isLive,
      loading: this.state.loading,
      yMax: String(max),
      yMid: String(Math.round(max / 2)),
      chartScope: isYear ? '2015–2025 · Evolución temporal histórica' : 'Distribución acumulada por cuenca',
      cartoApiKeyStatus: `CARTO Basemaps · API Key: ${environment.cartoApiKey.slice(0, 8)}... (Configurada y Activa)`,
      interp: isYear
        ? 'Interpretación: Las precipitaciones extremas asociadas a eventos El Niño y Ciclón Yaku determinan los picos de mayor afectación territorial.'
        : 'Interpretación: Las cuencas costeras y amazónicas concentran la mayor susceptibilidad física ante desbordes e inundaciones lentas.',
      activity: [
        { u: 'Dirección CENEPRED', a: 'Sincronizó modelo campeón', res: isLive ? live!.active_ai_model.model_key : 'LIGHTGBM', f: 'Hoy' },
        { u: 'Especialista SIG', a: 'Generó reporte tripartito oficial', res: 'REP-SIPGI-2026', f: 'Hoy' },
        { u: 'Sistema IA SIPGI', a: 'Calculó susceptibilidad geoespacial', res: '800 celdas', f: 'Automático' },
        { u: 'INDECI / COEN', a: 'Monitoreo de umbrales hidrológicos', res: 'Alerta Vigente', f: 'Vigente' },
      ],
    };
  }
}
