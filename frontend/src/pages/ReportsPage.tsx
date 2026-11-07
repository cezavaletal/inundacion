import React, { useEffect, useState } from "react";
import { apiRequest, downloadReportBinary } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { CheckCircle2, Download, FileSpreadsheet, FileText, FileType, Sparkles } from "lucide-react";

export const ReportsPage: React.FC = () => {
  const [basinFilter, setBasinFilter] = useState<string>("TODAS");
  const [reportTitle, setReportTitle] = useState<string>(
    "Reporte Científico y Operacional de Predicción de Inundaciones y Exposición Territorial"
  );
  const [reportsList, setReportsList] = useState<any[]>([]);
  const [lastGenerated, setLastGenerated] = useState<any | null>(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadReports = () => {
    apiRequest("/reports")
      .then((res) => setReportsList(res))
      .catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleGenerateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      const res = await apiRequest("/reports/generate", {
        method: "POST",
        body: JSON.stringify({
          basin_filter: basinFilter,
          title: reportTitle,
        }),
      });
      setLastGenerated(res);
      loadReports();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Generador de Reportes Multiformato PDF, Word DOCX y Excel XLSX (Sección 4.7) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-400" />
            Módulo de Generación de Reportes Científicos y Operacionales (PDF, Word DOCX y Excel XLSX)
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Cada reporte compila automáticamente las 10 secciones requeridas: (1) Resumen ejecutivo,
            (2) Descripción metodológica CRISP-DM, (3) Variables utilizadas, (4) Resultados del EDA,
            (5) Métricas de los modelos, (6) Comparación de algoritmos (McNemar/DeLong), (7) Mapas de
            susceptibilidad con norte/escala/CRS/leyenda, (8) Mapas y tablas de exposición,
            (9) Interpretación de resultados SHAP y (10) Limitaciones y recomendaciones.
          </p>
        </div>

        {error && (
          <div className="p-3 bg-red-950/60 border border-red-800 rounded-lg text-xs text-red-200">
            {error}
          </div>
        )}

        <form onSubmit={handleGenerateReport} className="grid grid-cols-1 md:grid-cols-4 gap-3.5 text-xs">
          <div className="md:col-span-2">
            <label className="block font-semibold text-slate-300 mb-1">
              Título Oficial del Reporte
            </label>
            <input
              type="text"
              required
              value={reportTitle}
              onChange={(e) => setReportTitle(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              Alcance Geográfico / Cuenca
            </label>
            <select
              value={basinFilter}
              onChange={(e) => setBasinFilter(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            >
              <option value="TODAS">Nacional (10 Cuencas Piloto del Perú)</option>
              <option value="UH-PIURA">Cuenca del Río Piura (Piura)</option>
              <option value="UH-TUMBES">Cuenca del Río Tumbes (Tumbes)</option>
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

          <div className="flex items-end">
            <button
              type="submit"
              disabled={generating}
              className="w-full py-2 px-4 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-bold rounded-lg shadow transition flex items-center justify-center gap-1.5"
            >
              <Sparkles className="w-4 h-4" />
              {generating ? "Compilando PDF, DOCX y XLSX..." : "Generar Reporte en 3 Formatos"}
            </button>
          </div>
        </form>

        {/* Tarjeta de Descarga Inmediata del Último Reporte Generado */}
        {lastGenerated && (
          <div className="p-4 bg-emerald-950/40 border border-emerald-700/80 rounded-xl space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs text-emerald-200 flex items-center gap-2 font-bold">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                Reporte compilado exitosamente: {lastGenerated.report_code} ({lastGenerated.basin_scope})
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => downloadReportBinary(lastGenerated.report_code, "pdf")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-700 hover:bg-rose-600 text-white text-xs font-bold rounded-lg transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  Descargar PDF
                </button>
                <button
                  type="button"
                  onClick={() => downloadReportBinary(lastGenerated.report_code, "docx")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-700 hover:bg-blue-600 text-white text-xs font-bold rounded-lg transition"
                >
                  <FileType className="w-3.5 h-3.5" />
                  Descargar Word (.docx)
                </button>
                <button
                  type="button"
                  onClick={() => downloadReportBinary(lastGenerated.report_code, "xlsx")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-bold rounded-lg transition"
                >
                  <FileSpreadsheet className="w-3.5 h-3.5" />
                  Descargar Excel (.xlsx)
                </button>
              </div>
            </div>
            <p className="text-xs text-slate-300">
              {lastGenerated.executive_preview?.selection_justification}
            </p>
          </div>
        )}
      </div>

      {/* Repositorio de Reportes Generados */}
      <ScientificFigureCard
        figureNumber="Tabla 7.1"
        isTable={true}
        title="Repositorio de Reportes Oficiales Generados y Descarga Directa (PDF, Word DOCX, Excel XLSX)"
        subtitle="Registro auditable de informes técnicos compilados con las 10 secciones CRISP-DM"
        source="Servicio Documental SIPGI-IA (ReportLab + python-docx + openpyxl)"
        units="Archivos compilados en servidor"
        exportData={reportsList.map((r: any) => ({
          Codigo_Reporte: r.report_code,
          Titulo_Documento: r.title,
          Ambito_Territorial: r.basin_scope,
          Modelo_IA_Evaluado: r.model_key,
          Origen_Datos: r.data_origin,
          Generado_Por_Usuario: r.generated_by,
          Fecha_Creacion: r.created_at,
          Formato_PDF: r.has_pdf ? "Disponible" : "No",
          Formato_DOCX: r.has_docx ? "Disponible" : "No",
          Formato_XLSX: r.has_xlsx ? "Disponible" : "No",
        }))}
        exportFileName="tabla_7_1_historial_reportes"
        technicalInterpretation="Permite descargar tanto el informe completo en PDF/Word como el libro multi-hoja en Excel con las tablas subyacentes de EDA, modelos, SHAP y exposición."
        resultsExplanation="Cada informe emitido posee un código de trazabilidad único que garantiza ante el CENEPRED, Gobiernos Regionales y la Contraloría General de la República la inmutabilidad de los datos utilizados en la zonificación."
        didacticGuide="1. Ubique el reporte deseado por código o fecha. 2. Use los botones 'PDF', 'DOCX' o 'XLSX' de la columna derecha para descargar el informe completo en su formato preferido. 3. También puede guardar esta bitácora en Excel con el botón superior 'Guardar en Excel (.xlsx)'."
        limitations="Los reportes generados reflejan el estado del modelo y de los datasets al momento exacto de su compilación."
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Código de Reporte</th>
                <th className="py-2.5 px-3">Título</th>
                <th className="py-2.5 px-3">Ámbito</th>
                <th className="py-2.5 px-3">Modelo</th>
                <th className="py-2.5 px-3">Origen Datos</th>
                <th className="py-2.5 px-3">Generado Por</th>
                <th className="py-2.5 px-3">Fecha</th>
                <th className="py-2.5 px-3">Descargar Formatos</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {reportsList.map((r: any) => (
                <tr key={r.report_code} className="hover:bg-slate-800/40">
                  <td className="py-2.5 px-3 font-mono text-sky-400">{r.report_code}</td>
                  <td className="py-2.5 px-3 font-medium text-slate-200">{r.title}</td>
                  <td className="py-2.5 px-3 text-slate-300">{r.basin_scope}</td>
                  <td className="py-2.5 px-3 font-mono text-emerald-300">{r.model_key}</td>
                  <td className="py-2.5 px-3 text-amber-300">{r.data_origin}</td>
                  <td className="py-2.5 px-3 text-slate-400">{r.generated_by}</td>
                  <td className="py-2.5 px-3 text-slate-400">
                    {r.created_at ? new Date(r.created_at).toLocaleString() : ""}
                  </td>
                  <td className="py-2.5 px-3">
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => downloadReportBinary(r.report_code, "pdf")}
                        className="px-2 py-1 bg-rose-950 hover:bg-rose-800 text-rose-200 border border-rose-700 rounded font-semibold"
                      >
                        PDF
                      </button>
                      <button
                        type="button"
                        onClick={() => downloadReportBinary(r.report_code, "docx")}
                        className="px-2 py-1 bg-blue-950 hover:bg-blue-800 text-blue-200 border border-blue-700 rounded font-semibold"
                      >
                        DOCX
                      </button>
                      <button
                        type="button"
                        onClick={() => downloadReportBinary(r.report_code, "xlsx")}
                        className="px-2 py-1 bg-emerald-950 hover:bg-emerald-800 text-emerald-200 border border-emerald-700 rounded font-semibold"
                      >
                        XLSX
                      </button>
                    </div>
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

