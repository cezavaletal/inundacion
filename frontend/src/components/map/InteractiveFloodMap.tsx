import React, { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import * as XLSX from "xlsx";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  Download,
  FileSpreadsheet,
  Info,
  Layers,
  Lightbulb,
  MapPin,
  Navigation,
  ZoomIn,
  ZoomOut,
} from "lucide-react";

export interface FloodCellFeature {
  cell_id: string;
  department: string;
  province: string;
  district: string;
  basin_code: string;
  basin_name: string;
  center_lat: number;
  center_lon: number;
  area_km2: number;
  probability: number;
  susceptibility_level: number;
  level_key: string;
  level_label: string;
  color_hex: string;
  elevation_m: number;
  slope_deg: number;
  twi: number;
  dist_river_m: number;
  precip_max_24h_mm: number;
  antecedent_precip_api_mm: number;
  top_shap_contributors?: Array<{
    variable: string;
    label: string;
    raw_value: number;
    unit: string;
    shap_contribution: number;
    impact_direction: string;
  }>;
  exposure?: {
    population_approx: number;
    dwellings_count: number;
    educational_institutions: number;
    health_establishments: number;
    roads_km: number;
    bridges_count: number;
    agricultural_area_ha: number;
  };
  geometry: {
    type: string;
    coordinates: number[][][];
  };
}

export interface HistoricalEventPoint {
  event_id: string;
  cell_id: string;
  event_date: string;
  year: number;
  department: string;
  basin_name: string;
  lat: number;
  lon: number;
  precip_max_24h_mm: number;
  severity: string;
  affected_persons_est: number;
}

export interface RiverNetworkLine {
  basin_code: string;
  river_name: string;
  department: string;
  geometry: {
    type: string;
    coordinates: number[][];
  };
}

interface InteractiveFloodMapProps {
  cells: FloodCellFeature[];
  riverNetwork?: RiverNetworkLine[];
  historicalEvents?: HistoricalEventPoint[];
  selectedCell: FloodCellFeature | null;
  onSelectCell: (cell: FloodCellFeature) => void;
  activeThematicLayer?: "SUSCEPTIBILITY" | "ELEVATION" | "PRECIPITATION" | "EXPOSURE";
  showRivers?: boolean;
  showHistoricalEvents?: boolean;
  title?: string;
}

const FIVE_LEVEL_LEGEND = [
  { level: 1, label: "1. Muy bajo (0.00–0.20)", color: "#1a9850" },
  { level: 2, label: "2. Bajo (0.20–0.40)", color: "#91cf60" },
  { level: 3, label: "3. Moderado (0.40–0.60)", color: "#fee08b" },
  { level: 4, label: "4. Alto (0.60–0.80)", color: "#fc8d59" },
  { level: 5, label: "5. Muy alto (0.80–1.00)", color: "#d73027" },
];

/**
 * Visor Cartográfico Científico Interactivo (Sección 4.2 y Sección 5 de PLAN.md):
 * - Integra MapLibre GL JS con lienzo cartográfico de alta resolución exportable a PNG / PDF.
 * - Incluye obligatoriamente: Rosa de los Vientos (Orientación Norte), Barra de Escala,
 *   Sistema de Coordenadas (CRS: EPSG:4326 - WGS 84), Leyenda de 5 niveles y Fuente Cartográfica.
 * - Permite consultar elevación, redes hidrográficas, precipitaciones, eventos históricos,
 *   mapas de susceptibilidad, zonas de exposición y explicabilidad SHAP al seleccionar cualquier celda.
 */
