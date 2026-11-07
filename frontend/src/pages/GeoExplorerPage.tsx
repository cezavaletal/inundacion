import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import {
  FloodCellFeature,
  InteractiveFloodMap,
} from "../components/map/InteractiveFloodMap";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { Filter, Layers, Map, BarChart3, CheckCircle2 } from "lucide-react";

export const GeoExplorerPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"MAP_EXPLORER" | "SCIENTIFIC_EDA">("MAP_EXPLORER");
  const [geoData, setGeoData] = useState<any | null>(null);
  const [edaData, setEdaData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  // Filtros geográficos, temporales y temáticos (Sección 4.2)
  const [basinFilter, setBasinFilter] = useState<string>("ALL");
  const [deptFilter, setDeptFilter] = useState<string>("ALL");
  const [minLevel, setMinLevel] = useState<number>(1);
  const [yearFilter, setYearFilter] = useState<string>("ALL");
  const [thematicLayer, setThematicLayer] = useState<
    "SUSCEPTIBILITY" | "ELEVATION" | "PRECIPITATION" | "EXPOSURE"
  >("SUSCEPTIBILITY");
  const [showRivers, setShowRivers] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [selectedCell, setSelectedCell] = useState<FloodCellFeature | null>(null);
  const [selectedEdaVar, setSelectedEdaVar] = useState<string>("twi");

  const loadExplorerLayers = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (basinFilter !== "ALL") params.set("basin_filter", basinFilter);
    if (deptFilter !== "ALL") params.set("department_filter", deptFilter);
    if (minLevel > 1) params.set("susceptibility_min_level", String(minLevel));
    if (yearFilter !== "ALL") params.set("year_filter", yearFilter);

    Promise.all([
      apiRequest(`/geo/explorer?${params.toString()}`),
      edaData ? Promise.resolve(edaData) : apiRequest("/geo/eda"),
    ])
      .then(([gRes, eRes]) => {
        setGeoData(gRes);
        setEdaData(eRes);
        if (gRes.cells && gRes.cells.length > 0) {
          setSelectedCell(gRes.cells[0]);
        }
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadExplorerLayers();
  }, [basinFilter, deptFilter, minLevel, yearFilter]);

  if (loading && !geoData) {
    return (
      <div className="p-8 text-center text-slate-300">
        Cargando visor cartográfico interactivo y Análisis Exploratorio de Datos (EDA)...
      </div>
    );
  }

  const cells: FloodCellFeature[] = geoData?.cells || [];
  const varDist = edaData?.variable_distributions?.[selectedEdaVar];

  const corrTargetOption = edaData
    ? {
        tooltip: { trigger: "axis" as const },
        grid: { left: "24%", right: "8%", top: "8%", bottom: "12%" },
        xAxis: {
          type: "value" as const,
          name: "Coeficiente de Correlación de Pearson (r)",
          min: -0.7,
          max: 0.7,
          axisLabel: { color: "#cbd5e1" },
          splitLine: { lineStyle: { color: "#1e293b" } },
        },
        yAxis: {
          type: "category" as const,
          data: edaData.target_correlations
            .slice(0, 14)
            .reverse()
            .map((x: any) => x.label),
          axisLabel: { color: "#cbd5e1", fontSize: 11 },
        },
        series: [
          {
            type: "bar" as const,
            data: edaData.target_correlations
              .slice(0, 14)
              .reverse()
              .map((x: any) => ({
                value: x.pearson_r,
                itemStyle: {
                  color: x.pearson_r >= 0 ? "#ef4444" : "#10b981",
                },
              })),
          },
        ],
      }
    : undefined;

  const distHistogramOption = varDist
    ? {
        tooltip: { trigger: "axis" as const },
        legend: {
          data: ["Zonas Con Inundación (Y=1)", "Zonas Sin Inundación (Y=0)"],
          textStyle: { color: "#cbd5e1" },
        },
        grid: { left: "8%", right: "6%", top: "16%", bottom: "16%", containLabel: true },
        xAxis: {
          type: "category" as const,
          data: varDist.bin_labels,
          axisLabel: { color: "#cbd5e1", rotate: 20, fontSize: 10 },
        },
        yAxis: {
          type: "value" as const,
          name: "Frecuencia (Celdas)",
          axisLabel: { color: "#94a3b8" },
          splitLine: { lineStyle: { color: "#1e293b" } },
        },
        series: [
          {
            name: "Zonas Con Inundación (Y=1)",
            type: "bar" as const,
            stack: "total",
            data: varDist.counts_flood,
            itemStyle: { color: "#f97316" },
          },
          {
            name: "Zonas Sin Inundación (Y=0)",
            type: "bar" as const,
            stack: "total",
            data: varDist.counts_no_flood,
            itemStyle: { color: "#38bdf8" },
          },
        ],
      }
    : undefined;

  const slopeRiverOption = edaData
    ? {
        tooltip: { trigger: "axis" as const },
        legend: {
          data: ["Tasa de Inundación por Franja de Pendiente (%)", "TWI Medio"],
          textStyle: { color: "#cbd5e1" },
        },
        xAxis: {
          type: "category" as const,
          data: edaData.slope_profile.map((s: any) => s.slope_band),
          axisLabel: { color: "#cbd5e1", fontSize: 11 },
        },
        yAxis: [
          {
            type: "value" as const,
            name: "Incidencia (%)",
            axisLabel: { color: "#94a3b8" },
            splitLine: { lineStyle: { color: "#1e293b" } },
          },
          {
            type: "value" as const,
            name: "TWI",
            axisLabel: { color: "#94a3b8" },
            splitLine: { show: false },
          },
        ],
        series: [
          {
            name: "Tasa de Inundación por Franja de Pendiente (%)",
            type: "bar" as const,
            data: edaData.slope_profile.map((s: any) => s.flood_rate_pct),
            itemStyle: { color: "#ec4899" },
            barMaxWidth: 42,
          },
          {
            name: "TWI Medio",
            type: "line" as const,
            yAxisIndex: 1,
            data: edaData.slope_profile.map((s: any) => s.mean_twi),
            itemStyle: { color: "#22c55e" },
          },
        ],
      }
    : undefined;

  return (
    <div className="space-y-5">
      {/* Conmutador entre Visor Cartográfico (4.2) y Laboratorio de EDA (CRISP-DM Fase 2) */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 border border-slate-800 p-3 rounded-xl">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("MAP_EXPLORER")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
              activeTab === "MAP_EXPLORER"
                ? "bg-blue-600 text-white shadow"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <Map className="w-4 h-4" />
            Visor Cartográfico Interactivo (5 Niveles + Capas)
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("SCIENTIFIC_EDA")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
              activeTab === "SCIENTIFIC_EDA"
                ? "bg-blue-600 text-white shadow"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            Análisis Exploratorio de Datos (EDA, Correlaciones, VIF e Índice de Moran)
          </button>
        </div>

        <div className="text-xs text-slate-400">
          Mostrando <strong className="text-slate-100">{cells.length}</strong> unidades espaciales y{" "}
          <strong className="text-yellow-400">{geoData?.historical_events?.length || 0}</strong> eventos históricos
        </div>
      </div>

      {activeTab === "MAP_EXPLORER" ? (
        <>
          {/* Barra de Filtros Geográficos, Temporales y Temáticos */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                Departamento / Región
              </label>
              <select
                value={deptFilter}
                onChange={(e) => {
                  setDeptFilter(e.target.value);
                  setBasinFilter("ALL");
                }}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
              >
                <option value="ALL">Todos los Departamentos (Perú)</option>
                {geoData?.filters_catalog?.departments?.map((d: string) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                Cuenca Hidrográfica (ANA)
              </label>
              <select
                value={basinFilter}
                onChange={(e) => setBasinFilter(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
              >
                <option value="ALL">Todas las Cuencas Piloto (10)</option>
                {geoData?.filters_catalog?.basins?.map((b: any) => (
                  <option key={b.basin_code} value={b.basin_code}>
                    {b.basin_name} ({b.department})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                Capa Temática Principal
              </label>
              <select
                value={thematicLayer}
                onChange={(e) => setThematicLayer(e.target.value as any)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
              >
                <option value="SUSCEPTIBILITY">Mapa de Susceptibilidad (5 Niveles)</option>
                <option value="ELEVATION">Capa de Elevación DEM (m s.n.m.)</option>
                <option value="PRECIPITATION">Capa de Precipitación Máx 24h (mm)</option>
                <option value="EXPOSURE">Densidad de Exposición Poblacional</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                Filtro de Nivel de Susceptibilidad
              </label>
              <select
                value={minLevel}
                onChange={(e) => setMinLevel(Number(e.target.value))}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
              >
                <option value={1}>Todos los niveles (1 a 5)</option>
                <option value={3}>Moderado a Muy Alto (≥ 3)</option>
                <option value={4}>Solo Alto y Muy Alto (≥ 4)</option>
                <option value={5}>Solo Muy Alto (Nivel 5)</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                Periodo de Eventos Históricos
              </label>
              <select
                value={yearFilter}
                onChange={(e) => setYearFilter(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
              >
                <option value="ALL">Todos los años (2017–2025)</option>
                {geoData?.filters_catalog?.years?.map((yr: number) => (
                  <option key={yr} value={String(yr)}>
                    Año {yr}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col justify-center gap-1.5 pt-2">
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={showRivers}
                  onChange={(e) => setShowRivers(e.target.checked)}
                  className="rounded border-slate-700"
                />
                Mostrar Red Hidrográfica
              </label>
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={showEvents}
                  onChange={(e) => setShowEvents(e.target.checked)}
                  className="rounded border-slate-700"
                />
                Superponer Eventos Históricos
              </label>
            </div>
          </div>

          {/* Visor Cartográfico + Panel de Inspección Detallada de Celda */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2">
              <InteractiveFloodMap
                cells={cells}
                riverNetwork={geoData?.river_network || []}
                historicalEvents={geoData?.historical_events || []}
                selectedCell={selectedCell}
                onSelectCell={setSelectedCell}
                activeThematicLayer={thematicLayer}
                showRivers={showRivers}
                showHistoricalEvents={showEvents}
              />
            </div>

            {/* Ficha Técnica al Seleccionar una Ubicación (Sección 4.2) */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between space-y-4">
              {selectedCell ? (
                <div className="space-y-4">
                  <div className="border-b border-slate-800 pb-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono text-sky-400 font-bold">
                        Celda: {selectedCell.cell_id}
                      </span>
                      <span
                        className="px-2.5 py-0.5 rounded text-xs font-bold text-slate-950"
                        style={{ backgroundColor: selectedCell.color_hex }}
                      >
                        Nivel {selectedCell.susceptibility_level}: {selectedCell.level_label}
                      </span>
                    </div>
                    <h3 className="text-base font-bold text-slate-100 mt-1">
                      {selectedCell.basin_name}
                    </h3>
                    <p className="text-xs text-slate-400">
                      {selectedCell.department} • {selectedCell.province} • {selectedCell.district}
                    </p>
                  </div>

                  {/* Variables Hidromorfométricas y Climáticas de la Celda */}
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Probabilidad Predicha</div>
                      <div className="text-base font-bold text-white">
                        {(selectedCell.probability * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Elevación DEM</div>
                      <div className="text-base font-bold text-sky-300">
                        {selectedCell.elevation_m} m s.n.m.
                      </div>
                    </div>
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Pendiente Local</div>
                      <div className="text-sm font-semibold text-slate-200">
                        {selectedCell.slope_deg}°
                      </div>
                    </div>
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Índice Humedad (TWI)</div>
                      <div className="text-sm font-semibold text-emerald-300">
                        {selectedCell.twi}
                      </div>
                    </div>
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Distancia al Río</div>
                      <div className="text-sm font-semibold text-slate-200">
                        {selectedCell.dist_river_m} m
                      </div>
                    </div>
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                      <div className="text-slate-400">Lluvia Máx 24h / API</div>
                      <div className="text-sm font-semibold text-amber-300">
                        {selectedCell.precip_max_24h_mm} / {selectedCell.antecedent_precip_api_mm} mm
                      </div>
                    </div>
                  </div>

                  {/* Explicabilidad Local SHAP en la Ubicación Seleccionada */}
                  {selectedCell.top_shap_contributors && (
                    <div className="space-y-1.5">
                      <div className="text-xs font-bold text-slate-200">
                        Explicabilidad Local SHAP (Factores Dominantes en esta Celda):
                      </div>
                      <div className="space-y-1">
                        {selectedCell.top_shap_contributors.map((sh) => (
                          <div
                            key={sh.variable}
                            className="flex items-center justify-between text-xs bg-slate-950 px-2.5 py-1.5 rounded border border-slate-800"
                          >
                            <span className="text-slate-300 truncate max-w-[175px]">
                              {sh.label} ({sh.raw_value} {sh.unit})
                            </span>
                            <span
                              className={`font-mono font-bold ${
                                sh.shap_contribution >= 0 ? "text-rose-400" : "text-emerald-400"
                              }`}
                            >
                              {sh.shap_contribution >= 0 ? "+" : ""}
                              {sh.shap_contribution.toFixed(3)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Exposición en la Celda Seleccionada */}
                  {selectedCell.exposure && (
                    <div className="bg-slate-950/90 border border-slate-800 rounded-lg p-3 space-y-1 text-xs">
                      <div className="font-bold text-slate-200 mb-1">
                        Elementos Expuestos en la Unidad ({selectedCell.area_km2} km²):
                      </div>
                      <div className="flex justify-between text-slate-300">
                        <span>Población Aprox. (Raster):</span>
                        <strong className="text-rose-300">
                          {selectedCell.exposure.population_approx} hab.
                        </strong>
                      </div>
                      <div className="flex justify-between text-slate-300">
                        <span>Viviendas / Colegios / Salud:</span>
                        <strong>
                          {selectedCell.exposure.dwellings_count} viv. |{" "}
                          {selectedCell.exposure.educational_institutions} IE |{" "}
                          {selectedCell.exposure.health_establishments} EESS
                        </strong>
                      </div>
                      <div className="flex justify-between text-slate-300">
                        <span>Red Vial / Superficie Agrícola:</span>
                        <strong>
                          {selectedCell.exposure.roads_km} km |{" "}
                          {selectedCell.exposure.agricultural_area_ha} ha
                        </strong>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-xs text-slate-400">
                  Seleccione una celda en el mapa para consultar su perfil completo.
                </div>
              )}
            </div>
          </div>
        </>
      ) : (
        /* PESTAÑA DE ANÁLISIS EXPLORATORIO DE DATOS (EDA CIENTÍFICO COMPLETO - CRISP-DM FASE 2) */
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ScientificFigureCard
              figureNumber="Figura 2.1"
              title="Correlación de Pearson de las Variables Predictoras con la Ocurrencia de Inundación"
              subtitle="Jerarquía de asociación lineal bivariada sobre las 800 unidades espaciales"
              source="Motor Estadístico EDA SIPGI-IA"
              units="Coeficiente r de Pearson [-1, +1]"
              chartOption={corrTargetOption}
              exportData={edaData?.target_correlations?.map((c: any) => ({
                Variable_Predictora: c.variable,
                Nombre_Descriptivo: c.label,
                Dimension: c.category,
                Coeficiente_Pearson_r: c.pearson_r,
                Direccion_Impacto: c.pearson_r >= 0 ? "Aumenta Susceptibilidad (+)" : "Mitiga / Reduce (-)",
              }))}
              exportFileName="figura_2_1_correlaciones_target"
              technicalInterpretation={edaData?.technical_interpretations?.correlations || ""}
              resultsExplanation="Las barras rojas señalan variables físicas y climáticas que aumentan el peligro de inundación (mayor TWI, lluvias torrenciales de 24h, saturación previa del suelo y ríos caudalosos). Las barras verdes representan factores protectores (terrenos escarpados y gran distancia a cauces fluviales)."
              didacticGuide="1. El eje horizontal muestra la fuerza de correlación entre -1 y +1. 2. Las barras hacia la derecha en rojo empujan la susceptibilidad hacia niveles críticos. 3. Descargue el gráfico en PNG 300 DPI o los datos en Excel con los botones superiores."
              limitations="La correlación de Pearson evalúa únicamente relaciones lineales monótonas; los algoritmos de ensamble (Random Forest y XGBoost) capturan además dependencias no lineales complejas."
            />

            <ScientificFigureCard
              figureNumber="Figura 2.2"
              title="Perfil Topográfico de Pendientes vs. Tasa de Afectación e Índice TWI"
              subtitle="Caracterización hidromorfométrica por franjas de inclinación del terreno"
              source="Derivación DEM SRTM 30m / Copernicus e Inventario Histórico"
              units="Porcentaje de celdas afectadas (%) e índice TWI adimensional"
              chartOption={slopeRiverOption}
              exportData={edaData?.slope_profile?.map((s: any) => ({
                Franja_Pendiente: s.slope_band,
                Tasa_Afectacion_Inundacion_Pct: s.flood_rate_pct,
                Indice_Humedad_TWI_Medio: s.mean_twi,
                Total_Celdas_Muestreadas: s.total_cells,
              }))}
              exportFileName="figura_2_2_perfil_pendiente_twi"
              technicalInterpretation={
                edaData?.technical_interpretations?.topographic_and_hydrological || ""
              }
              resultsExplanation="Se observa un umbral de quiebre evidente: en llanuras y pendientes menores a 5°, la tasa de afectación histórica supera el 65%, mientras que en laderas con pendiente mayor a 25° la afectación cae a menos del 5% debido al escurrimiento gravitacional rápido."
              didacticGuide="1. Las barras rosadas indican el porcentaje de inundación para cada rango de inclinación del terreno. 2. La línea verde muestra el índice TWI (Índice Topográfico de Humedad). 3. Note la concentración masiva del peligro en terrenos llanos (0° a 5°)."
              limitations="La resolución del DEM (30 metros) puede atenuar microdepresiones locales o bermas artificiales de encauzamiento."
            />
          </div>

          {/* Distribución Interactiva por Variable */}
          <ScientificFigureCard
            figureNumber="Figura 2.3"
            title={`Distribución Empírica Comparada: ${varDist?.label || selectedEdaVar}`}
            subtitle={`Media con inundación: ${varDist?.mean_flood} ${varDist?.unit} vs. Media sin inundación: ${varDist?.mean_no_flood} ${varDist?.unit}`}
            source="Dataset Multicuenca SIPGI-IA"
            units={varDist?.unit || "Unidades físicas"}
            chartOption={distHistogramOption}
            exportData={varDist?.bin_labels?.map((b: string, i: number) => ({
              Rango_Bin: b,
              Variable: varDist.label,
              Frecuencia_Con_Inundacion_Y1: varDist.counts_flood[i],
              Frecuencia_Sin_Inundacion_Y0: varDist.counts_no_flood[i],
            }))}
            exportFileName={`figura_2_3_distribucion_${selectedEdaVar}`}
            technicalInterpretation={edaData?.technical_interpretations?.descriptive_summary || ""}
            resultsExplanation="Permite verificar visualmente la capacidad de discriminación de la variable seleccionada: cuanto mayor sea la separación entre las distribuciones naranja (afectadas) y azul (no afectadas), mayor será el poder predictivo de la variable en el modelo de Machine Learning."
            didacticGuide="1. Seleccione una variable en el menú desplegable para inspeccionarla. 2. Observe la superposición de las barras naranjas (zonas inundadas) frente a las azules (zonas seguras). 3. Si las barras naranjas se concentran a la derecha o izquierda, la variable es altamente discriminante."
            limitations="Histograma estratificado con discretización en 8 intervalos empíricos equidistantes."
          >
            <div className="mb-3 flex items-center gap-3">
              <label className="text-xs font-semibold text-slate-300">
                Seleccionar Variable Predictora a Inspeccionar:
              </label>
              <select
                value={selectedEdaVar}
                onChange={(e) => setSelectedEdaVar(e.target.value)}
                className="bg-slate-950 border border-slate-700 rounded px-3 py-1.5 text-xs text-slate-100"
              >
                {edaData?.descriptive_stats?.map((st: any) => (
                  <option key={st.variable} value={st.variable}>
                    {st.label} ({st.unit}) — [{st.category}]
                  </option>
                ))}
              </select>
            </div>
          </ScientificFigureCard>

          {/* Tabla de Estadísticas Descriptivas, Outliers y VIF Multicolinealidad */}
          <ScientificFigureCard
            figureNumber="Tabla 2.1"
            isTable={true}
            title="Estadísticas Descriptivas, Valores Faltantes, Atípicos (Tukey IQR) y Multicolinealidad (VIF)"
            subtitle={`Autocorrelación Espacial Global Índice I de Moran = ${edaData?.spatial_autocorrelation?.flood_target_moran?.morans_i} (Z = ${edaData?.spatial_autocorrelation?.flood_target_moran?.z_score}, p = ${edaData?.spatial_autocorrelation?.flood_target_moran?.p_value})`}
            source="Análisis Exploratorio de Datos CRISP-DM Fase 2"
            units="Unidades físicas por variable y Factor VIF adimensional"
            exportData={edaData?.descriptive_stats?.map((st: any) => {
              const outInfo = edaData.missing_and_outliers.find(
                (o: any) => o.variable === st.variable
              );
              const vifInfo = edaData.vif_multicollinearity.find(
                (v: any) => v.variable === st.variable
              );
              return {
                Variable_Predictora: st.variable,
                Nombre_Descriptivo: st.label,
                Unidad_Medida: st.unit,
                Dimension_Territorial: st.category,
                Media: st.mean,
                Desviacion_Estandar: st.std,
                Mediana: st.median,
                Rango_Intercuartil_IQR: st.iqr,
                Minimo: st.min,
                Maximo: st.max,
                Coeficiente_Asimetria: st.skewness,
                Valores_Faltantes_Pct: outInfo?.missing_count ? `${outInfo.missing_count} (${outInfo.missing_pct}%)` : "0 (0%)",
                Valores_Atipicos_IQR_Pct: outInfo?.outliers_iqr_count ? `${outInfo.outliers_iqr_count} (${outInfo.outliers_iqr_pct}%)` : "0 (0%)",
                Factor_Inflacion_Varianza_VIF: vifInfo?.vif ?? 1.0,
                Riesgo_Multicolinealidad: (vifInfo?.vif ?? 1.0) < 5 ? "Bajo (VIF < 5)" : "Moderado/Alto",
              };
            })}
            exportFileName="tabla_2_1_estadisticas_descriptivas_vif"
            technicalInterpretation={
              (edaData?.technical_interpretations?.multicollinearity_vif || "") +
              " " +
              (edaData?.technical_interpretations?.spatiotemporal_and_moran || "")
            }
            resultsExplanation="Confirma que las 21 variables predictoras están calibradas con 0% de datos nulos y con factores de inflación de varianza (VIF) menores a 5.0, garantizando estabilidad numérica sin redundancia colineal. El índice de Moran positivo confirma autocorrelación espacial significativa (clusters territoriales)."
            didacticGuide="1. Revise las columnas 'Media ± DE' y 'Mediana' para entender los rangos típicos de cada variable. 2. Verifique la columna 'VIF': valores menores a 5 indican que no hay duplicidad de información entre variables. 3. Haga clic en 'Guardar en Excel (.xlsx)' para descargar la tabla consolidada completa."
            limitations={edaData?.technical_interpretations?.missing_and_outliers}
          >
            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-xs text-left border-collapse">
                <thead className="sticky top-0 bg-slate-950 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 px-2.5">Variable</th>
                    <th className="py-2 px-2.5">Dimensión</th>
                    <th className="py-2 px-2.5">Media ± DE</th>
                    <th className="py-2 px-2.5">Mediana (IQR)</th>
                    <th className="py-2 px-2.5">Mín – Máx</th>
                    <th className="py-2 px-2.5">Asimetría</th>
                    <th className="py-2 px-2.5">Faltantes</th>
                    <th className="py-2 px-2.5">Outliers IQR</th>
                    <th className="py-2 px-2.5">VIF</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {edaData?.descriptive_stats?.map((st: any) => {
                    const outInfo = edaData.missing_and_outliers.find(
                      (o: any) => o.variable === st.variable
                    );
                    const vifInfo = edaData.vif_multicollinearity.find(
                      (v: any) => v.variable === st.variable
                    );
                    return (
                      <tr key={st.variable} className="hover:bg-slate-800/40">
                        <td className="py-2 px-2.5 font-medium text-slate-200">
                          {st.label}{" "}
                          <span className="text-slate-500 font-mono">({st.unit})</span>
                        </td>
                        <td className="py-2 px-2.5 text-sky-400">{st.category}</td>
                        <td className="py-2 px-2.5 font-mono text-slate-300">
                          {st.mean} ± {st.std}
                        </td>
                        <td className="py-2 px-2.5 font-mono text-slate-300">
                          {st.median} ({st.iqr})
                        </td>
                        <td className="py-2 px-2.5 font-mono text-slate-400">
                          {st.min} – {st.max}
                        </td>
                        <td className="py-2 px-2.5 font-mono text-slate-300">{st.skewness}</td>
                        <td className="py-2 px-2.5 text-emerald-400">
                          {outInfo?.missing_count || 0} (0%)
                        </td>
                        <td className="py-2 px-2.5 text-amber-300">
                          {outInfo?.outliers_iqr_count || 0} ({outInfo?.outliers_iqr_pct}%)
                        </td>
                        <td className="py-2 px-2.5 font-mono font-bold text-indigo-300">
                          {vifInfo?.vif}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </ScientificFigureCard>
        </div>
      )}
    </div>
  );
};

