import { Component, OnInit, AfterViewInit, OnDestroy } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { DcPage } from '../../shared/dc-page';
import { GeoExplorerApiService, GeoExplorerResponse, GeoCell } from '../../services/geo-explorer-api.service';
import { environment } from '../../../environments/environment';
import * as L from 'leaflet';

@Component({
  selector: 'app-mapa-nacional',
  imports: [RouterLink],
  templateUrl: './mapa-nacional.html',
  host: { class: 'page-host' },
})
export class MapaNacionalPage extends DcPage implements OnInit, AfterViewInit, OnDestroy {
  private geoSub: Subscription | null = null;
  private map: L.Map | null = null;
  private baseTiles: { [key: string]: L.TileLayer } = {};
  private susceptibilityGroup: L.LayerGroup | null = null;
  private riversGroup: L.LayerGroup | null = null;
  private eventsGroup: L.LayerGroup | null = null;

  constructor(private geoApi: GeoExplorerApiService) {
    super();
    this.state = {
      sel: 'Piura',
      selectedCell: null as GeoCell | null,
      selectedDeptData: null as any,
      zoom: 1,
      base: 'claro',
      tool: 'pan',
      minLvl: 0,
      searchQuery: '',
      layers: { sus: true, rios: true, ev: true, lim: true },
      geoData: null as GeoExplorerResponse | null,
      coordsDisplay: '-9.1900°, -75.0152°',
      scaleKm: '150',
    };
  }

  ngOnInit(): void {
    this.loadGeoData();
  }

  ngAfterViewInit(): void {
    this.initLeaflet();
  }

  ngOnDestroy(): void {
    if (this.geoSub) this.geoSub.unsubscribe();
    if (this.map) {
      this.map.remove();
      this.map = null;
    }
  }

  private initLeaflet(): void {
    const el = document.getElementById('mapa-nacional-leaflet');
    if (!el || this.map) return;

    // Centrado en el Perú
    this.map = L.map('mapa-nacional-leaflet', {
      center: [-9.19, -75.0152],
      zoom: 6,
      zoomControl: false, // Usaremos los controles personalizados del panel
    });

    // Basemaps con API Key CARTO
    this.baseTiles['claro'] = L.tileLayer(environment.cartoPositronUrl, {
      subdomains: 'abcd',
      maxZoom: 19,
      attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://openstreetmap.org">OSM</a>',
    });

    this.baseTiles['oscuro'] = L.tileLayer(environment.cartoDarkUrl, {
      subdomains: 'abcd',
      maxZoom: 19,
      attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://openstreetmap.org">OSM</a>',
    });

    this.baseTiles['topo'] = L.tileLayer(environment.esriSatelliteUrl, {
      maxZoom: 18,
      attribution: '&copy; Esri World Imagery',
    });

    // Añadir el mapa base inicial
    this.baseTiles['claro'].addTo(this.map);

    // Grupos de capas
    this.susceptibilityGroup = L.layerGroup().addTo(this.map);
    this.riversGroup = L.layerGroup().addTo(this.map);
    this.eventsGroup = L.layerGroup().addTo(this.map);

    // Evento de movimiento del cursor para coordenadas
    this.map.on('mousemove', (e: L.LeafletMouseEvent) => {
      const lat = e.latlng.lat.toFixed(4);
      const lng = e.latlng.lng.toFixed(4);
      this.setState({ coordsDisplay: `${lat}°, ${lng}°` });
    });

    setTimeout(() => {
      this.map?.invalidateSize();
    }, 250);

    if (this.state.geoData) {
      this.updateMapLayers(this.state.geoData);
    }
  }

  loadGeoData(): void {
    this.geoSub = this.geoApi.getExplorerLayers().subscribe({
      next: (data) => {
        if (data) {
          this.setState({ geoData: data });
          if (this.map) {
            this.updateMapLayers(data);
          }
          this.selectDepartment(this.state.sel || 'Piura');
        }
      },
      error: (err) => {
        console.warn('[MapaNacionalPage] Error al cargar capas geoespaciales:', err);
      },
    });
  }

