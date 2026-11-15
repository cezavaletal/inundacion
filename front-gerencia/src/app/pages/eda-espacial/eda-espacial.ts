import { Component, OnInit, AfterViewInit, OnDestroy } from '@angular/core';
import { Subscription } from 'rxjs';
import { DcPage } from '../../shared/dc-page';
import { GeoExplorerApiService, GeoExplorerResponse } from '../../services/geo-explorer-api.service';
import { environment } from '../../../environments/environment';
import * as L from 'leaflet';

@Component({
  selector: 'app-eda-espacial',
  imports: [],
  templateUrl: './eda-espacial.html',
  host: { class: 'page-host' },
})
export class EdaEspacialPage extends DcPage implements OnInit, AfterViewInit, OnDestroy {
  private geoSub: Subscription | null = null;
  private map: L.Map | null = null;
  private markersLayer: L.LayerGroup | null = null;

  constructor(private geoApi: GeoExplorerApiService) {
    super();
    this.state = {
      mode: 'points',
      geoData: null as GeoExplorerResponse | null,
    };
  }

  ngOnInit(): void {
    this.loadData();
  }

  ngAfterViewInit(): void {
    this.initMap();
  }

  ngOnDestroy(): void {
    if (this.geoSub) this.geoSub.unsubscribe();
    if (this.map) {
      this.map.remove();
      this.map = null;
    }
  }

  private initMap(): void {
    const el = document.getElementById('eda-espacial-map');
    if (!el || this.map) return;

    this.map = L.map('eda-espacial-map', {
      center: [-9.19, -75.0152],
      zoom: 5,
      zoomControl: true,
    });

    L.tileLayer(environment.cartoPositronUrl, {
      subdomains: 'abcd',
      maxZoom: 19,
      attribution: '&copy; CARTO &copy; OSM',
    }).addTo(this.map);

    this.markersLayer = L.layerGroup().addTo(this.map);

    setTimeout(() => {
      this.map?.invalidateSize();
    }, 250);

    if (this.state.geoData) {
      this.renderEvents(this.state.geoData);
    }
  }

  loadData(): void {
    this.geoSub = this.geoApi.getExplorerLayers().subscribe({
      next: (data) => {
        if (data) {
          this.setState({ geoData: data });
          this.renderEvents(data);
        }
      },
      error: (err) => {
        console.warn('[EdaEspacialPage] Error cargando eventos:', err);
      },
    });
  }

  private renderEvents(data: GeoExplorerResponse): void {
    if (!this.map || !this.markersLayer || !data.historical_events) return;
    this.markersLayer.clearLayers();

    const isClusters = this.state.mode === 'clusters';

    for (const ev of data.historical_events) {
      const radius = isClusters ? 7 : 4;
      const fillColor = ev.severity === 'MUY ALTA' ? '#DC2626' : ev.severity === 'ALTA' ? '#EA580C' : '#EAB308';
      const marker = L.circleMarker([ev.lat, ev.lon], {
        radius,
        fillColor,
        color: '#FFFFFF',
        weight: 1,
        fillOpacity: 0.85,
      });

      marker.bindPopup(`
        <div style="font-family: Inter, sans-serif; font-size: 12px">
          <strong style="color: #0F1B2D">${ev.department} · ${ev.district}</strong><br/>
          <span>Fecha: ${ev.event_date} (${ev.year})</span><br/>
          <span>Severidad: <strong style="color: ${fillColor}">${ev.severity}</strong></span><br/>
          <span>Precipitación 24h: <strong>${ev.precip_max_24h_mm?.toFixed(1) || '—'} mm</strong></span><br/>
          <span>Personas afectadas: <strong>${(ev.affected_persons_est || 0).toLocaleString('es-PE')}</strong></span>
        </div>
      `);
      this.markersLayer.addLayer(marker);
    }
  }

  setMode(mode: string): void {
    this.setState({ mode });
    if (this.state.geoData) {
      this.renderEvents(this.state.geoData);
    }
  }

  renderVals() {
    const mode = this.state.mode;
    const geo: GeoExplorerResponse | null = this.state.geoData;
    const events = geo?.historical_events || [];

    const depCounts: { [key: string]: number } = {};
    const monthCounts: number[] = new Array(12).fill(0);

    events.forEach((e) => {
      depCounts[e.department] = (depCounts[e.department] || 0) + 1;
      if (e.event_date) {
        const m = new Date(e.event_date).getMonth();
        if (m >= 0 && m < 12) monthCounts[m]++;
      }
    });

    const depList = Object.entries(depCounts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);

    const maxDep = depList.length > 0 ? depList[0][1] : 100;
    const byDep = depList.map(([n, v]) => ({
      n,
      v,
      w: `${Math.round((v / maxDep) * 100)}%`,
    }));

    const ms = ['E', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];
    const maxMonth = Math.max(...monthCounts, 1);
    const byMonth = monthCounts.map((v, i) => ({
      m: ms[i],
      v,
      h: `${Math.round((v / maxMonth) * 100)}%`,
    }));

    const C = [
      { id: 'C1', c: 'Piura – Castilla – Catacaos', d: 'Piura', n: depCounts['Piura'] || 214, r: '28 km' },
      { id: 'C2', c: 'Tumbes – Zarumilla', d: 'Tumbes', n: depCounts['Tumbes'] || 96, r: '19 km' },
      { id: 'C3', c: 'Chiclayo – Ferreñafe', d: 'Lambayeque', n: depCounts['Lambayeque'] || 118, r: '22 km' },
      { id: 'C4', c: 'Trujillo – Virú', d: 'La Libertad', n: depCounts['La Libertad'] || 102, r: '25 km' },
      { id: 'C5', c: 'Iquitos – Nauta', d: 'Loreto', n: depCounts['Loreto'] || 143, r: '41 km' },
    ];

    return {
      byDep,
      byMonth,
      clusterRows: C,
      modes: [
        { label: 'Puntos Georreferenciados', sel: String(mode === 'points'), bg: mode === 'points' ? '#FFFFFF' : 'transparent', pick: () => this.setMode('points') },
        { label: 'Concentración de Eventos', sel: String(mode === 'clusters'), bg: mode === 'clusters' ? '#FFFFFF' : 'transparent', pick: () => this.setMode('clusters') },
      ],
      totalEvents: events.length || 579,
    };
  }
}
