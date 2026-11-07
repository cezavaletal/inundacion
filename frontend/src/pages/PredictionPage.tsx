import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import {
  FloodCellFeature,
  InteractiveFloodMap,
} from "../components/map/InteractiveFloodMap";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { Play, CloudRain, Compass, Cpu, History, Info } from "lucide-react";

export const PredictionPage: React.FC = () => {
  const [basinFilter, setBasinFilter] = useState<string>("UH-PIURA");
  const [periodLabel, setPeriodLabel] = useState<string>(
    "2025-Q1 (Enero - Abril: Temporada de Lluvias / Escenario El Niño)"
  );
  const [predictionMode, setPredictionMode] = useState<
    "METEOROLOGICAL_OCCURRENCE" | "TERRITORIAL_SUSCEPTIBILITY"
  >("METEOROLOGICAL_OCCURRENCE");
  const [modelKey, setModelKey] = useState<string>("");
  const [precipMultiplier, setPrecipMultiplier] = useState<number>(1.15);
  const [max24hOverride, setMax24hOverride] = useState<string>("");
  const [apiOverride, setApiOverride] = useState<string>("");

  const [predictionResult, setPredictionResult] = useState<any | null>(null);
  const [historyList, setHistoryList] = useState<any[]>([]);
  const [modelsCatalog, setModelsCatalog] = useState<any[]>([]);
  const [selectedCell, setSelectedCell] = useState<FloodCellFeature | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const executeModelRun = () => {
    setRunning(true);
    setError(null);
    const payload: Record<string, any> = {
      basin_filter: basinFilter,
      period_label: periodLabel,
      prediction_mode: predictionMode,
      model_key: modelKey || undefined,
      precipitation_multiplier: precipMultiplier,
    };
    if (max24hOverride.trim() !== "") {
      payload.precip_max_24h_override = Number(max24hOverride);
    }
    if (apiOverride.trim() !== "") {
      payload.antecedent_api_override = Number(apiOverride);
    }

    Promise.all([
      apiRequest("/predictions/run", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
      apiRequest("/predictions/history"),
      modelsCatalog.length > 0 ? Promise.resolve({ models: modelsCatalog }) : apiRequest("/models"),
    ])
      .then(([predRes, histRes, modRes]) => {
        setPredictionResult(predRes);
        setHistoryList(histRes);
        if (modRes?.models) setModelsCatalog(modRes.models);
        if (predRes.cells && predRes.cells.length > 0) {
          // Seleccionar celda con mayor probabilidad por defecto para mostrar su SHAP local
          const sorted = [...predRes.cells].sort(
            (a: FloodCellFeature, b: FloodCellFeature) => b.probability - a.probability
          );
          setSelectedCell(sorted[0]);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setRunning(false));
  };

  useEffect(() => {
    executeModelRun();
  }, []);

  const pm = predictionResult?.prediction_metadata;
  const cells: FloodCellFeature[] = predictionResult?.cells || [];

  const localShapChartOption = selectedCell?.top_shap_contributors
    ? {
        tooltip: { trigger: "axis" as const },
        grid: { left: "30%", right: "10%", top: "10%", bottom: "14%" },
        xAxis: {
          type: "value" as const,
          name: "Contribución Aditiva SHAP (Δ Log-Odds / Probabilidad)",
          axisLabel: { color: "#cbd5e1" },
          splitLine: { lineStyle: { color: "#1e293b" } },
        },
        yAxis: {
          type: "category" as const,
          data: [...selectedCell.top_shap_contributors]
            .reverse()
            .map((s) => `${s.label} (${s.raw_value} ${s.unit})`),
          axisLabel: { color: "#e2e8f0", fontSize: 11 },
        },
        series: [
          {
            type: "bar" as const,
            data: [...selectedCell.top_shap_contributors].reverse().map((s) => ({
              value: s.shap_contribution,
              itemStyle: {
                color: s.shap_contribution >= 0 ? "#ef4444" : "#10b981",
              },
            })),
            barMaxWidth: 28,
          },
        ],
      }
    : undefined;

  return (
    <div className="space-y-6">
      {/* Panel de Configuración y Ejecución del Modelo Predictivo (Sección 4.3) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Cpu className="w-5 h-5 text-blue-400" />
              Módulo de Predicción Geoespacial y Simulación de Escenarios Climáticos
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Diferencia explícitamente las predicciones de <strong>Susceptibilidad Territorial</strong>{" "}
              (factores condicionantes estáticos) de las predicciones de{" "}
              <strong>Ocurrencia bajo Condiciones Meteorológicas</strong> (amenaza dinámica).
            </p>
          </div>
          <button
            type="button"
            disabled={running}
            onClick={executeModelRun}
            className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-bold rounded-lg shadow transition"
          >
            <Play className="w-4 h-4" />
            {running ? "Ejecutando Modelo de IA..." : "Ejecutar Modelo Predictivo"}
          </button>
        </div>

        {error && (
          <div className="p-3 bg-red-950/60 border border-red-800 rounded-lg text-xs text-red-200">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-3.5 text-xs">
          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              1. Región / Cuenca Hidrográfica
            </label>
            <select
              value={basinFilter}
              onChange={(e) => setBasinFilter(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
            >
              <option value="TODAS">Nacional (10 Cuencas Piloto)</option>
              <option value="UH-PIURA">Cuenca del Río Piura (Piura)</option>
              <option value="UH-TUMBES">Cuenca del Río Tumbes (Tumbes)</option>
              <option value="UH-CHANCAY">Cuenca Chancay-Lambayeque (Lambayeque)</option>
              <option value="UH-MOCHE">Cuenca del Río Moche (La Libertad)</option>
              <option value="UH-RIMAC">Cuenca del Río Rímac y Lurín (Lima)</option>
              <option value="UH-HUALLAGA">Cuenca del Río Huallaga (San Martín)</option>
              <option value="UH-AMAZONAS">Confluencia Marañón-Ucayali (Loreto)</option>
              <option value="UH-CHILI">Cuenca Quilca-Chili (Arequipa)</option>
              <option value="UH-VILCANOTA">Cuenca Vilcanota-Urubamba (Cusco)</option>
              <option value="UH-RAMIS">Cuenca del Río Ramis - Titicaca (Puno)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              2. Tipo de Predicción (Target)
            </label>
            <select
              value={predictionMode}
              onChange={(e) => setPredictionMode(e.target.value as any)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
            >
              <option value="METEOROLOGICAL_OCCURRENCE">
                Ocurrencia bajo Escenario Meteorológico (Amenaza)
              </option>
              <option value="TERRITORIAL_SUSCEPTIBILITY">
                Susceptibilidad Territorial Intrínseca (Estática)
              </option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              3. Algoritmo de IA / Modelo
            </label>
            <select
              value={modelKey}
              onChange={(e) => setModelKey(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
            >
              <option value="">Modelo Campeón Activo (Automático)</option>
              {modelsCatalog.map((m) => (
                <option key={m.model_key} value={m.model_key}>
                  {m.display_name} (PR-AUC: {m.metrics_test.pr_auc})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              4. Periodo de Análisis
            </label>
            <select
              value={periodLabel}
              onChange={(e) => setPeriodLabel(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
            >
              <option value="2025-Q1 (Enero - Abril: Temporada de Lluvias / Escenario El Niño)">
                2025-Q1 (Temporada de Lluvias / FEN)
              </option>
              <option value="2024-Q1 (Enero - Marzo: Periodo Húmedo Estacional)">
                2024-Q1 (Periodo Húmedo Estacional)
              </option>
              <option value="2023-Marzo (Episodio Extremo Ciclón Yaku)">
                2023-Marzo (Episodio Ciclón Yaku)
              </option>
              <option value="Escenario Sintético Retorno 50 Años">
                Escenario Hidrológico Extremo (T = 50 años)
              </option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              5. Factor de Lluvia ({Math.round(precipMultiplier * 100)}%)
            </label>
            <input
              type="range"
              min={0.5}
              max={2.5}
              step={0.05}
              value={precipMultiplier}
              onChange={(e) => setPrecipMultiplier(Number(e.target.value))}
              className="w-full accent-blue-500 mt-2"
            />
            <div className="flex justify-between text-[10px] text-slate-400">
              <span>50% (Seco)</span>
              <span>100%</span>
              <span>250% (FEN Extremo)</span>
            </div>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              6. Lluvia Máx 24h Fija (Opcional mm)
            </label>
            <input
              type="number"
              placeholder="Ej. 125 mm"
              value={max24hOverride}
              onChange={(e) => setMax24hOverride(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
            />
          </div>
        </div>

        {/* Metadatos de Trazabilidad de la Predicción (Fecha, Modelo, Versión, Parámetros y Fuente) */}
        {pm && (
          <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2 text-xs">
            <div>
              <span className="text-slate-400 block">Código / Fecha:</span>
              <strong className="text-sky-300 font-mono">
                {pm.prediction_code || "ACTIVA"} ({new Date(pm.executed_at).toLocaleTimeString()})
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Modelo y Versión:</span>
              <strong className="text-slate-100">
                {pm.model_display_name} ({pm.model_version})
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Modo Predictivo:</span>
              <strong className="text-amber-300">
                {pm.prediction_mode === "METEOROLOGICAL_OCCURRENCE"
                  ? "Ocurrencia Meteorológica"
                  : "Susceptibilidad Territorial"}
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Origen de Datos:</span>
              <strong className="text-emerald-300">{pm.data_origin}</strong>
            </div>
            <div>
              <span className="text-slate-400 block">Celdas Evaluadas:</span>
              <strong className="text-slate-100">
                {pm.total_cells_evaluated} ({pm.total_area_km2} km²)
              </strong>
            </div>
            <div>
              <span className="text-slate-400 block">Sectores Alto / Muy Alto:</span>
              <strong className="text-rose-400">
                {pm.high_and_very_high_cells} celdas ({pm.high_and_very_high_area_km2} km²)
              </strong>
            </div>
          </div>
        )}
      </div>

      {/* Mapa de Resultados + Explicabilidad SHAP de la Celda Seleccionada */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <InteractiveFloodMap
          cells={cells}
          selectedCell={selectedCell}
          onSelectCell={setSelectedCell}
          showRivers={false}
          showHistoricalEvents={false}
          title={`Resultado Cartográfico de Predicción — ${pm?.basin_filter || basinFilter}`}
        />

        <ScientificFigureCard
          figureNumber="Figura 3.1"
          title={`Explicabilidad Local SHAP — Celda ${selectedCell?.cell_id || ""}`}
          subtitle={
            selectedCell
              ? `${selectedCell.basin_name} (${selectedCell.district}) — Probabilidad: ${(
                  selectedCell.probability * 100
                ).toFixed(1)}% [${selectedCell.level_label}]`
              : "Seleccione una celda en el mapa"
          }
          source={`Motor SHAP sobre ${pm?.model_display_name || "Modelo Activo"}`}
          units="Contribución aditiva SHAP (phi_j)"
          chartOption={localShapChartOption}
          exportData={selectedCell?.top_shap_contributors?.map((s) => ({
            Celda_ID: selectedCell.cell_id,
            Cuenca: selectedCell.basin_name,
            Distrito: selectedCell.district,
            Variable: s.variable,
            Etiqueta_Variable: s.label,
            Valor_Observado: s.raw_value,
            Unidad_Medida: s.unit,
            Contribucion_Aditiva_SHAP: s.shap_contribution,
            Sentido_Impacto: s.shap_contribution >= 0 ? "Aumenta Probabilidad (+)" : "Disminuye Probabilidad (-)",
          }))}
          exportFileName={`shap_local_${selectedCell?.cell_id || "celda"}`}
          technicalInterpretation="Los valores SHAP positivos (barras rojas) representan variables locales que impulsan la probabilidad de inundación por encima del valor base nacional, mientras que los valores negativos (barras verdes) atenúan la susceptibilidad en esa celda."
          resultsExplanation="Permite al analista de riesgos justificar técnicamente ante autoridades locales por qué un sector específico fue clasificado en nivel Alto o Muy Alto, identificando si el detonante fue lluvia pluvial, pendiente plana o proximidad al río."
          didacticGuide="1. Las barras rojas indican factores que empujan la probabilidad hacia arriba (mayor riesgo). 2. Las barras verdes indican factores que reducen el riesgo en esta celda específica. 3. El valor numérico representa la magnitud aditiva SHAP (phi_j) en unidades de probabilidad/log-odds."
          limitations="La suma de contribuciones SHAP locales más el valor base (expected value) reconstruye exactamente la predicción del modelo para la celda seleccionada."
        />
      </div>

      {/* Tabla 3.2: Clasificación Espacial y Probabilidades de las Celdas en la Simulación Activa */}
      {cells.length > 0 && (
        <ScientificFigureCard
          figureNumber="Tabla 3.2"
          isTable={true}
          title={`Inventario y Clasificación Espacial de Celdas Evaluadas — Corrida ${pm?.prediction_code || "Activa"}`}
          subtitle={`Cuenca: ${pm?.basin_filter || basinFilter} | Total Celdas: ${cells.length} | Modo: ${pm?.prediction_mode || predictionMode}`}
          source="Inferencia Operacional SIPGI-IA"
          units="Probabilidad [0, 1] y 5 niveles normativos"
          exportData={cells.map((c) => ({
            Codigo_Celda: c.cell_id,
            Cuenca_Hidrografica: c.basin_name,
            Departamento: c.department,
            Provincia: c.province,
            Distrito: c.district,
            Latitud_WGS84: c.center_lat,
            Longitud_WGS84: c.center_lon,
            Nivel_Susceptibilidad: c.susceptibility_level,
            Etiqueta_Normativa: c.level_label,
            Probabilidad_Predicha_Pct: Number((c.probability * 100).toFixed(2)),
            Elevacion_msnm: c.elevation_m,
            Pendiente_Grados: c.slope_deg,
            Indice_Humedad_TWI: c.twi,
            Distancia_Rio_m: c.dist_river_m,
            Lluvia_Max_24h_mm: c.precip_max_24h_mm,
            Factor_SHAP_Dominante: c.top_shap_contributors?.[0]
              ? `${c.top_shap_contributors[0].label} (${c.top_shap_contributors[0].raw_value} ${c.top_shap_contributors[0].unit})`
              : "N/A",
          }))}
          exportFileName={`tabla_3_2_celdas_prediccion_${pm?.prediction_code || "activa"}`}
          technicalInterpretation="Estructura tabular completa de la inferencia espacial. Cada fila representa una unidad geográfica de análisis con sus atributos topoclimáticos y la probabilidad calibrada mediante el modelo de IA seleccionado."
          resultsExplanation="Permite a los analistas filtrar y ordenar las celdas de mayor probabilidad para priorizar inspecciones de campo y emisión de alertas tempranas."
          didacticGuide="1. La tabla está ordenada por probabilidad de inundación. 2. Observe la columna 'Nivel Normativo': las celdas en nivel Muy Alto y Alto requieren atención inmediata. 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar todas las celdas con sus coordenadas y atributos."
        >
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs text-left border-collapse">
              <thead className="sticky top-0 bg-slate-950 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 px-2.5">Celda</th>
                  <th className="py-2 px-2.5">Distrito / Cuenca</th>
                  <th className="py-2 px-2.5">Probabilidad</th>
                  <th className="py-2 px-2.5">Nivel Normativo</th>
                  <th className="py-2 px-2.5">Elevación (m)</th>
                  <th className="py-2 px-2.5">Pendiente</th>
                  <th className="py-2 px-2.5">TWI</th>
                  <th className="py-2 px-2.5">Dist. Río (m)</th>
                  <th className="py-2 px-2.5">Lluvia 24h</th>
                  <th className="py-2 px-2.5">Factor SHAP Principal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {cells.slice(0, 50).map((c) => (
                  <tr
                    key={c.cell_id}
                    onClick={() => setSelectedCell(c)}
                    className={`cursor-pointer transition ${
                      selectedCell?.cell_id === c.cell_id ? "bg-blue-950/40" : "hover:bg-slate-800/40"
                    }`}
                  >
                    <td className="py-2 px-2.5 font-mono text-sky-400 font-bold">{c.cell_id}</td>
                    <td className="py-2 px-2.5 text-slate-200">
                      {c.district} ({c.basin_name})
                    </td>
                    <td className="py-2 px-2.5 font-mono font-bold text-white">
                      {(c.probability * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 px-2.5">
                      <span
                        className="px-2 py-0.5 rounded text-[11px] font-bold text-slate-950"
                        style={{ backgroundColor: c.color_hex }}
                      >
                        {c.level_label}
                      </span>
                    </td>
                    <td className="py-2 px-2.5 font-mono text-slate-300">{c.elevation_m} m</td>
                    <td className="py-2 px-2.5 font-mono text-slate-300">{c.slope_deg}°</td>
                    <td className="py-2 px-2.5 font-mono text-emerald-400">{c.twi}</td>
                    <td className="py-2 px-2.5 font-mono text-slate-300">{c.dist_river_m} m</td>
                    <td className="py-2 px-2.5 font-mono text-amber-300">{c.precip_max_24h_mm} mm</td>
                    <td className="py-2 px-2.5 text-slate-300">
                      {c.top_shap_contributors?.[0]?.label || "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScientificFigureCard>
      )}

      {/* Historial de Ejecuciones del Módulo de Predicción */}
      <ScientificFigureCard
        figureNumber="Tabla 3.1"
        isTable={true}
        title="Historial de Predicciones Ejecutadas y Trazabilidad de Parámetros"
        subtitle="Registro auditable de simulaciones espaciales y escenarios climáticos"
        source="Base de Datos Operacional SIPGI-IA"
        units="Celdas y km² por corrida"
        exportData={historyList.map((h: any) => ({
          Codigo_Prediccion: h.prediction_code,
          Modelo_Utilizado: h.model_display_name,
          Modo_Predictivo: h.prediction_mode,
          Ambito_Cuenca: h.basin_filter,
          Total_Celdas: h.total_cells,
          Superficie_Total_km2: h.total_area_km2,
          Celdas_Alto_MuyAlto: h.high_very_high_cells,
          Area_Alto_MuyAlto_km2: h.high_very_high_area_km2,
          Usuario_Responsable: h.executed_by,
          Fecha_Ejecucion: h.created_at,
        }))}
        exportFileName="tabla_3_1_historial_predicciones"
        technicalInterpretation="Cada predicción almacena el identificador del modelo, su versión, el modo de análisis (susceptibilidad territorial vs. ocurrencia meteorológica) y los multiplicadores climáticos aplicados."
        resultsExplanation="Garantiza la trazabilidad científica de cada simulación climática para auditorías del Sistema Nacional de Gestión del Riesgo de Desastres (SINAGERD)."
        didacticGuide="1. Cada fila representa una corrida predictiva ejecutada. 2. Compare las columnas 'Total Celdas' y 'Alto + Muy Alto' para cuantificar la severidad territorial del escenario evaluado. 3. Descargue el historial completo en Excel con el botón superior."
      >
        <div className="overflow-x-auto max-h-64">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-3">Código</th>
                <th className="py-2 px-3">Modelo Utilizado</th>
                <th className="py-2 px-3">Modo</th>
                <th className="py-2 px-3">Ámbito / Cuenca</th>
                <th className="py-2 px-3">Celdas (Área)</th>
                <th className="py-2 px-3">Alto + Muy Alto</th>
                <th className="py-2 px-3">Usuario</th>
                <th className="py-2 px-3">Fecha / Hora</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {historyList.map((h: any) => (
                <tr key={h.prediction_code} className="hover:bg-slate-800/40">
                  <td className="py-2 px-3 font-mono text-sky-400">{h.prediction_code}</td>
                  <td className="py-2 px-3 text-slate-200">{h.model_display_name}</td>
                  <td className="py-2 px-3 text-amber-300">{h.prediction_mode}</td>
                  <td className="py-2 px-3 text-slate-300">{h.basin_filter}</td>
                  <td className="py-2 px-3 text-slate-300">
                    {h.total_cells} ({h.total_area_km2} km²)
                  </td>
                  <td className="py-2 px-3 font-bold text-rose-400">
                    {h.high_very_high_cells} ({h.high_very_high_area_km2} km²)
                  </td>
                  <td className="py-2 px-3 text-slate-400">{h.executed_by}</td>
                  <td className="py-2 px-3 text-slate-400">
                    {h.created_at ? new Date(h.created_at).toLocaleString() : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>
    </div>
  );
};

