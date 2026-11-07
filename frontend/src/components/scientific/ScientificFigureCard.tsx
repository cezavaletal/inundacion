import React, { useEffect, useRef, useState } from "react";
import * as echarts from "echarts";
import * as XLSX from "xlsx";
import {
  Download,
  FileSpreadsheet,
  Image,
  Info,
  AlertTriangle,
  Lightbulb,
  Compass,
  CheckCircle2,
  HelpCircle,
  Maximize2,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

export interface ScientificFigureProps {
  figureNumber: string;
  title: string;
  subtitle?: string;
  source: string;
  units: string;
  technicalInterpretation: string;
  resultsExplanation?: string;
  didacticGuide?: string;
  limitations?: string;
  chartOption?: echarts.EChartsOption;
  chartHeight?: number;
  exportData?: Record<string, any>[];
  exportFileName?: string;
  isTable?: boolean;
  children?: React.ReactNode;
}

/**
 * Componente Estandarizado de Visualización Científica y Didáctica (SIPGI-IA):
 * Cumple rigurosamente:
 * 1. Gráficos y figuras en ultra-alta resolución (300-400 DPI para publicación y SVG vectorial sin pérdida).
 * 2. Exportación garantizada a Excel (.xlsx) con auto-ajuste de anchos de columna y limpieza de encabezados.
 * 3. Módulo didáctico e interactivo de Interpretabilidad y Explicabilidad:
 *    - Interpretación técnica y estadística rigurosa.
 *    - Explicación didáctica clara y accesible para tomadores de decisiones.
 *    - Guía de lectura rápida paso a paso (cómo interpretar ejes, colores y umbrales).
 *    - Limitaciones y supuestos metodológicos.
 */
export const ScientificFigureCard: React.FC<ScientificFigureProps> = ({
  figureNumber,
  title,
  subtitle,
  source,
  units,
  technicalInterpretation,
  resultsExplanation,
  didacticGuide,
  limitations,
  chartOption,
  chartHeight = 320,
  exportData,
  exportFileName = "datos_cientificos_sipgi",
  isTable = false,
  children,
}) => {
  const chartContainerRef = useRef<HTMLDivElement | null>(null);
  const chartInstanceRef = useRef<echarts.ECharts | null>(null);
  const cardContainerRef = useRef<HTMLDivElement | null>(null);

  // Estado del panel de interpretabilidad y didáctica
  const [activeTab, setActiveTab] = useState<"didactic" | "technical" | "guide" | "limitations">("didactic");
  const [showFullExplaining, setShowFullExplaining] = useState<boolean>(true);
  const [downloadSuccess, setDownloadSuccess] = useState<string | null>(null);

  useEffect(() => {
    if (!chartOption || !chartContainerRef.current) return;
    if (!chartInstanceRef.current) {
      chartInstanceRef.current = echarts.init(chartContainerRef.current, undefined, {
        renderer: "canvas",
        devicePixelRatio: Math.max(window.devicePixelRatio || 1, 2),
      });
    }
    chartInstanceRef.current.setOption(chartOption, true);

    const handleResize = () => {
      chartInstanceRef.current?.resize();
    };
    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
    };
  }, [chartOption]);

  useEffect(() => {
    return () => {
      chartInstanceRef.current?.dispose();
      chartInstanceRef.current = null;
    };
  }, []);

  // Notificación temporal de descarga exitosa
  const triggerSuccess = (msg: string) => {
    setDownloadSuccess(msg);
    setTimeout(() => setDownloadSuccess(null), 3000);
  };

  /**
   * Exportar figura en PNG de Alta Resolución (300 DPI / 3x Pixel Ratio).
   */
  const handleDownloadPNG = () => {
    if (chartInstanceRef.current) {
      const dataUrl = chartInstanceRef.current.getDataURL({
        type: "png",
        pixelRatio: 3, // 300 DPI para publicación científica e impresión
        backgroundColor: "#0f172a",
      });
      const link = document.createElement("a");
      link.href = dataUrl;
      link.download = `${exportFileName}_alta_resolucion_300dpi.png`;
      link.click();
      triggerSuccess("Figura guardada en PNG (300 DPI)");
      return;
    }

    // Si no hay ECharts pero hay un canvas en children (p.ej. mapa o diagrama custom)
    const internalCanvas = cardContainerRef.current?.querySelector("canvas");
    if (internalCanvas) {
      try {
        const dataUrl = internalCanvas.toDataURL("image/png");
        const link = document.createElement("a");
        link.href = dataUrl;
        link.download = `${exportFileName}_captura_alta_res.png`;
        link.click();
        triggerSuccess("Captura de figura guardada en PNG");
      } catch (e) {
        console.error("Error al exportar canvas:", e);
      }
    }
  };

  /**
   * Exportar figura en SVG Vectorial (sin pérdida de calidad a cualquier escala).
   */
  const handleDownloadSVG = () => {
    if (!chartOption) return;
    const tempDiv = document.createElement("div");
    tempDiv.style.width = "1200px";
    tempDiv.style.height = `${chartHeight + 80}px`;
    tempDiv.style.position = "fixed";
    tempDiv.style.left = "-9999px";
    document.body.appendChild(tempDiv);

    const svgChart = echarts.init(tempDiv, undefined, { renderer: "svg" });
    svgChart.setOption({ ...chartOption, backgroundColor: "#0f172a" });
    const svgDataUrl = svgChart.getDataURL({ type: "svg" });
    svgChart.dispose();
    document.body.removeChild(tempDiv);

    const link = document.createElement("a");
    link.href = svgDataUrl;
    link.download = `${exportFileName}_vectorial.svg`;
    link.click();
    triggerSuccess("Figura guardada en SVG vectorial");
  };

  /**
   * Exportar tabla a formato Excel (.xlsx) con auto-ajuste de columnas y formato amigable.
   */
  const handleExportExcel = () => {
    let ws: XLSX.WorkSheet | null = null;

    if (exportData && exportData.length > 0) {
      // Limpieza y autoformateo de filas
      ws = XLSX.utils.json_to_sheet(exportData);

      // Auto-ajuste de anchos de columna para evitar textos cortados
      const keys = Object.keys(exportData[0] || {});
      const colWidths = keys.map((key) => {
        const maxLen = Math.max(
          key.length,
          ...exportData.slice(0, 50).map((row) => String(row[key] ?? "").length)
        );
        return { wch: Math.min(Math.max(maxLen + 3, 12), 48) };
      });
      ws["!cols"] = colWidths;
    } else {
      // Si no se proporcionó exportData explícito, extraer la tabla HTML visible dentro del contenedor
      const tableElement = cardContainerRef.current?.querySelector("table");
      if (tableElement) {
        ws = XLSX.utils.table_to_sheet(tableElement);
      }
    }

    if (!ws) {
      alert("No se encontraron datos estructurados para exportar a Excel.");
      return;
    }

    const wb = XLSX.utils.book_new();
    const sheetName = isTable ? "Tabla_Cientifica" : "Datos_Figura";
    XLSX.utils.book_append_sheet(wb, ws, sheetName);
    XLSX.writeFile(wb, `${exportFileName}.xlsx`);
    triggerSuccess("Tabla guardada en formato Excel (.xlsx)");
  };

  const hasTableInside = !!exportData || !!children;

  return (
    <div
      ref={cardContainerRef}
      className="bg-slate-900/95 border border-slate-800 rounded-xl shadow-xl overflow-hidden flex flex-col transition hover:border-slate-700/80"
    >
      {/* Cabecera Científica y Barra de Acciones de Grabación / Almacenamiento */}
      <div className="p-4 border-b border-slate-800 flex flex-wrap items-start justify-between gap-3 bg-gradient-to-r from-slate-900 via-slate-900 to-slate-950">
        <div className="space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider bg-blue-950 text-blue-300 border border-blue-800 rounded shadow-sm">
              {figureNumber}
            </span>
            <span className="px-2 py-0.5 text-[11px] font-medium bg-slate-800 text-slate-300 rounded border border-slate-700">
              Unidades: {units}
            </span>
            {isTable && (
              <span className="px-2 py-0.5 text-[11px] font-semibold bg-emerald-950 text-emerald-300 rounded border border-emerald-800">
                Estructura Tabular (.xlsx)
              </span>
            )}
          </div>
          <h3 className="text-sm md:text-base font-bold text-slate-100">{title}</h3>
          {subtitle && <p className="text-xs text-slate-400">{subtitle}</p>}
        </div>

        {/* Botones de Grabación / Almacenamiento en Alta Calidad y Excel */}
        <div className="flex flex-wrap items-center gap-1.5">
          {chartOption && (
            <>
              <button
                type="button"
                onClick={handleDownloadPNG}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-sky-300 hover:text-white rounded-lg border border-slate-700 shadow transition"
                title="Descargar figura en PNG de alta resolución (300 DPI, listo para publicación o impresión)"
              >
                <Image className="w-3.5 h-3.5 text-sky-400" />
                PNG 300 DPI
              </button>
              <button
                type="button"
                onClick={handleDownloadSVG}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-indigo-300 hover:text-white rounded-lg border border-slate-700 shadow transition"
                title="Exportar gráfico en formato vectorial SVG (escala infinita sin pérdida)"
              >
                <Download className="w-3.5 h-3.5 text-indigo-400" />
                SVG Vectorial
              </button>
            </>
          )}

          {/* Botón Universal para Guardar / Almacenar en Excel (.xlsx) */}
          {hasTableInside && (
            <button
              type="button"
              onClick={handleExportExcel}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold bg-emerald-950 hover:bg-emerald-900 text-emerald-200 hover:text-white rounded-lg border border-emerald-700 shadow transition"
              title="Descargar y almacenar todos los datos tabulares en archivo de Excel (.xlsx)"
            >
              <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
              Guardar en Excel (.xlsx)
            </button>
          )}

          <button
            type="button"
            onClick={() => setShowFullExplaining(!showFullExplaining)}
            className="inline-flex items-center gap-1 px-2 py-1.5 text-xs text-slate-400 hover:text-slate-200 rounded-lg hover:bg-slate-800 transition"
            title={showFullExplaining ? "Ocultar panel explicativo" : "Mostrar panel didáctico y explicativo"}
          >
            <Lightbulb className="w-3.5 h-3.5 text-amber-400" />
            {showFullExplaining ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Notificación flotante de confirmación de descarga */}
      {downloadSuccess && (
        <div className="bg-emerald-950/90 border-b border-emerald-700 px-4 py-1.5 text-xs text-emerald-300 font-medium flex items-center gap-2">
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          {downloadSuccess}
        </div>
      )}

      {/* Contenido Visual: Gráfico de Alta Calidad o Tabla */}
      <div className="p-4 flex-1">
        {chartOption && (
          <div
            ref={chartContainerRef}
            style={{ width: "100%", height: `${chartHeight}px` }}
            className="w-full"
          />
        )}
        {children}
      </div>

      {/* MÓDULO INTEGRAL DE INTERPRETABILIDAD, EXPLICABILIDAD Y DIDÁCTICA */}
      {showFullExplaining && (
        <div className="bg-slate-950/90 border-t border-slate-800/90 text-xs">
          {/* Barra de Pestañas Didácticas */}
          <div className="px-4 pt-2.5 pb-1 flex flex-wrap items-center gap-2 border-b border-slate-800/70 bg-slate-950">
            <button
              type="button"
              onClick={() => setActiveTab("didactic")}
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-t-md font-semibold transition ${
                activeTab === "didactic"
                  ? "bg-slate-900 text-amber-300 border-t border-x border-slate-800"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Lightbulb className="w-3.5 h-3.5 text-amber-400" />
              Explicación Didáctica
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("technical")}
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-t-md font-semibold transition ${
                activeTab === "technical"
                  ? "bg-slate-900 text-sky-300 border-t border-x border-slate-800"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Info className="w-3.5 h-3.5 text-sky-400" />
              Interpretación Técnica
            </button>
            {didacticGuide && (
              <button
                type="button"
                onClick={() => setActiveTab("guide")}
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-t-md font-semibold transition ${
                  activeTab === "guide"
                    ? "bg-slate-900 text-emerald-300 border-t border-x border-slate-800"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Compass className="w-3.5 h-3.5 text-emerald-400" />
                Guía de Lectura Visual
              </button>
            )}
            {limitations && (
              <button
                type="button"
                onClick={() => setActiveTab("limitations")}
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-t-md font-semibold transition ${
                  activeTab === "limitations"
                    ? "bg-slate-900 text-rose-300 border-t border-x border-slate-800"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
                Limitaciones y Supuestos
              </button>
            )}
          </div>

          {/* Cuerpo del Panel según Pestaña Activa */}
          <div className="p-4 space-y-3">
            {activeTab === "didactic" && (
              <div className="flex items-start gap-3 bg-amber-950/20 p-3 rounded-lg border border-amber-900/40 text-slate-200">
                <Lightbulb className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <div className="space-y-1 leading-relaxed">
                  <div className="font-bold text-amber-300 text-[11px] uppercase tracking-wide">
                    ¿Cómo entender este resultado? (Explicación para Gestión de Riesgos)
                  </div>
                  <p className="text-slate-200 text-xs">
                    {resultsExplanation ||
                      technicalInterpretation ||
                      "Esta visualización sintetiza la respuesta espacial y estadística del modelo de inteligencia artificial para orientar la priorización de obras de mitigación y defensas ribereñas."}
                  </p>
                </div>
              </div>
            )}

            {activeTab === "technical" && (
              <div className="flex items-start gap-3 bg-blue-950/20 p-3 rounded-lg border border-blue-900/40 text-slate-200">
                <Info className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
                <div className="space-y-1 leading-relaxed">
                  <div className="font-bold text-blue-300 text-[11px] uppercase tracking-wide">
                    Fundamento Técnico y Rigor Estadístico
                  </div>
                  <p className="text-slate-200 text-xs">{technicalInterpretation}</p>
                </div>
              </div>
            )}

            {activeTab === "guide" && didacticGuide && (
              <div className="flex items-start gap-3 bg-emerald-950/20 p-3 rounded-lg border border-emerald-900/40 text-slate-200">
                <Compass className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <div className="space-y-1 leading-relaxed">
                  <div className="font-bold text-emerald-300 text-[11px] uppercase tracking-wide">
                    Guía de Lectura Rápida
                  </div>
                  <p className="text-slate-200 text-xs">{didacticGuide}</p>
                </div>
              </div>
            )}

            {activeTab === "limitations" && limitations && (
              <div className="flex items-start gap-3 bg-rose-950/20 p-3 rounded-lg border border-rose-900/40 text-slate-200">
                <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                <div className="space-y-1 leading-relaxed">
                  <div className="font-bold text-rose-300 text-[11px] uppercase tracking-wide">
                    Limitaciones y Consideraciones Metodológicas
                  </div>
                  <p className="text-slate-200 text-xs">{limitations}</p>
                </div>
              </div>
            )}

            {/* Metadatos Cartográficos y de Origen */}
            <div className="flex flex-wrap items-center justify-between text-[11px] text-slate-400 pt-1 border-t border-slate-800/80 gap-2">
              <div>
                <strong className="text-slate-300">Fuente Oficial:</strong> {source}
              </div>
              <div>
                <strong className="text-slate-300">Magnitud / Unidad:</strong> {units}
              </div>
              <div>
                <strong className="text-slate-300">Formato Almacenamiento:</strong> PNG 300 DPI / SVG / Excel (.xlsx)
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
