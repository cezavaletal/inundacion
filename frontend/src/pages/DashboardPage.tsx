import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import {
  Activity,
  AlertTriangle,
  Award,
  Calendar,
  Cpu,
  Database,
  Layers,
  MapPin,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";

interface DashboardPageProps {
  onNavigateModule: (moduleKey: string) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigateModule }) => {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    apiRequest("/dashboard/summary")
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 text-center text-slate-300">
        Cargando indicadores ejecutivos y métricas geoespaciales del territorio peruano...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-6 bg-red-950/50 border border-red-800 rounded-xl text-red-200">
        Error al cargar el Dashboard Ejecutivo: {error}
      </div>
    );
  }

  const {
    kpis,
    active_ai_model,
    surface_by_susceptibility_level,
    exposure_distribution,
    temporal_evolution,
    basin_summary,
    top_shap_variables,
  } = data;

  const surfaceChartOption = {
    tooltip: { trigger: "axis" as const },
    legend: {
      data: ["Superficie (km²)", "Cantidad de Celdas"],
      textStyle: { color: "#cbd5e1" },
    },
    grid: { left: "8%", right: "8%", bottom: "12%", top: "16%", containLabel: true },
    xAxis: {
      type: "category" as const,
      data: surface_by_susceptibility_level.map((s: any) => `${s.level}. ${s.label}`),
      axisLabel: { color: "#cbd5e1", fontSize: 11 },
    },
    yAxis: [
      {
        type: "value" as const,
        name: "Superficie (km²)",
        nameTextStyle: { color: "#94a3b8" },
        axisLabel: { color: "#94a3b8" },
        splitLine: { lineStyle: { color: "#1e293b" } },
      },
      {
        type: "value" as const,
        name: "Celdas",
        nameTextStyle: { color: "#94a3b8" },
        axisLabel: { color: "#94a3b8" },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "Superficie (km²)",
        type: "bar" as const,
        data: surface_by_susceptibility_level.map((s: any) => ({
          value: s.area_km2,
          itemStyle: { color: s.color_hex },
        })),
        barMaxWidth: 42,
      },
      {
        name: "Cantidad de Celdas",
        type: "line" as const,
        yAxisIndex: 1,
        data: surface_by_susceptibility_level.map((s: any) => s.cells_count),
        itemStyle: { color: "#38bdf8" },
        lineStyle: { width: 2.5 },
      },
    ],
  };

  const temporalChartOption = {
    tooltip: { trigger: "axis" as const },
    legend: {
      data: ["Eventos de Inundación", "Precipitación Máx. 24h Media (mm)", "API-15 Antecedente (mm)"],
      textStyle: { color: "#cbd5e1" },
    },
    grid: { left: "7%", right: "7%", bottom: "12%", top: "16%", containLabel: true },
    xAxis: {
      type: "category" as const,
      data: temporal_evolution.map((t: any) => String(t.year)),
      axisLabel: { color: "#cbd5e1" },
    },
    yAxis: [
      {
        type: "value" as const,
        name: "N° Eventos",
        nameTextStyle: { color: "#94a3b8" },
        axisLabel: { color: "#94a3b8" },
        splitLine: { lineStyle: { color: "#1e293b" } },
      },
      {
        type: "value" as const,
        name: "Lámina Pluvial (mm)",
        nameTextStyle: { color: "#94a3b8" },
        axisLabel: { color: "#94a3b8" },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "Eventos de Inundación",
        type: "bar" as const,
        data: temporal_evolution.map((t: any) => t.flood_events_count),
        itemStyle: { color: "#ef4444" },
        barMaxWidth: 36,
      },
      {
        name: "Precipitación Máx. 24h Media (mm)",
        type: "line" as const,
        yAxisIndex: 1,
        data: temporal_evolution.map((t: any) => t.mean_precip_max_24h_mm),
        itemStyle: { color: "#38bdf8" },
      },
      {
        name: "API-15 Antecedente (mm)",
        type: "line" as const,
        yAxisIndex: 1,
        data: temporal_evolution.map((t: any) => t.mean_api_15_mm),
        itemStyle: { color: "#f59e0b" },
      },
    ],
  };

  return (
    <div className="space-y-6">
      {/* Banner de Trazabilidad del Origen de Datos (Sección 7 de PLAN.md) */}
      <div className="bg-amber-950/40 border border-amber-700/70 rounded-xl p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 text-xs md:text-sm text-amber-200">
          <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0" />
          <div>
            <span className="font-bold uppercase tracking-wider mr-2 px-2 py-0.5 bg-amber-900/80 rounded text-amber-100">
              Origen Activo: {kpis.data_origin}
            </span>
            <span>{kpis.data_disclaimer}</span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onNavigateModule("datasets")}
          className="px-3 py-1.5 text-xs font-semibold bg-amber-800/70 hover:bg-amber-700 text-amber-100 rounded-lg border border-amber-600 transition"
        >
          Gestionar / Conectar Datasets Reales
        </button>
      </div>

      {/* Tarjetas de Indicadores Ejecutivos (Sección 4.1) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
            <span>Eventos Históricos Registrados</span>
            <Activity className="w-4 h-4 text-rose-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">{kpis.total_historical_events}</div>
          <div className="text-xs text-slate-400 mt-1">
            Estructura calibrada SINPAD-INDECI (10 cuencas)
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
            <span>Zonas Geoespaciales Analizadas</span>
            <MapPin className="w-4 h-4 text-sky-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">
            {kpis.total_analyzed_zones} celdas ({kpis.total_surface_km2} km²)
          </div>
          <div className="text-xs text-emerald-400 mt-1">
            10 Cuencas Hidrográficas Piloto del Perú
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
            <span>Superficie Alta y Muy Alta Susceptibilidad</span>
            <ShieldAlert className="w-4 h-4 text-orange-400" />
          </div>
          <div className="text-2xl font-bold text-orange-400">
            {kpis.high_and_very_high_surface_km2} km²
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {kpis.high_and_very_high_zones_count} sectores críticos identificados
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
            <span>Predicciones Generadas & Actualización</span>
            <Calendar className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">
            {kpis.predictions_generated_count} ejecuciones
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Última act.: {new Date(kpis.last_dataset_update).toLocaleDateString()}
          </div>
        </div>
      </div>

      {/* Tarjeta Destacada del Modelo de IA Actualmente Activo */}
      <div className="bg-gradient-to-r from-slate-900 via-blue-950/40 to-slate-900 border border-blue-800/60 rounded-xl p-5 shadow-lg">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1 max-w-3xl">
            <div className="flex items-center gap-2">
              <Cpu className="w-5 h-5 text-blue-400" />
              <span className="text-xs font-bold uppercase tracking-wider text-blue-300">
                Modelo de Inteligencia Artificial Actualmente Activo en Producción
              </span>
              <span className="px-2 py-0.5 text-xs bg-emerald-950 text-emerald-300 border border-emerald-700 rounded">
                Versión {active_ai_model.version}
              </span>
            </div>
            <h2 className="text-lg font-bold text-white">{active_ai_model.display_name}</h2>
            <p className="text-xs text-slate-300 leading-relaxed">
              {active_ai_model.selection_justification}
            </p>
          </div>

          <div className="grid grid-cols-3 sm:grid-cols-5 gap-2.5 text-center">
            <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2">
              <div className="text-[11px] text-slate-400">Recall (Sensib.)</div>
              <div className="text-base font-bold text-emerald-400">
                {(active_ai_model.metrics_test.recall * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2">
              <div className="text-[11px] text-slate-400">AUC-PR</div>
              <div className="text-base font-bold text-sky-400">
                {active_ai_model.metrics_test.pr_auc.toFixed(4)}
              </div>
            </div>
            <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2">
              <div className="text-[11px] text-slate-400">AUC-ROC</div>
              <div className="text-base font-bold text-indigo-400">
                {active_ai_model.metrics_test.roc_auc.toFixed(4)}
              </div>
            </div>
            <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2">
              <div className="text-[11px] text-slate-400">F1-Score</div>
              <div className="text-base font-bold text-amber-400">
                {active_ai_model.metrics_test.f1_score.toFixed(4)}
              </div>
            </div>
            <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2">
              <div className="text-[11px] text-slate-400">Accuracy</div>
              <div className="text-base font-bold text-slate-200">
                {(active_ai_model.metrics_test.accuracy * 100).toFixed(1)}%
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Figuras Científicas del Dashboard */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ScientificFigureCard
          figureNumber="Figura 1.1"
          title="Superficie Territorial Clasificada por Nivel de Susceptibilidad a Inundaciones"
          subtitle="Distribución en los 5 niveles normativos sobre las 10 cuencas piloto del Perú"
          source="Modelo Activo SIPGI-IA sobre grilla geoespacial multicuenca (EPSG:4326)"
          units="km² y número de unidades espaciales"
          chartOption={surfaceChartOption}
          exportData={surface_by_susceptibility_level.map((s: any) => ({
            Nivel_Susceptibilidad: s.level,
            Clasificacion_Normativa: s.label,
            Superficie_km2: s.area_km2,
            Porcentaje_Territorial: s.percentage_pct,
            Cantidad_Celdas: s.cells_count,
            Color_Hex: s.color_hex,
          }))}
          exportFileName="figura_1_1_superficie_susceptibilidad"
          technicalInterpretation="Los niveles Alto (Nivel 4) y Muy Alto (Nivel 5) concentran las llanuras aluviales bajas, terrazas inundables y sectores con elevado Índice Topográfico de Humedad (TWI > 11.5) y proximidad a cauces de orden Strahler superior."
          resultsExplanation="Permite priorizar la asignación presupuestal de defensas ribereñas y drenaje pluvial en las celdas clasificadas en los niveles 4 y 5 (Alto y Muy Alto)."
          didacticGuide="1. Observe las barras de color: la barra roja (Nivel 5: Muy Alto) y naranja (Nivel 4: Alto) señalan los sectores territoriales de mayor peligro. 2. La línea azul graficada en el eje derecho cuantifica el total de celdas celulares en cada nivel. 3. Use el botón 'PNG 300 DPI' o 'Excel (.xlsx)' para guardar los gráficos y datos."
          limitations="La clasificación refleja susceptibilidad y amenaza hidrometeorológica; para estimar pérdida económica directa debe cruzarse con fragilidad estructural."
        />

        <ScientificFigureCard
          figureNumber="Figura 1.2"
          title="Evolución Temporal de Eventos de Inundación y Precipitación Antecedente"
          subtitle="Comparativa interanual incluyendo episodios extremos (El Niño Costero / Ciclón Yaku)"
          source="SENAMHI (PISCO) e INDECI (SINPAD) — Adaptador SIPGI-IA"
          units="Eventos registrados y milímetros de lluvia (mm)"
          chartOption={temporalChartOption}
          exportData={temporal_evolution.map((t: any) => ({
            Ano_Historico: t.year,
            Eventos_Inundacion_Registrados: t.flood_events_count,
            Precipitacion_Max_24h_Media_mm: t.mean_precip_max_24h_mm,
            Indice_Humedad_Antecedente_API15_mm: t.mean_api_15_mm,
          }))}
          exportFileName="figura_1_2_evolucion_temporal_inundaciones"
          technicalInterpretation="Se observa una fuerte covarianza positiva entre los picos de precipitación máxima en 24h, la humedad antecedente acumulada de 15 días (API-15) y el número de celdas afectadas por desborde y anegamiento."
          resultsExplanation="Los años con anomalías térmicas marinas positivas y fenómenos de El Niño triplican la incidencia de inundaciones respecto a periodos climáticos neutros."
          didacticGuide="1. Las barras rojas indican la frecuencia anual de desbordes registrados en SINPAD. 2. La línea celeste (Lluvia 24h) y ámbar (API-15) revelan cómo las lluvias intensas sobre suelo saturado detonan inundaciones catastróficas. 3. Descargue la figura en SVG vectorial para informes ejecutivos."
          limitations="Los registros históricos de INDECI dependen del reporte municipal post-emergencia; en zonas remotas de selva puede existir subregistro de desbordes menores."
        />
      </div>

      {/* Resumen de Distribución de Zonas y Elementos de Exposición */}
      <ScientificFigureCard
        figureNumber="Tabla 1.1"
        isTable={true}
        title="Síntesis de Elementos Potencialmente Expuestos en Zonas de Susceptibilidad Alta y Muy Alta"
        subtitle="Cuantificación por superposición espacial en las 10 cuencas analizadas"
        source="Módulo Geoespacial de Exposición SIPGI-IA (CENEPRED SIGRID / INEI / MTC / MINEDU / MINSA)"
        units="Habitantes aprox., viviendas, unidades de infraestructura, km y ha"
        exportData={basin_summary.map((b: any) => ({
          Codigo_Cuenca: b.basin_code,
          Cuenca_Hidrografica: b.basin_name,
          Departamento: b.department,
          Vertiente_Hidrografica: b.watershed_region,
          Superficie_Total_km2: b.total_area_km2,
          Lluvia_Max_24h_mm: b.max_precip_24h_mm,
          TWI_Indice_Humedad_Medio: b.mean_twi,
          Tasa_Afectacion_Territorial_Pct: b.flood_rate_pct,
        }))}
        exportFileName="tabla_1_1_resumen_cuencas_exposicion"
        technicalInterpretation="La exposición en zonas de susceptibilidad Alta y Muy Alta afecta tanto a infraestructura vial lineal como a equipamiento urbano crítico en fondos de valle y planicies costeras."
        resultsExplanation="Permite a los Gobiernos Regionales (GORE) identificar qué cuencas concentran mayor vulnerabilidad para asignar fondos del Programa Presupuestal 0068 (PREVAED)."
        didacticGuide="1. La primera columna lista las 10 cuencas hidrográficas piloto del Perú. 2. Observe la columna 'Tasa Afectación (%)' para detectar las cuencas con mayor porcentaje de territorio susceptible. 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar el libro oficial completo."
        limitations="Las estimaciones poblacionales se derivan de densidad rasterizada y no deben presentarse como empadronamiento censal exacto."
      >
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3 mb-4">
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Población Aprox.</div>
            <div className="text-lg font-bold text-rose-400">
              {exposure_distribution.population_approx.toLocaleString()}
            </div>
            <div className="text-[10px] text-amber-400">Est. rasterizada</div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Viviendas</div>
            <div className="text-lg font-bold text-orange-400">
              {exposure_distribution.dwellings_count.toLocaleString()}
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Inst. Educativas</div>
            <div className="text-lg font-bold text-sky-400">
              {exposure_distribution.educational_institutions}
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Estab. de Salud</div>
            <div className="text-lg font-bold text-emerald-400">
              {exposure_distribution.health_establishments}
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Carreteras</div>
            <div className="text-lg font-bold text-indigo-400">
              {exposure_distribution.roads_km} km
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Puentes</div>
            <div className="text-lg font-bold text-purple-400">
              {exposure_distribution.bridges_count}
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Infraest. Crítica</div>
            <div className="text-lg font-bold text-yellow-400">
              {exposure_distribution.critical_infrastructure_count}
            </div>
          </div>
          <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400">Áreas Agrícolas</div>
            <div className="text-lg font-bold text-lime-400">
              {exposure_distribution.agricultural_area_ha.toLocaleString()} ha
            </div>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 bg-slate-950/60">
                <th className="py-2 px-3">Código Cuenca</th>
                <th className="py-2 px-3">Cuenca Hidrográfica</th>
                <th className="py-2 px-3">Departamento</th>
                <th className="py-2 px-3">Vertiente</th>
                <th className="py-2 px-3">Superficie (km²)</th>
                <th className="py-2 px-3">Lluvia Máx 24h (mm)</th>
                <th className="py-2 px-3">TWI Medio</th>
                <th className="py-2 px-3">Tasa Afectación (%)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {basin_summary.map((b: any) => (
                <tr key={b.basin_code} className="hover:bg-slate-800/40">
                  <td className="py-2 px-3 font-mono text-sky-400">{b.basin_code}</td>
                  <td className="py-2 px-3 font-medium text-slate-200">{b.basin_name}</td>
                  <td className="py-2 px-3 text-slate-300">{b.department}</td>
                  <td className="py-2 px-3 text-slate-400">{b.watershed_region}</td>
                  <td className="py-2 px-3 text-slate-300">{b.total_area_km2}</td>
                  <td className="py-2 px-3 text-sky-300">{b.max_precip_24h_mm} mm</td>
                  <td className="py-2 px-3 text-slate-300">{b.mean_twi}</td>
                  <td className="py-2 px-3 font-bold text-orange-400">{b.flood_rate_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>

      {/* Tabla 1.2: Matriz Cuantitativa de Elementos Expuestos por Categoría Territorial */}
      <ScientificFigureCard
        figureNumber="Tabla 1.2"
        isTable={true}
        title="Matriz Cuantitativa de Elementos Expuestos por Categoría Territorial y Social"
        subtitle="Consolidado nacional de activos e infraestructura en celdas de Susceptibilidad Alta y Muy Alta"
        source="CENEPRED (SIGRID) / INEI / MINEDU / MINSA / MTC / MIDAGRI"
        units="Unidades físicas, kilómetros lineales y hectáreas"
        exportData={[
          {
            Categoria: "Población Potencialmente Expuesta",
            Magnitud_Estimada: exposure_distribution.population_approx,
            Unidad_Medida: "Habitantes",
            Fuente_Oficial: "INEI / Grilla Raster de Densidad CENEPRED",
            Nivel_Criticidad: "Muy Alto",
          },
          {
            Categoria: "Parque Habitacional / Viviendas",
            Magnitud_Estimada: exposure_distribution.dwellings_count,
            Unidad_Medida: "Unidades habitacionales",
            Fuente_Oficial: "Censo Nacional de Vivienda INEI",
            Nivel_Criticidad: "Muy Alto",
          },
          {
            Categoria: "Infraestructura Educativa (Colegios)",
            Magnitud_Estimada: exposure_distribution.educational_institutions,
            Unidad_Medida: "Locales escolares",
            Fuente_Oficial: "MINEDU (Censo Educativo ESCALE)",
            Nivel_Criticidad: "Crítico",
          },
          {
            Categoria: "Establecimientos de Salud",
            Magnitud_Estimada: exposure_distribution.health_establishments,
            Unidad_Medida: "Hospitales / Centros y Puestos de Salud",
            Fuente_Oficial: "MINSA (Registro Nacional de IPRESS)",
            Nivel_Criticidad: "Crítico / Vital",
          },
          {
            Categoria: "Red Vial Nacional, Departamental y Vecinal",
            Magnitud_Estimada: exposure_distribution.roads_km,
            Unidad_Medida: "Kilómetros (km)",
            Fuente_Oficial: "MTC / PROVÍAS Nacional",
            Nivel_Criticidad: "Estratégico / Conectividad",
          },
          {
            Categoria: "Puentes y Cruces Fluviales",
            Magnitud_Estimada: exposure_distribution.bridges_count,
            Unidad_Medida: "Estructuras de cruce",
            Fuente_Oficial: "MTC / Gobiernos Regionales",
            Nivel_Criticidad: "Crítico / Colapso",
          },
          {
            Categoria: "Infraestructura Crítica (Saneamiento / Energía)",
            Magnitud_Estimada: exposure_distribution.critical_infrastructure_count,
            Unidad_Medida: "Plantas de Tratamiento / Subestaciones",
            Fuente_Oficial: "MVCS / OSINERGMIN",
            Nivel_Criticidad: "Vital / Servicios Básicos",
          },
          {
            Categoria: "Superficie de Producción Agrícola",
            Magnitud_Estimada: exposure_distribution.agricultural_area_ha,
            Unidad_Medida: "Hectáreas (ha)",
            Fuente_Oficial: "MIDAGRI / SIGRID / Copernicus WorldCover",
            Nivel_Criticidad: "Seguridad Alimentaria",
          },
        ]}
        exportFileName="tabla_1_2_distribucion_elementos_expuestos"
        technicalInterpretation="Cuantifica los activos territoriales y sociales intersectados geométricamente con las celdas clasificadas en niveles de susceptibilidad 4 (Alto) y 5 (Muy Alto). Constituye la capa de exposición que, combinada con la fragilidad, define el riesgo total ante inundaciones."
        resultsExplanation="Permite estimar el impacto socioeconómico directo y la demanda esperada de albergues temporales, kits de emergencia médica y rehabilitación de vías de transporte tras episodios pluviales intensos."
        didacticGuide="1. Revise cada una de las 8 categorías territoriales evaluadas. 2. La columna 'Nivel Criticidad' indica el orden de prioridad para planes de contingencia municipal. 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar este balance cuantitativo para su informe institucional."
        limitations="No incluye el costo económico de reposición de activos ni la vulnerabilidad intrínseca de los materiales de construcción de las viviendas."
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Categoría de Activo Territorial</th>
                <th className="py-2.5 px-3">Magnitud Estimada</th>
                <th className="py-2.5 px-3">Unidad de Medida</th>
                <th className="py-2.5 px-3">Fuente Institucional</th>
                <th className="py-2.5 px-3">Nivel de Criticidad</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Población Potencialmente Expuesta</td>
                <td className="py-2 px-3 font-mono font-bold text-rose-400">{exposure_distribution.population_approx.toLocaleString()}</td>
                <td className="py-2 px-3 text-slate-300">Habitantes</td>
                <td className="py-2 px-3 text-slate-400">INEI / CENEPRED</td>
                <td className="py-2 px-3 font-bold text-rose-400">Muy Alto</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Parque Habitacional / Viviendas</td>
                <td className="py-2 px-3 font-mono font-bold text-orange-400">{exposure_distribution.dwellings_count.toLocaleString()}</td>
                <td className="py-2 px-3 text-slate-300">Viviendas</td>
                <td className="py-2 px-3 text-slate-400">INEI</td>
                <td className="py-2 px-3 font-bold text-orange-400">Muy Alto</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Infraestructura Educativa (Colegios)</td>
                <td className="py-2 px-3 font-mono font-bold text-sky-400">{exposure_distribution.educational_institutions}</td>
                <td className="py-2 px-3 text-slate-300">Locales escolares</td>
                <td className="py-2 px-3 text-slate-400">MINEDU (ESCALE)</td>
                <td className="py-2 px-3 font-bold text-amber-400">Crítico</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Establecimientos de Salud</td>
                <td className="py-2 px-3 font-mono font-bold text-emerald-400">{exposure_distribution.health_establishments}</td>
                <td className="py-2 px-3 text-slate-300">EESS / Puestos</td>
                <td className="py-2 px-3 text-slate-400">MINSA (IPRESS)</td>
                <td className="py-2 px-3 font-bold text-emerald-400">Vital</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Red Vial Nacional y Departamental</td>
                <td className="py-2 px-3 font-mono font-bold text-indigo-400">{exposure_distribution.roads_km}</td>
                <td className="py-2 px-3 text-slate-300">Kilómetros (km)</td>
                <td className="py-2 px-3 text-slate-400">MTC / Provías</td>
                <td className="py-2 px-3 font-bold text-indigo-400">Estratégico</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Puentes y Cruces Fluviales</td>
                <td className="py-2 px-3 font-mono font-bold text-purple-400">{exposure_distribution.bridges_count}</td>
                <td className="py-2 px-3 text-slate-300">Unidades</td>
                <td className="py-2 px-3 text-slate-400">MTC / GORE</td>
                <td className="py-2 px-3 font-bold text-purple-400">Crítico</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Infraestructura Crítica (Agua / Energía)</td>
                <td className="py-2 px-3 font-mono font-bold text-yellow-400">{exposure_distribution.critical_infrastructure_count}</td>
                <td className="py-2 px-3 text-slate-300">Plantas / Subestaciones</td>
                <td className="py-2 px-3 text-slate-400">MVCS / Osinergmin</td>
                <td className="py-2 px-3 font-bold text-yellow-400">Vital</td>
              </tr>
              <tr className="hover:bg-slate-800/40">
                <td className="py-2 px-3 font-semibold text-slate-100">Superficie Agrícola</td>
                <td className="py-2 px-3 font-mono font-bold text-lime-400">{exposure_distribution.agricultural_area_ha.toLocaleString()}</td>
                <td className="py-2 px-3 text-slate-300">Hectáreas (ha)</td>
                <td className="py-2 px-3 text-slate-400">MIDAGRI / SIGRID</td>
                <td className="py-2 px-3 font-bold text-lime-400">Alimentario</td>
              </tr>
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>
    </div>
  );
};