  private updateMapLayers(data: GeoExplorerResponse): void {
    if (!this.map) return;

    // 1. Capa de Susceptibilidad
    if (this.susceptibilityGroup) {
      this.susceptibilityGroup.clearLayers();
      if (this.state.layers.sus && data.cells) {
        const minLvl = Number(this.state.minLvl) || 0;
        const filtered = data.cells.filter((c) => c.susceptibility_level >= minLvl);

        for (const cell of filtered) {
          const marker = L.circleMarker([cell.center_lat, cell.center_lon], {
            radius: cell.susceptibility_level >= 4 ? 7 : 5,
            fillColor: cell.color_hex,
            color: '#FFFFFF',
            weight: 1,
            fillOpacity: 0.85,
          });

          const popupContent = `
            <div style="font-family: Inter, sans-serif; font-size: 12px; min-width: 190px">
              <strong style="color: #0F1B2D; font-size: 13px">${cell.basin_name}</strong><br/>
              <span style="color: #5B6B80">${cell.district || cell.department} · ${cell.cell_id}</span>
              <hr style="border:0; border-top:1px solid #DDE3EA; margin: 6px 0"/>
              <div>Susceptibilidad: <strong style="color:${cell.color_hex}">${cell.level_label}</strong> (${(cell.probability * 100).toFixed(1)}%)</div>
              <div>Elevación: <strong>${Math.round(cell.elevation_m)} m s.n.m.</strong> | Pendiente: <strong>${cell.slope_deg.toFixed(1)}°</strong></div>
              <div>Población Expuesta: <strong>${(cell.exposure?.population_approx || 0).toLocaleString('es-PE')} hab.</strong></div>
            </div>
          `;
          marker.bindPopup(popupContent);

          marker.on('click', () => {
            this.setState({ selectedCell: cell });
          });

          this.susceptibilityGroup.addLayer(marker);
        }
      }
    }

    // 2. Capa de Red Hidrográfica ANA
    if (this.riversGroup) {
      this.riversGroup.clearLayers();
      if (this.state.layers.rios && data.river_lines) {
        for (const r of data.river_lines) {
          if (r.geometry && r.geometry.coordinates) {
            const latlngs = r.geometry.coordinates.map(([lon, lat]) => [lat, lon] as [number, number]);
            const polyline = L.polyline(latlngs, {
              color: '#1F6FA8',
              weight: 3,
              opacity: 0.8,
            });
            polyline.bindPopup(`<strong>Red Hidrográfica ANA</strong><br/>${r.river_name}<br/>Cuenca: ${r.basin_code}`);
            this.riversGroup.addLayer(polyline);
          }
        }
      }
    }

    // 3. Capa de Eventos Históricos INDECI / SINPAD
    if (this.eventsGroup) {
      this.eventsGroup.clearLayers();
      if (this.state.layers.ev && data.historical_events) {
        for (const ev of data.historical_events) {
          const evMarker = L.circleMarker([ev.lat, ev.lon], {
            radius: 4,
            fillColor: '#0B1F3A',
            color: '#FFFFFF',
            weight: 1.5,
            fillOpacity: 0.9,
          });
          evMarker.bindPopup(`
            <div style="font-family: Inter, sans-serif; font-size: 12px">
              <strong style="color: #C62E2E">Evento Histórico INDECI</strong><br/>
              <span>${ev.department} · ${ev.district} (${ev.year})</span><br/>
              <span>Severidad: <strong>${ev.severity}</strong></span><br/>
              <span>Afectados: <strong>${(ev.affected_persons_est || 0).toLocaleString('es-PE')} personas</strong></span>
            </div>
          `);
          this.eventsGroup.addLayer(evMarker);
        }
      }
    }
  }

  switchBaseMap(baseId: string): void {
    if (!this.map) return;
    Object.keys(this.baseTiles).forEach((k) => {
      if (this.map?.hasLayer(this.baseTiles[k])) {
        this.map.removeLayer(this.baseTiles[k]);
      }
    });

    if (this.baseTiles[baseId]) {
      this.baseTiles[baseId].addTo(this.map);
    }
    this.setState({ base: baseId });
  }

  toggleLayer(k: string): void {
    const layers = { ...this.state.layers, [k]: !this.state.layers[k] };
    this.setState({ layers });
    if (this.state.geoData) {
      this.updateMapLayers(this.state.geoData);
    }
  }

