import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { AlertTriangle, Building2, HeartPulse, Home, Route, School, Sprout, Users } from "lucide-react";

export const ExposurePage: React.FC = () => {
  const [basinFilter, setBasinFilter] = useState<string>("TODAS");
  const [precipMultiplier, setPrecipMultiplier] = useState<number>(1.0);
  const [exposureData, setExposureData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  const runAnalysis = () => {
    setLoading(true);
    apiRequest("/exposure/analyze", {
      method: "POST",
      body: JSON.stringify({
        basin_filter: basinFilter,
        precipitation_multiplier: precipMultiplier,
      }),
    })
      .then((res) => setExposureData(res))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    runAnalysis();
  }, [basinFilter, precipMultiplier]);

  if (loading && !exposureData) {
    return (
      <div className="p-8 text-center text-slate-300">
        Ejecutando operaciones de superposición geoespacial sobre elementos expuestos...
      </div>
    );
  }

  const totals = exposureData?.high_and_very_high_exposure_totals || {};
  const byLevel = exposureData?.exposure_by_susceptibility_level || [];
  const byBasin = exposureData?.exposure_by_basin || [];
  const criticalSectors = exposureData?.top_critical_exposed_sectors || [];
  const disclaimers = exposureData?.conceptual_and_census_disclaimers || {};

  const exposureByLevelChart = {
    tooltip: { trigger: "axis" as const },
    legend: {
      data: ["Población Aprox. (hab.)", "Viviendas", "Área Agrícola (ha)"],
      textStyle: { color: "#cbd5e1" },
    },
    grid: { left: "8%", right: "8%", top: "16%", bottom: "12%", containLabel: true },
    xAxis: {
      type: "category" as const,
      data: byLevel.map((l: any) => `${l.level}. ${l.label}`),
      axisLabel: { color: "#cbd5e1" },
    },
    yAxis: [
      {
        type: "value" as const,
        name: "Población / Viviendas",
        axisLabel: { color: "#94a3b8" },
        splitLine: { lineStyle: { color: "#1e293b" } },
      },
      {
        type: "value" as const,
        name: "Agro (ha)",
        axisLabel: { color: "#94a3b8" },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "Población Aprox. (hab.)",
        type: "bar" as const,
        data: byLevel.map((l: any) => l.population_approx),
        itemStyle: { color: "#f43f5e" },
      },
      {
        name: "Viviendas",
        type: "bar" as const,
        data: byLevel.map((l: any) => l.dwellings_count),
        itemStyle: { color: "#fb923c" },
      },
      {
        name: "Área Agrícola (ha)",
        type: "line" as const,
        yAxisIndex: 1,
        data: byLevel.map((l: any) => l.agricultural_area_ha),
        itemStyle: { color: "#84cc16" },
      },
    ],
  };

  return (
    <div className="space-y-6">
      {/* Avisos Metodológicos Obligatorios (Sección 4.4 y Fase 5 de PLAN.md) */}
      <div className="bg-amber-950/40 border border-amber-700/70 rounded-xl p-4 space-y-2 text-xs text-amber-200">
        <div className="flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <p>{disclaimers.population_raster_disclaimer}</p>
        </div>
        <div className="flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
          <p className="text-sky-200">{disclaimers.susceptibility_vs_risk_disclaimer}</p>
        </div>
      </div>

      {/* Controles de Filtro Geográfico y Climático */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-400 mb-1">
              Ámbito Hidrográfico de Superposición:
            </label>
            <select
              value={basinFilter}
              onChange={(e) => setBasinFilter(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
            >
              <option value="TODAS">Todas las Cuencas Piloto (10)</option>
              <option value="UH-PIURA">Cuenca del Río Piura</option>
              <option value="UH-TUMBES">Cuenca del Río Tumbes</option>
              <option value="UH-CHANCAY">Cuenca Chancay-Lambayeque</option>
              <option value="UH-MOCHE">Cuenca del Río Moche</option>
              <option value="UH-RIMAC">Cuenca del Río Rímac y Lurín</option>
              <option value="UH-HUALLAGA">Cuenca del Río Huallaga</option>
              <option value="UH-AMAZONAS">Confluencia Marañón - Ucayali</option>
              <option value="UH-CHILI">Cuenca Quilca-Chili</option>
              <option value="UH-VILCANOTA">Cuenca Vilcanota-Urubamba</option>
              <option value="UH-RAMIS">Cuenca del Río Ramis</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-400 mb-1">
              Escenario de Intensidad Pluvial:
            </label>
            <select
              value={precipMultiplier}
              onChange={(e) => setPrecipMultiplier(Number(e.target.value))}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
            >
              <option value={1.0}>Condición Base Observada (100%)</option>
              <option value={1.25}>Anomalía Moderada El Niño (+25%)</option>
              <option value={1.5}>Anomalía Severa El Niño Costero (+50%)</option>
            </select>
          </div>
        </div>

        <div className="text-xs text-slate-400">
          Superficie en Susceptibilidad Alta + Muy Alta:{" "}
          <strong className="text-rose-400 text-sm">{totals.surface_km2} km²</strong>
        </div>
      </div>

      {/* Las 8 Categorías de Elementos Potencialmente Expuestos (Sección 4.4) */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <Users className="w-4 h-4 text-rose-400 mb-1" />
          <div className="text-[11px] text-slate-400">1. Población (Aprox.)</div>
          <div className="text-lg font-bold text-slate-100">
            {totals.population_approx?.toLocaleString()}
          </div>
          <div className="text-[10px] text-amber-400">Densidad raster</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <Home className="w-4 h-4 text-orange-400 mb-1" />
          <div className="text-[11px] text-slate-400">2. Viviendas</div>
          <div className="text-lg font-bold text-slate-100">
            {totals.dwellings_count?.toLocaleString()}
          </div>
          <div className="text-[10px] text-slate-500">Unidades hab.</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <School className="w-4 h-4 text-sky-400 mb-1" />
          <div className="text-[11px] text-slate-400">3. Inst. Educativas</div>
          <div className="text-lg font-bold text-slate-100">{totals.educational_institutions}</div>
          <div className="text-[10px] text-slate-500">Locales escolares</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <HeartPulse className="w-4 h-4 text-emerald-400 mb-1" />
          <div className="text-[11px] text-slate-400">4. Estab. de Salud</div>
          <div className="text-lg font-bold text-slate-100">{totals.health_establishments}</div>
          <div className="text-[10px] text-slate-500">EESS / Postas</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <Route className="w-4 h-4 text-indigo-400 mb-1" />
          <div className="text-[11px] text-slate-400">5. Carreteras</div>
          <div className="text-lg font-bold text-slate-100">{totals.roads_km} km</div>
          <div className="text-[10px] text-slate-500">Red vial expuesta</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <Building2 className="w-4 h-4 text-purple-400 mb-1" />
          <div className="text-[11px] text-slate-400">6. Puentes</div>
          <div className="text-lg font-bold text-slate-100">{totals.bridges_count}</div>
          <div className="text-[10px] text-slate-500">Cruces fluviales</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <AlertTriangle className="w-4 h-4 text-yellow-400 mb-1" />
          <div className="text-[11px] text-slate-400">7. Infraest. Crítica</div>
          <div className="text-lg font-bold text-slate-100">
            {totals.critical_infrastructure_count}
          </div>
          <div className="text-[10px] text-slate-500">Plantas / Subest.</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
          <Sprout className="w-4 h-4 text-lime-400 mb-1" />
          <div className="text-[11px] text-slate-400">8. Áreas Agrícolas</div>
          <div className="text-lg font-bold text-slate-100">
            {totals.agricultural_area_ha?.toLocaleString()} ha
          </div>
          <div className="text-[10px] text-slate-500">Superficie cultivada</div>
        </div>
      </div>

      {/* Gráfico y Tabla de Exposición por Nivel de Susceptibilidad */}
      <ScientificFigureCard
        figureNumber="Figura 4.1"
        title="Cuantificación de Elementos Potencialmente Expuestos según Nivel de Susceptibilidad"
        subtitle="Operación de intersección geométrica (Shapely / PostGIS) entre polígonos predichos y activos territoriales"
        source="Módulo de Análisis de Exposición SIPGI-IA"
        units="Habitantes aprox., viviendas, unidades, km y ha"
        chartOption={exposureByLevelChart}
        exportData={byLevel.map((l: any) => ({
          Nivel_Susceptibilidad: l.level,
          Clasificacion_Normativa: l.label,
          Poblacion_Aprox_Expuesta: l.population_approx,
          Viviendas_Expuestas: l.dwellings_count,
          Instituciones_Educativas: l.educational_institutions,
          Establecimientos_Salud: l.health_establishments,
          Red_Vial_km: l.roads_km,
          Puentes_Expuestos: l.bridges_count,
          Areas_Agricolas_ha: l.agricultural_area_ha,
        }))}
        exportFileName="figura_4_1_exposicion_por_nivel"
        technicalInterpretation="Permite discriminar qué proporción del parque habitacional, infraestructura educativa/sanitaria y tierras agrícolas se asienta sobre terrazas de susceptibilidad Alta y Muy Alta."
        resultsExplanation="Evidencia que la mayor carga de vulnerabilidad social y económica se concentra en los niveles 4 (Alto) y 5 (Muy Alto), requiriendo medidas no estructurales (ordenamiento territorial) y estructurales (defensas ribereñas y descolmatación)."
        didacticGuide="1. Las barras rojas indican población expuesta y las naranjas el número de viviendas en riesgo. 2. La línea verde (eje derecho) muestra las hectáreas agrícolas inundables. 3. Descargue la figura en PNG 300 DPI o los datos en Excel con los botones superiores."
        limitations={disclaimers.population_raster_disclaimer}
      />

      {/* Tabla de Sectores Críticos Priorizados */}
      <ScientificFigureCard
        figureNumber="Tabla 4.1"
        isTable={true}
        title="Inventario Priorizado de Sectores con Mayor Exposición en Zonas de Susceptibilidad Alta y Muy Alta"
        subtitle="Ordenado por probabilidad de inundación y concentración demográfica/infraestructura"
        source="Superposición Geoespacial SIPGI-IA"
        units="Unidades por celda territorial"
        exportData={criticalSectors.map((s: any) => ({
          Codigo_Celda: s.cell_id,
          Cuenca_Hidrografica: s.basin_name,
          Distrito: s.district,
          Nivel_Susceptibilidad: s.level_label,
          Probabilidad_Inundacion_Pct: Number((s.probability * 100).toFixed(1)),
          Poblacion_Aprox_Expuesta: s.population_approx,
          Viviendas_Expuestas: s.dwellings_count,
          Instituciones_Educativas: s.educational_institutions,
          Establecimientos_Salud: s.health_establishments,
          Red_Vial_km: s.roads_km,
          Puentes_Expuestos: s.bridges_count,
          Areas_Agricolas_ha: s.agricultural_area_ha,
          Factor_SHAP_Dominante: s.top_shap_driver,
        }))}
        exportFileName="tabla_4_1_sectores_criticos_expuestos"
        technicalInterpretation="Identifica las celdas específicas donde convergen probabilidades ≥ 60% y alta densidad de población e infraestructura vital, orientando planes de contingencia y evacuación."
        resultsExplanation="Constituye la lista priorizada de 'puntos calientes' territoriales para que CENEPRED e INDECI ejecuten simulacros de evacuación focalizados y stock de ayuda humanitaria."
        didacticGuide="1. Cada fila es un sector territorial crítico identificado por su código de celda. 2. Observe la columna 'Factor SHAP Principal' para saber qué causa el peligro en ese sector específico. 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar el inventario completo para la brigada de respuesta."
      >
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="sticky top-0 bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-2.5">Celda</th>
                <th className="py-2 px-2.5">Cuenca / Distrito</th>
                <th className="py-2 px-2.5">Nivel (Prob.)</th>
                <th className="py-2 px-2.5">Población Aprox.</th>
                <th className="py-2 px-2.5">Viviendas</th>
                <th className="py-2 px-2.5">Colegios / Salud</th>
                <th className="py-2 px-2.5">Vías (km) / Puentes</th>
                <th className="py-2 px-2.5">Agro (ha)</th>
                <th className="py-2 px-2.5">Factor SHAP Principal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {criticalSectors.slice(0, 40).map((sec: any) => (
                <tr key={sec.cell_id} className="hover:bg-slate-800/40">
                  <td className="py-2 px-2.5 font-mono text-sky-400">{sec.cell_id}</td>
                  <td className="py-2 px-2.5 text-slate-200">
                    {sec.basin_name} ({sec.district})
                  </td>
                  <td className="py-2 px-2.5">
                    <span
                      className="px-2 py-0.5 rounded text-[11px] font-bold text-slate-950"
                      style={{ backgroundColor: sec.color_hex }}
                    >
                      {sec.level_label} ({(sec.probability * 100).toFixed(1)}%)
                    </span>
                  </td>
                  <td className="py-2 px-2.5 font-mono text-rose-300">
                    {sec.population_approx.toLocaleString()}
                  </td>
                  <td className="py-2 px-2.5 font-mono text-slate-300">{sec.dwellings_count}</td>
                  <td className="py-2 px-2.5 text-slate-300">
                    {sec.educational_institutions} IE / {sec.health_establishments} EESS
                  </td>
                  <td className="py-2 px-2.5 text-slate-300">
                    {sec.roads_km} km / {sec.bridges_count} ptes.
                  </td>
                  <td className="py-2 px-2.5 text-lime-300">{sec.agricultural_area_ha} ha</td>
                  <td className="py-2 px-2.5 text-amber-300">{sec.top_shap_driver}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>

      {/* Tabla 4.2: Exposición Territorial Comparativa Agregada por Cuenca Hidrográfica */}
      {byBasin.length > 0 && (
        <ScientificFigureCard
          figureNumber="Tabla 4.2"
          isTable={true}
          title="Exposición Territorial y Demográfica Comparativa por Cuenca Hidrográfica"
          subtitle="Agregación espacial de elementos expuestos en zonas de Susceptibilidad Alta y Muy Alta"
          source="Módulo de Exposición Multicuenca SIPGI-IA"
          units="Habitantes, viviendas, infraestructura y hectáreas"
          exportData={byBasin.map((b: any) => ({
            Codigo_Cuenca: b.basin_code,
            Cuenca_Hidrografica: b.basin_name,
            Departamento: b.department,
            Superficie_Critica_km2: b.high_very_high_area_km2,
            Poblacion_Aprox_Expuesta: b.population_approx,
            Viviendas_Expuestas: b.dwellings_count,
            Colegios_Expuestos: b.educational_institutions,
            Establecimientos_Salud_Expuestos: b.health_establishments,
            Red_Vial_km: b.roads_km,
            Puentes_Expuestos: b.bridges_count,
            Areas_Agricolas_ha: b.agricultural_area_ha,
          }))}
          exportFileName="tabla_4_2_exposicion_por_cuenca"
          technicalInterpretation="Compara la carga de vulnerabilidad física y demográfica entre las 10 cuencas analizadas, normalizando la superficie crítica y sumando los activos expuestos."
          resultsExplanation="Permite a los decisores sectoriales (MTC, MINEDU, MINSA, MIDAGRI) balancear las inversiones de reconstrucción y prevención según la cuenca de mayor afectación."
          didacticGuide="1. Compare las filas para ver qué cuenca concentra más población o vías afectadas. 2. Haga clic en 'Guardar en Excel (.xlsx)' para exportar el cuadro comparativo intercuencas."
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left border-collapse">
              <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 px-2.5">Código</th>
                  <th className="py-2 px-2.5">Cuenca</th>
                  <th className="py-2 px-2.5">Dpto.</th>
                  <th className="py-2 px-2.5">Área Crítica (km²)</th>
                  <th className="py-2 px-2.5">Población</th>
                  <th className="py-2 px-2.5">Viviendas</th>
                  <th className="py-2 px-2.5">Colegios / Salud</th>
                  <th className="py-2 px-2.5">Vías / Puentes</th>
                  <th className="py-2 px-2.5">Agro (ha)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {byBasin.map((b: any) => (
                  <tr key={b.basin_code} className="hover:bg-slate-800/40">
                    <td className="py-2 px-2.5 font-mono text-sky-400 font-bold">{b.basin_code}</td>
                    <td className="py-2 px-2.5 text-slate-200 font-medium">{b.basin_name}</td>
                    <td className="py-2 px-2.5 text-slate-300">{b.department}</td>
                    <td className="py-2 px-2.5 font-mono text-rose-300">{b.high_very_high_area_km2} km²</td>
                    <td className="py-2 px-2.5 font-mono font-bold text-rose-400">{b.population_approx.toLocaleString()}</td>
                    <td className="py-2 px-2.5 font-mono text-slate-300">{b.dwellings_count.toLocaleString()}</td>
                    <td className="py-2 px-2.5 text-slate-300">{b.educational_institutions} IE / {b.health_establishments} EESS</td>
                    <td className="py-2 px-2.5 text-slate-300">{b.roads_km} km / {b.bridges_count} ptes.</td>
                    <td className="py-2 px-2.5 font-mono text-lime-300">{b.agricultural_area_ha.toLocaleString()} ha</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScientificFigureCard>
      )}
    </div>
  );
};

