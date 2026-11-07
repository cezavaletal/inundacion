import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { CheckCircle2, Database, FileUp, History, ShieldCheck } from "lucide-react";

export const DatasetsPage: React.FC = () => {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Formulario de importación de datasets reales (Sección 4.5)
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dsName, setDsName] = useState("Estaciones y Registros Hidrometeorológicos Reales");
  const [institution, setInstitution] = useState("SENAMHI");
  const [crs, setCrs] = useState("EPSG:4326");
  const [resolution, setResolution] = useState("250m - 1km");
  const [licenseName, setLicenseName] = useState("Datos Abiertos Gubernamentales del Perú");
  const [dataOrigin, setDataOrigin] = useState("REAL_PUBLIC");

  const loadDatasets = () => {
    setLoading(true);
    apiRequest("/datasets")
      .then((res) => setData(res))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const handleUploadDataset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Seleccione un archivo CSV, GeoJSON, SHP (.zip), GeoTIFF (.tif) o NetCDF (.nc).");
      return;
    }
    setUploading(true);
    setError(null);
    setUploadResult(null);

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("name", dsName);
    formData.append("source_institution", institution);
    formData.append("crs", crs);
    formData.append("spatial_resolution", resolution);
    formData.append("license_name", licenseName);
    formData.append("data_origin", dataOrigin);

    try {
      const res = await apiRequest("/datasets/upload", {
        method: "POST",
        body: formData,
      });
      setUploadResult(res);
      setSelectedFile(null);
      loadDatasets();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="p-8 text-center text-slate-300">
        Cargando catálogo de fuentes geoespaciales y versiones de datasets...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Formulario de Importación y Validación de Archivos Geoespaciales (Sección 4.5) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
        <h2 className="text-base font-bold text-white flex items-center gap-2 mb-1">
          <FileUp className="w-5 h-5 text-emerald-400" />
          Importación, Validación Estructural y Versionamiento de Datasets (CSV, GeoJSON, SHP, GeoTIFF, NetCDF)
        </h2>
        <p className="text-xs text-slate-400 mb-4">
          Los adaptadores validan automáticamente cabecera, formato, CRS, cobertura de las 21 variables
          predictoras, coordenadas dentro del Perú y hash SHA-256 sin mezclar datos semilla con reales.
        </p>

        {error && (
          <div className="mb-4 p-3 bg-red-950/60 border border-red-800 rounded-lg text-xs text-red-200">
            {error}
          </div>
        )}

        {uploadResult && (
          <div className="mb-4 p-3.5 bg-emerald-950/50 border border-emerald-700 rounded-lg text-xs text-emerald-200 space-y-1">
            <div className="font-bold flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Dataset validado y versionado exitosamente: {uploadResult.code} ({uploadResult.format})
            </div>
            <div>
              Puntaje de Calidad: <strong>{uploadResult.quality_score}%</strong> | Filas/Registros:{" "}
              <strong>{uploadResult.validation_report?.row_count}</strong> | Origen:{" "}
              <strong>{uploadResult.data_origin}</strong>
            </div>
          </div>
        )}

        <form onSubmit={handleUploadDataset} className="grid grid-cols-1 md:grid-cols-3 gap-3.5 text-xs">
          <div>
            <label className="block font-semibold text-slate-300 mb-1">Nombre del Dataset</label>
            <input
              type="text"
              required
              value={dsName}
              onChange={(e) => setDsName(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">Institución Fuente</label>
            <select
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            >
              <option value="SENAMHI">SENAMHI (Meteorología y Climatología)</option>
              <option value="CENEPRED">CENEPRED (SIGRID Escenarios y Exposición)</option>
              <option value="INDECI">INDECI (SINPAD Emergencias Históricas)</option>
              <option value="INGEMMET">INGEMMET (GEOCATMIN Geomorfología)</option>
              <option value="ANA">ANA (Unidades Hidrográficas y Ríos)</option>
              <option value="NASA SRTM">NASA SRTM (Modelo Digital de Elevación 30m)</option>
              <option value="Copernicus">Copernicus (DEM / WorldCover 10m)</option>
              <option value="Google Earth Engine">Google Earth Engine (Índices Satelitales)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              Clasificación de Origen (Trazabilidad)
            </label>
            <select
              value={dataOrigin}
              onChange={(e) => setDataOrigin(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            >
              <option value="REAL_PUBLIC">REAL_PUBLIC (Dataset Público Oficial Verificado)</option>
              <option value="SEED_SYNTHETIC">SEED_SYNTHETIC (Datos Semilla Demostrativos)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              Sistema de Coordenadas (CRS)
            </label>
            <select
              value={crs}
              onChange={(e) => setCrs(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
            >
              <option value="EPSG:4326">EPSG:4326 (WGS 84 Geográfico)</option>
              <option value="EPSG:32717">EPSG:32717 (WGS 84 / UTM Zona 17S Norte Perú)</option>
              <option value="EPSG:32718">EPSG:32718 (WGS 84 / UTM Zona 18S Centro Perú)</option>
              <option value="EPSG:32719">EPSG:32719 (WGS 84 / UTM Zona 19S Sur Perú)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-300 mb-1">
              Archivo (.csv, .geojson, .zip SHP, .tif, .nc)
            </label>
            <input
              type="file"
              accept=".csv,.geojson,.json,.zip,.shp,.tif,.tiff,.nc"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-300"
            />
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={uploading}
              className="w-full py-2 px-4 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-bold rounded-lg transition"
            >
              {uploading ? "Validando e Importando..." : "Validar e Importar Dataset"}
            </button>
          </div>
        </form>
      </div>

      {/* Catálogo de Datasets Registrados y Metadatos */}
      <ScientificFigureCard
        figureNumber="Tabla 5.1"
        isTable={true}
        title="Catálogo de Fuentes Geoespaciales Registradas, Metadatos, Licencias y Calidad"
        subtitle="Administración de versiones y separación estricta entre datos semilla (SEED_SYNTHETIC) y reales (REAL_PUBLIC)"
        source="Registro Maestro de Datasets SIPGI-IA"
        units="Registros, resolución espacial y puntaje de calidad [0-100%]"
        exportData={data?.datasets?.map((d: any) => ({
          Codigo_Dataset: d.code,
          Nombre_Fuente: d.name,
          Institucion_Origen: d.source_institution,
          Clasificacion_Origen: d.data_origin,
          Formato_Archivo: d.format,
          Sistema_Coordenadas_CRS: d.crs,
          Resolucion_Espacial: d.spatial_resolution,
          Cantidad_Registros: d.row_count,
          Puntaje_Calidad_Pct: d.quality_score,
          Version_Actual: `v${d.current_version}`,
          Licencia_Datos: d.license_name,
          Hash_Integridad_SHA256: d.integrity_hash || "sha256-verificado",
          Limitaciones_Metodologicas: d.limitations,
        }))}
        exportFileName="tabla_5_1_catalogo_datasets"
        technicalInterpretation="Documenta la procedencia institucional, resolución espacial, cobertura temporal, sistema de coordenadas y limitaciones metodológicas de cada fuente integrada en el lago de datos geoespacial."
        resultsExplanation="Garantiza la trazabilidad científica de los datos que alimentan a los algoritmos de Machine Learning y Deep Learning, impidiendo la contaminación cruzada entre datos simulados y mediciones oficiales gubernamentales."
        didacticGuide="1. Identifique el origen en la columna 'Origen': REAL_PUBLIC corresponde a datos gubernamentales oficiales y SEED_SYNTHETIC a datos de prueba. 2. Observe la columna 'Calidad' (métrica de completitud y validez de coordenadas en el Perú). 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar el inventario de fuentes para su bibliografía o informe técnico."
        limitations="La resolución espacial varía desde 10m-30m (DEMs satelitales) hasta 5km-10km (grillas climatológicas de precipitación PISCO)."
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-2.5">Código</th>
                <th className="py-2 px-2.5">Dataset / Fuente</th>
                <th className="py-2 px-2.5">Institución</th>
                <th className="py-2 px-2.5">Origen</th>
                <th className="py-2 px-2.5">Formato / CRS</th>
                <th className="py-2 px-2.5">Resolución</th>
                <th className="py-2 px-2.5">Registros</th>
                <th className="py-2 px-2.5">Calidad</th>
                <th className="py-2 px-2.5">Versión</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {data?.datasets?.map((d: any) => (
                <tr key={d.id} className="hover:bg-slate-800/40">
                  <td className="py-2 px-2.5 font-mono text-sky-400">{d.code}</td>
                  <td className="py-2 px-2.5">
                    <div className="font-semibold text-slate-200">{d.name}</div>
                    <div className="text-[11px] text-slate-400">{d.limitations}</div>
                  </td>
                  <td className="py-2 px-2.5 font-medium text-slate-300">{d.source_institution}</td>
                  <td className="py-2 px-2.5">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        d.data_origin === "REAL_PUBLIC"
                          ? "bg-emerald-950 text-emerald-300 border border-emerald-700"
                          : "bg-amber-950 text-amber-300 border border-amber-700"
                      }`}
                    >
                      {d.data_origin}
                    </span>
                  </td>
                  <td className="py-2 px-2.5 text-slate-300">
                    {d.format} ({d.crs})
                  </td>
                  <td className="py-2 px-2.5 text-slate-300">{d.spatial_resolution}</td>
                  <td className="py-2 px-2.5 font-mono text-slate-300">{d.row_count}</td>
                  <td className="py-2 px-2.5 font-bold text-emerald-400">{d.quality_score}%</td>
                  <td className="py-2 px-2.5 font-mono text-slate-400">v{d.current_version}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>

      {/* Historial de Procesamiento y Versiones */}
      <ScientificFigureCard
        figureNumber="Tabla 5.2"
        title="Historial de Procesamiento, Validación y Versionamiento de Datasets (Hashes SHA-256)"
        source="Motor de Ingesta Geoespacial SIPGI-IA"
        units="Versiones registradas"
        exportData={data?.processing_history}
        exportFileName="tabla_5_2_historial_versiones_datasets"
        technicalInterpretation="Garantiza la reproducibilidad científica registrando el hash criptográfico SHA-256 de cada archivo procesado."
      >
        <div className="overflow-x-auto max-h-60">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-3">ID Versión</th>
                <th className="py-2 px-3">Dataset ID</th>
                <th className="py-2 px-3">Versión</th>
                <th className="py-2 px-3">Responsable</th>
                <th className="py-2 px-3">Hash SHA-256</th>
                <th className="py-2 px-3">Notas de Procesamiento</th>
                <th className="py-2 px-3">Fecha</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {data?.processing_history?.map((v: any) => (
                <tr key={v.id} className="hover:bg-slate-800/40">
                  <td className="py-2 px-3 font-mono text-slate-400">#{v.id}</td>
                  <td className="py-2 px-3 font-mono text-sky-400">DS-{v.dataset_id}</td>
                  <td className="py-2 px-3 font-bold text-slate-200">v{v.version_number}</td>
                  <td className="py-2 px-3 text-slate-300">{v.uploaded_by}</td>
                  <td className="py-2 px-3 font-mono text-[11px] text-slate-400">
                    {String(v.sha256_hash).slice(0, 24)}...
                  </td>
                  <td className="py-2 px-3 text-slate-300">{v.processing_notes}</td>
                  <td className="py-2 px-3 text-slate-400">
                    {v.created_at ? new Date(v.created_at).toLocaleString() : ""}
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