  selectDepartment(deptName: string): void {
    const geo = this.state.geoData;
    let deptInfo = null;

    if (geo?.cells) {
      const deptCells = geo.cells.filter((c: GeoCell) => c.department.toLowerCase() === deptName.toLowerCase());
      if (deptCells.length > 0) {
        const highCount = deptCells.filter((c: GeoCell) => c.susceptibility_level >= 4).length;
        const totalPop = deptCells.reduce((sum: number, c: GeoCell) => sum + (c.exposure?.population_approx || 0), 0);
        const totalDwellings = deptCells.reduce((sum: number, c: GeoCell) => sum + (c.exposure?.dwellings_count || 0), 0);
        const centerLat = deptCells.reduce((sum: number, c: GeoCell) => sum + c.center_lat, 0) / deptCells.length;
        const centerLon = deptCells.reduce((sum: number, c: GeoCell) => sum + c.center_lon, 0) / deptCells.length;

        deptInfo = {
          name: deptName,
          level: highCount > deptCells.length * 0.4 ? 'Muy alto' : highCount > 0 ? 'Alto' : 'Moderado',
          high: `${Math.round((highCount / deptCells.length) * 100)} %`,
          events: String(geo.historical_events?.filter((e: any) => e.department.toLowerCase() === deptName.toLowerCase()).length || 0),
          pop: totalPop.toLocaleString('es-PE'),
          dist: String(deptCells.length),
          factors: 'Precipitación acumulada extrema, baja pendiente en llanuras y proximidad a red fluvial principal.',
          centerLat,
          centerLon,
        };

        if (this.map) {
          this.map.flyTo([centerLat, centerLon], 8, { duration: 1.2 });
        }
      }
    }

    if (!deptInfo) {
      // Coordenadas departamentales por defecto
      const defaultCoords: { [key: string]: [number, number] } = {
        Piura: [-5.1945, -80.6328],
        Tumbes: [-3.5669, -80.4515],
        Lambayeque: [-6.7011, -79.9061],
        'La Libertad': [-8.1116, -79.0288],
        Loreto: [-3.7491, -73.2538],
        Lima: [-11.98, -76.85],
        Arequipa: [-16.40, -71.53],
      };
      if (defaultCoords[deptName] && this.map) {
        this.map.flyTo(defaultCoords[deptName], 8, { duration: 1.2 });
      }
      deptInfo = {
        name: deptName,
        level: 'Alto',
        high: '32 %',
        events: '142',
        pop: '210,000',
        dist: '24',
        factors: 'Factores topohidrológicos condicionados por la cuenca activa.',
      };
    }

    this.setState({ sel: deptName, selectedDeptData: deptInfo });
  }

  renderVals() {
    const s = this.state;
    const pal = ['#16A34A', '#84CC16', '#EAB308', '#EA580C', '#DC2626'];
    const soft = ['#DCFCE7', '#ECFCCB', '#FEF9C3', '#FFEDD5', '#FEE2E2'];
    const ink = ['#15803D', '#4D7C0F', '#A16207', '#C2410C', '#B91C1C'];
    const names = ['Muy bajo', 'Bajo', 'Moderado', 'Alto', 'Muy alto'];

    const geo: GeoExplorerResponse | null = s.geoData;
    const deptsList = geo?.filters_catalog?.departments || ['Piura', 'Tumbes', 'Lambayeque', 'La Libertad', 'Lima', 'Arequipa', 'Loreto'];

    const deps = deptsList.map((dName: string) => {
      const isSel = s.sel === dName;
      return {
        name: dName,
        level: dName === 'Piura' || dName === 'Tumbes' ? 'Muy alto' : 'Alto',
        soft: dName === 'Piura' ? soft[4] : soft[3],
        ink: dName === 'Piura' ? ink[4] : ink[3],
        sel: String(isSel),
        bg: isSel ? '#E8F0FD' : '#FFFFFF',
        border: isSel ? '#1D5FD1' : '#DDE3EA',
        pick: () => this.selectDepartment(dName),
      };
    });

    const L_state = s.layers;
    const layers = [
      { label: 'Susceptibilidad CENEPRED', src: 'CENEPRED / IA', on: !!L_state.sus, toggle: () => this.toggleLayer('sus') },
      { label: 'Red hidrográfica', src: 'ANA', on: !!L_state.rios, toggle: () => this.toggleLayer('rios') },
      { label: 'Eventos históricos', src: 'INDECI / SINPAD', on: !!L_state.ev, toggle: () => this.toggleLayer('ev') },
    ];

    const bases = [
      { label: 'Claro', id: 'claro', border: s.base === 'claro' ? '2px solid #1D5FD1' : '1px solid #C9D3DF', pick: () => this.switchBaseMap('claro') },
      { label: 'Oscuro', id: 'oscuro', border: s.base === 'oscuro' ? '2px solid #1D5FD1' : '1px solid #C9D3DF', pick: () => this.switchBaseMap('oscuro') },
      { label: 'Satelital', id: 'topo', border: s.base === 'topo' ? '2px solid #1D5FD1' : '1px solid #C9D3DF', pick: () => this.switchBaseMap('topo') },
    ];

    const sel = s.selectedDeptData;

    return {
      deps,
      layers,
      bases,
      baseBg: s.base === 'oscuro' ? '#1B2B40' : '#E9EEF3',
      risk: names.map((name, i) => ({ name, hex: pal[i] })),
      hasSel: !!sel,
      sel,
      selectedCell: s.selectedCell,
      clearSel: () => this.setState({ sel: null, selectedCell: null }),
      zoomIn: () => this.map?.zoomIn(),
      zoomOut: () => this.map?.zoomOut(),
      setMin: (e: any) => {
        this.setState({ minLvl: Number(e.target.value) });
        if (s.geoData) this.updateMapLayers(s.geoData);
      },
      scaleKm: s.scaleKm,
      coords: s.coordsDisplay,
      cartoApiKeyStatus: `CARTO Key: ${environment.cartoApiKey.slice(0, 8)}... (Activa)`,
    };
  }
}
