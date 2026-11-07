import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { RefreshCw, ShieldAlert } from "lucide-react";

export const AuditLogPage: React.FC = () => {
  const [auditData, setAuditData] = useState<any | null>(null);
  const [moduleFilter, setModuleFilter] = useState<string>("ALL");
  const [actionFilter, setActionFilter] = useState<string>("ALL");
  const [usernameFilter, setUsernameFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const loadLogs = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (moduleFilter !== "ALL") params.set("module", moduleFilter);
    if (actionFilter !== "ALL") params.set("action", actionFilter);
    if (usernameFilter.trim() !== "") params.set("username", usernameFilter.trim());

    apiRequest(`/audit/logs?${params.toString()}`)
      .then((res) => setAuditData(res))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadLogs();
  }, [moduleFilter, actionFilter]);

  const logs = auditData?.logs || [];

  return (
    <div className="space-y-6">
      {/* Filtros de Bitácora de Auditoría (Sección 4.9) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-end justify-between gap-4 text-xs">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="block font-semibold text-slate-400 mb-1">Módulo Consultado</label>
            <select
              value={moduleFilter}
              onChange={(e) => setModuleFilter(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
            >
              <option value="ALL">Todos los Módulos</option>
              {auditData?.available_modules?.map((m: string) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-400 mb-1">Acción Ejecutada</label>
            <select
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
            >
              <option value="ALL">Todas las Acciones</option>
              {auditData?.available_actions?.map((a: string) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-400 mb-1">Usuario Responsable</label>
            <input
              type="text"
              value={usernameFilter}
              onChange={(e) => setUsernameFilter(e.target.value)}
              placeholder="Filtrar por usuario..."
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-slate-100"
            />
          </div>

          <button
            type="button"
            onClick={loadLogs}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-lg"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Filtrar Bitácora
          </button>
        </div>

        <div className="text-slate-400">
          Eventos en bitácora: <strong className="text-slate-100">{logs.length}</strong>
        </div>
      </div>

      {/* Tabla de Bitácora y Auditoría */}
      <ScientificFigureCard
        figureNumber="Tabla 9.1"
        isTable={true}
        title="Bitácora Inmutable de Auditoría y Trazabilidad Operacional"
        subtitle="Registra inicios/cierres de sesión, usuario, rol, IP, módulo, datasets, predicciones, modelos y reportes"
        source="Módulo de Seguridad y Auditoría SIPGI-IA"
        units="Eventos cronológicos (UTC)"
        exportData={logs.map((l: any) => ({
          ID_Evento: l.id,
          Fecha_Hora_Registro: l.timestamp,
          Usuario_Responsable: l.username,
          Rol_Usuario: l.role,
          Direccion_IP: l.ip_address,
          Modulo_Afectado: l.module,
          Accion_Ejecutada: l.action,
          Recurso_Identificador: l.resource_id,
          Estado_Operacion: l.status,
          Detalles_JSON: JSON.stringify(l.details),
        }))}
        exportFileName="tabla_9_1_bitacora_auditoria"
        technicalInterpretation="Implementa una bitácora append-only estructurada con captura de dirección IP cliente, timestamp ISO 8601 en UTC y carga útil en JSON. Permite auditorías forenses y reproducibilidad científica sobre cada decisión operativa."
        resultsExplanation="Asegura el cumplimiento de los estándares de gobierno digital y la Ley de Protección de Datos Personales, registrando cada inferencia de IA y descarga de reporte oficial."
        didacticGuide="1. Los eventos se ordenan cronológicamente del más reciente al más antiguo. 2. La columna 'Acción' clasifica la operación (LOGIN, RUN_PREDICTION, RETRAIN_MODELS, EXPORT_REPORT). 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar la bitácora completa para su auditoría periódica."
        limitations="Los registros de auditoría no pueden ser eliminados ni editados desde la interfaz para asegurar inmutabilidad legal."
      >
        <div className="overflow-x-auto max-h-[500px]">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="sticky top-0 bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-2.5">ID</th>
                <th className="py-2 px-2.5">Fecha y Hora</th>
                <th className="py-2 px-2.5">Usuario (Rol)</th>
                <th className="py-2 px-2.5">Dirección IP</th>
                <th className="py-2 px-2.5">Módulo</th>
                <th className="py-2 px-2.5">Acción</th>
                <th className="py-2 px-2.5">Recurso</th>
                <th className="py-2 px-2.5">Detalles Técnicos</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {logs.map((l: any) => (
                <tr key={l.id} className="hover:bg-slate-800/40">
                  <td className="py-2 px-2.5 font-mono text-slate-400">#{l.id}</td>
                  <td className="py-2 px-2.5 font-mono text-slate-300">
                    {l.timestamp ? new Date(l.timestamp).toLocaleString() : ""}
                  </td>
                  <td className="py-2 px-2.5">
                    <span className="font-bold text-sky-400">{l.username}</span>{" "}
                    <span className="text-slate-400">({l.role})</span>
                  </td>
                  <td className="py-2 px-2.5 font-mono text-slate-400">{l.ip_address}</td>
                  <td className="py-2 px-2.5 font-semibold text-indigo-300">{l.module}</td>
                  <td className="py-2 px-2.5">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-300 font-mono text-[11px]">
                      {l.action}
                    </span>
                  </td>
                  <td className="py-2 px-2.5 font-mono text-amber-300">{l.resource_id || "-"}</td>
                  <td className="py-2 px-2.5 font-mono text-[11px] text-slate-400 max-w-md truncate">
                    {JSON.stringify(l.details)}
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