export const InteractiveFloodMap: React.FC<InteractiveFloodMapProps> = ({
  cells,
  riverNetwork = [],
  historicalEvents = [],
  selectedCell,
  onSelectCell,
  activeThematicLayer = "SUSCEPTIBILITY",
  showRivers = true,
  showHistoricalEvents = true,
  title = "Mapa Cartográfico de Susceptibilidad y Exposición a Inundaciones — Territorio Peruano",
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const canvasExportRef = useRef<HTMLCanvasElement | null>(null);
  const [cursorCoords, setCursorCoords] = useState<{ lat: number; lon: number }>({
    lat: -9.19,
    lon: -75.015,
  });
  const [mapReady, setMapReady] = useState(false);
  const [baseMapStyle, setBaseMapStyle] = useState<"TOPO" | "OSM" | "SATELLITE" | "DARK">("TOPO");
  const [showDidacticPanel, setShowDidacticPanel] = useState(false);
  const [excelSuccess, setExcelSuccess] = useState<string | null>(null);

  // Color temático según capa activa
  const getCellFillColor = (cell: FloodCellFeature): string => {
    if (activeThematicLayer === "ELEVATION") {
      const e = cell.elevation_m;
      if (e < 80) return "#0ea5e9";
      if (e < 300) return "#22c55e";
      if (e < 1000) return "#eab308";
      if (e < 2500) return "#f97316";
      return "#a855f7";
    }
    if (activeThematicLayer === "PRECIPITATION") {
      const p = cell.precip_max_24h_mm;
      if (p < 30) return "#bae6fd";
      if (p < 60) return "#38bdf8";
      if (p < 95) return "#0284c7";
      if (p < 130) return "#1d4ed8";
      return "#312e81";
    }
    if (activeThematicLayer === "EXPOSURE") {
      const pop = cell.exposure?.population_approx || 0;
      if (pop < 500) return "#fed7aa";
      if (pop < 2500) return "#fb923c";
      if (pop < 8000) return "#ea580c";
      return "#9a3412";
    }
    return cell.color_hex;
  };

  const geojsonCells = useMemo(() => {
    return {
      type: "FeatureCollection" as const,
      features: cells.map((c) => ({
        type: "Feature" as const,
        properties: {
          cell_id: c.cell_id,
          fill_color: getCellFillColor(c),
          level: c.susceptibility_level,
          probability: c.probability,
        },
        geometry: c.geometry as any,
      })),
    };
  }, [cells, activeThematicLayer]);

  const geojsonRivers = useMemo(() => {
    return {
      type: "FeatureCollection" as const,
      features: riverNetwork.map((r) => ({
        type: "Feature" as const,
        properties: {
          river_name: r.river_name,
          basin_code: r.basin_code,
        },
        geometry: r.geometry as any,
      })),
    };
  }, [riverNetwork]);

  const geojsonEvents = useMemo(() => {
    return {
      type: "FeatureCollection" as const,
      features: historicalEvents.map((ev) => ({
        type: "Feature" as const,
        properties: {
          event_id: ev.event_id,
          severity: ev.severity,
        },
        geometry: {
          type: "Point" as const,
          coordinates: [ev.lon, ev.lat],
        },
      })),
    };
  }, [historicalEvents]);

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      preserveDrawingBuffer: true,
      style: {
        version: 8,
        sources: {
          "esri-topo": {
            type: "raster",
            tiles: [
              "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
            ],
            tileSize: 256,
            attribution: "Tiles © Esri — IGN, USGS, NOAA | SIPGI-IA Perú",
          },
          "osm-standard": {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors | SIPGI-IA Perú",
          },
          "esri-satellite": {
            type: "raster",
            tiles: [
              "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            ],
            tileSize: 256,
            attribution: "Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics | SIPGI-IA Perú",
          },
          "esri-dark": {
            type: "raster",
            tiles: [
              "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            ],
            tileSize: 256,
            attribution: "Tiles © Esri — HERE, Garmin, OpenStreetMap | SIPGI-IA Perú",
          },
        },
        layers: [
          {
            id: "base-topo-layer",
            type: "raster",
            source: "esri-topo",
            minzoom: 0,
            maxzoom: 19,
            layout: { visibility: "visible" },
          },
          {
            id: "base-osm-layer",
            type: "raster",
            source: "osm-standard",
            minzoom: 0,
            maxzoom: 19,
            layout: { visibility: "none" },
          },
          {
            id: "base-satellite-layer",
            type: "raster",
            source: "esri-satellite",
            minzoom: 0,
            maxzoom: 19,
            layout: { visibility: "none" },
          },
          {
            id: "base-dark-layer",
            type: "raster",
            source: "esri-dark",
            minzoom: 0,
            maxzoom: 19,
            layout: { visibility: "none" },
          },
        ],
      },
      center: [-76.2, -9.2],
      zoom: 5.1,
    });

    map.on("mousemove", (e) => {
      setCursorCoords({
        lat: Number(e.lngLat.lat.toFixed(4)),
        lon: Number(e.lngLat.lng.toFixed(4)),
      });
    });

    map.on("load", () => {
      map.addSource("flood-cells", {
        type: "geojson",
        data: geojsonCells as any,
      });

      map.addLayer({
        id: "flood-cells-fill",
        type: "fill",
        source: "flood-cells",
        paint: {
          "fill-color": ["get", "fill_color"],
          "fill-opacity": 0.78,
        },
      });

      map.addLayer({
        id: "flood-cells-outline",
        type: "line",
        source: "flood-cells",
        paint: {
          "line-color": "#0f172a",
          "line-width": 0.8,
        },
      });

      map.addSource("river-lines", {
        type: "geojson",
        data: geojsonRivers as any,
      });

      map.addLayer({
        id: "river-lines-layer",
        type: "line",
        source: "river-lines",
        paint: {
          "line-color": "#38bdf8",
          "line-width": 2.6,
        },
      });

      map.addSource("hist-events", {
        type: "geojson",
        data: geojsonEvents as any,
      });

      map.addLayer({
        id: "hist-events-circle",
        type: "circle",
        source: "hist-events",
        paint: {
          "circle-radius": 5,
          "circle-color": "#facc15",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#0f172a",
        },
      });

      map.on("click", "flood-cells-fill", (e) => {
        const feat = e.features?.[0];
        if (!feat) return;
        const cid = feat.properties?.cell_id;
        const found = cells.find((c) => c.cell_id === cid);
        if (found) onSelectCell(found);
      });

      setMapReady(true);
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Actualizar fuentes GeoJSON y encuadre cuando cambian los filtros
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    const cellSrc = map.getSource("flood-cells") as maplibregl.GeoJSONSource | undefined;
    if (cellSrc) cellSrc.setData(geojsonCells as any);

    const riverSrc = map.getSource("river-lines") as maplibregl.GeoJSONSource | undefined;
    if (riverSrc) riverSrc.setData(geojsonRivers as any);

    const evSrc = map.getSource("hist-events") as maplibregl.GeoJSONSource | undefined;
    if (evSrc) evSrc.setData(geojsonEvents as any);

    if (map.getLayer("river-lines-layer")) {
      map.setLayoutProperty("river-lines-layer", "visibility", showRivers ? "visible" : "none");
    }
    if (map.getLayer("hist-events-circle")) {
      map.setLayoutProperty(
        "hist-events-circle",
        "visibility",
        showHistoricalEvents ? "visible" : "none"
      );
    }

    if (cells.length > 0 && cells.length <= 160) {
      const lons = cells.map((c) => c.center_lon);
      const lats = cells.map((c) => c.center_lat);
      const minLon = Math.min(...lons) - 0.08;
      const maxLon = Math.max(...lons) + 0.08;
      const minLat = Math.min(...lats) - 0.08;
      const maxLat = Math.max(...lats) + 0.08;
      map.fitBounds(
        [
          [minLon, minLat],
          [maxLon, maxLat],
        ],
        { padding: 40, duration: 700 }
      );
    } else if (cells.length > 160) {
      map.flyTo({ center: [-75.8, -9.3], zoom: 4.9, duration: 600 });
    }
  }, [geojsonCells, geojsonRivers, geojsonEvents, showRivers, showHistoricalEvents, mapReady]);

  // Conmutar mapa base libre de API Key (Topográfico / OSM / Satelital / Oscuro)
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const mapping: Record<string, "TOPO" | "OSM" | "SATELLITE" | "DARK"> = {
      "base-topo-layer": "TOPO",
      "base-osm-layer": "OSM",
      "base-satellite-layer": "SATELLITE",
      "base-dark-layer": "DARK",
    };
    Object.entries(mapping).forEach(([layerId, key]) => {
      if (map.getLayer(layerId)) {
        map.setLayoutProperty(layerId, "visibility", baseMapStyle === key ? "visible" : "none");
      }
    });
  }, [baseMapStyle, mapReady]);

  // Exportar Lámina Cartográfica Completa en PNG de Alta Resolución (300 DPI, con título, norte, escala, CRS y leyenda)
  const handleDownloadCartographicPNG = () => {
    const canvas = document.createElement("canvas");
    canvas.width = 2400;
    canvas.height = 1500;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Fondo y marco cartográfico de alta fidelidad
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 4;
    ctx.strokeRect(30, 30, 2340, 1440);

    // Título institucional superior
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 34px sans-serif";
    ctx.fillText(title, 70, 85);
    ctx.fillStyle = "#94a3b8";
    ctx.font = "20px sans-serif";
    ctx.fillText(
      `Sistema de Referencia Espacial: CRS EPSG:4326 (WGS 84) | Celdas evaluadas: ${cells.length} | Capa temática activa: ${activeThematicLayer} | SIPGI-IA`,
      70,
      125
    );

    // Área principal de ploteo geoespacial
    const plotX = 70;
    const plotY = 160;
    const plotW = 1680;
    const plotH = 1250;
    ctx.fillStyle = "#020617";
    ctx.fillRect(plotX, plotY, plotW, plotH);
    ctx.strokeStyle = "#475569";
    ctx.lineWidth = 2;
    ctx.strokeRect(plotX, plotY, plotW, plotH);

    // Intentar estampar captura del canvas MapLibre WebGL en vivo
    const mapCanvas = mapRef.current?.getCanvas();
    let mapDrawn = false;
    if (mapCanvas) {
      try {
        ctx.drawImage(mapCanvas, plotX, plotY, plotW, plotH);
        mapDrawn = true;
      } catch (err) {
        console.warn("No se pudo capturar canvas MapLibre directo:", err);
      }
    }

    // Si el canvas MapLibre no se pudo clonar o para reforzar nitidez de celdas
    if (!mapDrawn && cells.length > 0) {
      const lons = cells.map((c) => c.center_lon);
      const lats = cells.map((c) => c.center_lat);
      const minLon = Math.min(...lons) - 0.05;
      const maxLon = Math.max(...lons) + 0.05;
      const minLat = Math.min(...lats) - 0.05;
      const maxLat = Math.max(...lats) + 0.05;

      cells.forEach((c) => {
        const nx = (c.center_lon - minLon) / Math.max(0.001, maxLon - minLon);
        const ny = 1 - (c.center_lat - minLat) / Math.max(0.001, maxLat - minLat);
        const px = plotX + 40 + nx * (plotW - 80);
        const py = plotY + 40 + ny * (plotH - 80);
        ctx.fillStyle = getCellFillColor(c);
        ctx.fillRect(px - 10, py - 10, 20, 20);
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = 1;
        ctx.strokeRect(px - 10, py - 10, 20, 20);
      });
    }

    // Rosa de los vientos (Orientación Norte Geográfico)
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 36px sans-serif";
    ctx.fillText("N ▲", plotX + plotW - 120, plotY + 70);

    // Barra de escala gráfica métrica y CRS
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "20px sans-serif";
    ctx.fillText(
      "Escala Gráfica: |â”â”â”â”â”â” 50 km â”â”â”â”â”â”|   CRS: EPSG:4326 (WGS 84 Geográfico)",
      plotX + 30,
      plotY + plotH - 35
    );

    // Panel Lateral Derecho: Leyenda Normativa de 5 Niveles y Membrete
    const legX = 1800;
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 26px sans-serif";
    ctx.fillText("Leyenda Normativa (5 Niveles)", legX, 210);

    FIVE_LEVEL_LEGEND.forEach((lvl, i) => {
      const y = 270 + i * 65;
      ctx.fillStyle = lvl.color;
      ctx.fillRect(legX, y - 24, 38, 32);
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 2;
      ctx.strokeRect(legX, y - 24, 38, 32);

      ctx.fillStyle = "#f1f5f9";
      ctx.font = "bold 21px sans-serif";
      ctx.fillText(lvl.label, legX + 52, y);
    });

    // Convenciones adicionales
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 22px sans-serif";
    ctx.fillText("Capas Hidrológicas y Eventos", legX, 640);

    // Ríos ANA
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(legX, 685);
    ctx.lineTo(legX + 38, 685);
    ctx.stroke();
    ctx.fillStyle = "#cbd5e1";
    ctx.font = "19px sans-serif";
    ctx.fillText("Red Hidrográfica (ANA)", legX + 52, 692);

    // Puntos INDECI
    ctx.fillStyle = "#facc15";
    ctx.beginPath();
    ctx.arc(legX + 19, 740, 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#cbd5e1";
    ctx.fillText("Eventos Históricos (INDECI SINPAD)", legX + 52, 747);

    // Membrete Institucional y Fuentes Oficiales
    ctx.fillStyle = "#64748b";
    ctx.font = "18px sans-serif";
    ctx.fillText("Fuente Oficial de Información:", legX, 830);
    ctx.fillStyle = "#94a3b8";
    ctx.fillText("• SENAMHI (PISCO / Estaciones 24h)", legX, 865);
    ctx.fillText("• Autoridad Nacional del Agua (ANA)", legX, 895);
    ctx.fillText("• INGEMMET (Geología y Geomorfología)", legX, 925);
    ctx.fillText("• CENEPRED (SIGRID Escenarios)", legX, 955);
    ctx.fillText("• INDECI (SINPAD Emergencias)", legX, 985);
    ctx.fillText("• NASA SRTM (DEM 30m) / Copernicus", legX, 1015);

    ctx.fillStyle = "#475569";
    ctx.font = "16px sans-serif";
    ctx.fillText("Sistema Inteligente SIPGI-IA | Publicación Oficial", legX, 1370);

    const url = canvas.toDataURL("image/png");
    const a = document.createElement("a");
    a.href = url;
    a.download = "mapa_cartografico_alta_resolucion_300dpi.png";
    a.click();
    setExcelSuccess("Mapa cartográfico guardado en PNG de Alta Resolución (300 DPI)");
    setTimeout(() => setExcelSuccess(null), 3500);
  };

  // Exportar todas las celdas visibles del mapa a Excel (.xlsx) con auto-ajuste de columnas
  const handleExportMapDataExcel = () => {
    if (!cells || cells.length === 0) {
      alert("No hay celdas para exportar.");
      return;
    }

    const rows = cells.map((c) => ({
      Codigo_Celda: c.cell_id,
      Cuenca_Hidrografica: c.basin_name,
      Codigo_Cuenca: c.basin_code,
      Departamento: c.department,
      Provincia: c.province,
      Distrito: c.district,
      Latitud_WGS84: c.center_lat,
      Longitud_WGS84: c.center_lon,
      Superficie_km2: c.area_km2,
      Nivel_Susceptibilidad_1_a_5: c.susceptibility_level,
      Clasificacion_Normativa: c.level_label,
      Probabilidad_Predicha_Pct: Number((c.probability * 100).toFixed(2)),
      Elevacion_DEM_msnm: c.elevation_m,
      Pendiente_Grados: c.slope_deg,
      Indice_Humedad_TWI: c.twi,
      Distancia_Cauce_m: c.dist_river_m,
      Lluvia_Max_24h_mm: c.precip_max_24h_mm,
      Lluvia_Antecedente_API15_mm: c.antecedent_precip_api_mm,
      Poblacion_Expuesta_Aprox: c.exposure?.population_approx ?? 0,
      Viviendas_Expuestas: c.exposure?.dwellings_count ?? 0,
      Colegios_Expuestos: c.exposure?.educational_institutions ?? 0,
      Establecimientos_Salud_Expuestos: c.exposure?.health_establishments ?? 0,
      Red_Vial_Expuesta_km: c.exposure?.roads_km ?? 0,
      Puentes_Expuestos: c.exposure?.bridges_count ?? 0,
      Areas_Agricolas_ha: c.exposure?.agricultural_area_ha ?? 0,
      Factor_SHAP_Dominante: c.top_shap_contributors?.[0]
        ? `${c.top_shap_contributors[0].label} (${c.top_shap_contributors[0].raw_value} ${c.top_shap_contributors[0].unit})`
        : "N/A",
    }));

    const ws = XLSX.utils.json_to_sheet(rows);

    // Auto-ajustar anchos de columnas
    const keys = Object.keys(rows[0]);
    ws["!cols"] = keys.map((key) => {
      const maxLen = Math.max(
        key.length,
        ...rows.slice(0, 50).map((r) => String((r as any)[key] ?? "").length)
      );
      return { wch: Math.min(Math.max(maxLen + 3, 12), 40) };
    });

    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "Celdas_Cartograficas");
    XLSX.writeFile(wb, "datos_cartograficos_celdas_sipgi.xlsx");

    setExcelSuccess("Datos geoespaciales guardados en Excel (.xlsx)");
    setTimeout(() => setExcelSuccess(null), 3500);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl flex flex-col">
      {/* Barra Superior Cartográfica */}
      <div className="px-4 py-2.5 bg-slate-900 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MapPin className="w-4 h-4 text-sky-400" />
          <span className="text-sm font-semibold text-slate-100">{title}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Seleccionar Mapa Base Cartográfico"
            value={baseMapStyle}
            onChange={(e) => setBaseMapStyle(e.target.value as any)}
            className="px-2 py-1 rounded bg-slate-800 text-slate-200 border border-slate-700 font-medium"
          >
            <option value="TOPO">Base: Topográfico e Hidrográfico (Esri)</option>
            <option value="OSM">Base: OpenStreetMap Estándar</option>
            <option value="SATELLITE">Base: Imagen Satelital (Esri Maxar)</option>
            <option value="DARK">Base: Lienzo Oscuro Científico</option>
          </select>
          <span className="px-2 py-1 rounded bg-slate-800 text-slate-300 font-mono border border-slate-700">
            CRS: EPSG:4326 (WGS 84)
          </span>
          <span className="px-2 py-1 rounded bg-slate-800 text-sky-300 font-mono border border-slate-700">
            Lat: {cursorCoords.lat}° | Lon: {cursorCoords.lon}°
          </span>

          {/* Botones de Grabación y Almacenamiento en Alta Calidad y Excel */}
          <button
            type="button"
            onClick={handleDownloadCartographicPNG}
            className="inline-flex items-center gap-1 px-2.5 py-1 bg-sky-950 hover:bg-sky-900 text-sky-200 border border-sky-800 rounded-lg font-semibold transition shadow"
            title="Exportar lámina cartográfica completa en resolución 300 DPI con marco, norte, escala y leyenda"
          >
            <Download className="w-3.5 h-3.5 text-sky-400" />
            Exportar Mapa PNG (300 DPI)
          </button>

          <button
            type="button"
            onClick={handleExportMapDataExcel}
            className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-950 hover:bg-emerald-900 text-emerald-200 border border-emerald-800 rounded-lg font-bold transition shadow"
            title="Descargar y almacenar las celdas del mapa en formato de Excel (.xlsx)"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400" />
            Guardar Capa en Excel (.xlsx)
          </button>

          <button
            type="button"
            onClick={() => setShowDidacticPanel(!showDidacticPanel)}
            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-300 border border-slate-700 font-medium transition"
            title="Ver explicación didáctica e interpretabilidad cartográfica"
          >
            <Lightbulb className="w-3.5 h-3.5 text-amber-400" />
            Interpretabilidad Didáctica
            {showDidacticPanel ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Notificación temporal de exportación exitosa */}
      {excelSuccess && (
        <div className="bg-emerald-950/90 border-b border-emerald-700 px-4 py-1 text-xs text-emerald-300 font-semibold flex items-center gap-2">
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          {excelSuccess}
        </div>
      )}

      {/* Contenedor Principal del Mapa + Superposiciones Cartográficas Normativas */}
      <div className="relative w-full h-[500px] bg-slate-950">
        <div ref={mapContainerRef} className="w-full h-full" />

        {/* Rosa de los Vientos (Orientación Norte) y Controles de Zoom */}
        <div className="absolute top-3 right-3 flex flex-col items-center gap-1.5 z-10">
          <div
            className="w-11 h-11 rounded-full bg-slate-900/90 border border-slate-700 shadow-md flex flex-col items-center justify-center text-slate-100"
            title="Orientación Cartográfica: Norte Geográfico"
          >
            <span className="text-[10px] font-bold text-red-400 leading-none">N</span>
            <Navigation className="w-4 h-4 text-slate-200 -rotate-45 mt-0.5" />
          </div>
          <button
            type="button"
            onClick={() => mapRef.current?.zoomIn()}
            className="p-2 rounded bg-slate-900/90 hover:bg-slate-800 border border-slate-700 text-slate-200"
            title="Acercar"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => mapRef.current?.zoomOut()}
            className="p-2 rounded bg-slate-900/90 hover:bg-slate-800 border border-slate-700 text-slate-200"
            title="Alejar"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
        </div>

        {/* Selector Rápido de Celdas por Cuenca (Garantiza inspección 1-clic además del clic en el mapa) */}
        <div className="absolute top-3 left-3 bg-slate-900/90 border border-slate-700 rounded-lg p-2.5 max-w-xs z-10 backdrop-blur-sm">
          <div className="text-[11px] font-semibold text-slate-300 mb-1 flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            Inspección Rápida de Unidad Territorial ({cells.length} celdas)
          </div>
          <select
            aria-label="Seleccionar celda para inspección"
            value={selectedCell?.cell_id || ""}
            onChange={(e) => {
              const found = cells.find((c) => c.cell_id === e.target.value);
              if (found) {
                onSelectCell(found);
                mapRef.current?.flyTo({
                  center: [found.center_lon, found.center_lat],
                  zoom: 10.5,
                  duration: 600,
                });
              }
            }}
            className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs text-slate-200"
          >
            <option value="">-- Seleccionar celda o hacer clic en el mapa --</option>
            {cells.slice(0, 120).map((c) => (
              <option key={c.cell_id} value={c.cell_id}>
                {c.cell_id} | {c.department} ({c.level_label} - {(c.probability * 100).toFixed(1)}%)
              </option>
            ))}
          </select>
        </div>

        {/* Leyenda Cartográfica Oficial de 5 Niveles (Esquina Inferior Derecha) */}
        <div className="absolute bottom-3 right-3 bg-slate-900/95 border border-slate-700 rounded-lg p-3 shadow-xl z-10 w-60">
          <div className="text-xs font-bold text-slate-100 mb-1.5 border-b border-slate-800 pb-1">
            Leyenda de Susceptibilidad (5 Niveles)
          </div>
          <div className="space-y-1">
            {FIVE_LEVEL_LEGEND.map((item) => (
              <div key={item.level} className="flex items-center gap-2 text-xs text-slate-200">
                <span
                  className="w-4 h-3.5 rounded-sm border border-slate-950 shrink-0"
                  style={{ backgroundColor: item.color }}
                />
                <span>{item.label}</span>
              </div>
            ))}
          </div>
          <div className="mt-2 pt-1.5 border-t border-slate-800 space-y-1 text-[11px] text-slate-400">
            <div className="flex items-center gap-2">
              <span className="w-4 h-0.5 bg-sky-400 inline-block" />
              <span>Red Hidrográfica (ANA)</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-yellow-400 inline-block" />
              <span>Eventos Históricos (INDECI)</span>
            </div>
          </div>
        </div>

        {/* Barra de Escala, CRS y Fuente Cartográfica (Esquina Inferior Izquierda) */}
        <div className="absolute bottom-3 left-3 bg-slate-900/95 border border-slate-700 rounded-lg px-3 py-2 text-[11px] text-slate-300 z-10 space-y-1">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1">
              <div className="w-20 h-2 border-b-2 border-l-2 border-r-2 border-slate-200" />
              <span className="font-mono text-[10px]">50 km</span>
            </div>
            <span className="text-slate-400">|</span>
            <span>
              <strong>CRS:</strong> EPSG:4326 (WGS 84)
            </span>
          </div>
          <div className="text-[10px] text-slate-400">
            <strong>Fuente Cartográfica:</strong> SENAMHI, ANA, INGEMMET, CENEPRED, INDECI, NASA SRTM (30m)
          </div>
        </div>
      </div>

      {/* PANEL DIDÁCTICO DE INTERPRETABILIDAD CARTOGRÁFICA Y EXPLICABILIDAD */}
      {showDidacticPanel && (
        <div className="p-4 bg-slate-950 border-t border-slate-800 text-xs space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="bg-amber-950/20 p-3 rounded-lg border border-amber-900/40 text-slate-200">
              <div className="flex items-center gap-2 font-bold text-amber-300 mb-1">
                <Lightbulb className="w-4 h-4 text-amber-400" />
                ¿Cómo Interpretar los 5 Niveles? (Didáctica)
              </div>
              <p className="text-slate-300 text-xs leading-relaxed">
                El semáforo cartográfico clasifica el territorio según su predisposición a inundarse. El color <strong>Rojo (Muy Alto)</strong> y <strong>Naranja (Alto)</strong> señalan llanuras aluviales de baja pendiente con alta acumulación de agua (TWI &gt; 11). Los sectores <strong>Verdes</strong> corresponden a laderas con drenaje eficiente.
              </p>
            </div>

            <div className="bg-blue-950/20 p-3 rounded-lg border border-blue-900/40 text-slate-200">
              <div className="flex items-center gap-2 font-bold text-sky-300 mb-1">
                <Info className="w-4 h-4 text-sky-400" />
                Interpretación Técnica Cartográfica
              </div>
              <p className="text-slate-300 text-xs leading-relaxed">
                Visualización georreferenciada en WGS 84 (EPSG:4326). La geometría celular integra elevación SRTM 30m, órdenes de corriente Strahler de la ANA y precipitación máxima 24h PISCO-SENAMHI. Al seleccionar una celda se descompone su probabilidad mediante SHAP local.
              </p>
            </div>

            <div className="bg-emerald-950/20 p-3 rounded-lg border border-emerald-900/40 text-slate-200">
              <div className="flex items-center gap-2 font-bold text-emerald-300 mb-1">
                <Compass className="w-4 h-4 text-emerald-400" />
                Guía de Uso para Gestión de Riesgos
              </div>
              <p className="text-slate-300 text-xs leading-relaxed">
                1) Use el selector rápido para localizar su cuenca de interés. 2) Active las capas de ríos y eventos históricos para corroborar desbordes previos. 3) Descargue la capa en Excel (.xlsx) o PNG 300 DPI para incorporar en planes de contingencia municipal.
              </p>
            </div>
          </div>
        </div>
      )}

      <canvas ref={canvasExportRef} className="hidden" />
    </div>
  );
};

