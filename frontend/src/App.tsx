import React, { useEffect, useState } from "react";
import {
  AuthUser,
  apiRequest,
  clearStoredSession,
  getStoredUser,
  setStoredSession,
} from "./api/client";
import { DashboardPage } from "./pages/DashboardPage";
import { GeoExplorerPage } from "./pages/GeoExplorerPage";
import { PredictionPage } from "./pages/PredictionPage";
import { ExposurePage } from "./pages/ExposurePage";
import { DatasetsPage } from "./pages/DatasetsPage";
import { ModelsEvaluationPage } from "./pages/ModelsEvaluationPage";
import { ReportsPage } from "./pages/ReportsPage";
import { UsersRolesPage } from "./pages/UsersRolesPage";
import { AuditLogPage } from "./pages/AuditLogPage";
import {
  Activity,
  Award,
  BarChart3,
  Cpu,
  Database,
  FileText,
  LogIn,
  LogOut,
  Map,
  ShieldAlert,
  ShieldCheck,
  Users,
  Waves,
} from "lucide-react";

const NAVIGATION_ITEMS = [
  { key: "dashboard", label: "4.1 Dashboard Ejecutivo", icon: BarChart3 },
  { key: "explorer", label: "4.2 Explorador Geoespacial y EDA", icon: Map },
  { key: "prediction", label: "4.3 Módulo de Predicción", icon: Cpu },
  { key: "exposure", label: "4.4 Análisis de Exposición", icon: ShieldAlert },
  { key: "datasets", label: "4.5 Gestión de Datasets", icon: Database },
  { key: "models", label: "4.6 Modelos de IA y SHAP", icon: Award },
  { key: "reports", label: "4.7 Reportes (PDF/DOCX/XLSX)", icon: FileText },
  { key: "users", label: "4.8 Usuarios, Roles y Perfiles", icon: Users },
  { key: "audit", label: "4.9 Auditoría y Bitácora", icon: ShieldCheck },
];

export const App: React.FC = () => {
  const [activeModule, setActiveModule] = useState<string>("dashboard");
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(getStoredUser());
  const [loginUsername, setLoginUsername] = useState<string>("admin");
  const [loginPassword, setLoginPassword] = useState<string>("Admin2026!");
  const [showLoginModal, setShowLoginModal] = useState<boolean>(false);
  const [authError, setAuthError] = useState<string | null>(null);

  // Autenticación automática inicial como Administrador si aún no hay sesión en navegador
  useEffect(() => {
    if (!currentUser) {
      apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username: "admin", password: "Admin2026!" }),
      })
        .then((res) => {
          setStoredSession(res.access_token, res.user);
          setCurrentUser(res.user);
        })
        .catch(() => {
          // ignore
        });
    }
  }, []);

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    try {
      const res = await apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username: loginUsername, password: loginPassword }),
      });
      setStoredSession(res.access_token, res.user);
      setCurrentUser(res.user);
      setShowLoginModal(false);
    } catch (err: any) {
      setAuthError(err.message);
    }
  };

  const handleQuickRoleSwitch = async (userKey: string, pass: string) => {
    try {
      const res = await apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username: userKey, password: pass }),
      });
      setStoredSession(res.access_token, res.user);
      setCurrentUser(res.user);
      setShowLoginModal(false);
    } catch (err: any) {
      setAuthError(err.message);
    }
  };

  const handleLogout = async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    clearStoredSession();
    setCurrentUser(null);
    setShowLoginModal(true);
  };

  const renderModuleContent = () => {
    switch (activeModule) {
      case "dashboard":
        return <DashboardPage onNavigateModule={setActiveModule} />;
      case "explorer":
        return <GeoExplorerPage />;
      case "prediction":
        return <PredictionPage />;
      case "exposure":
        return <ExposurePage />;
      case "datasets":
        return <DatasetsPage />;
      case "models":
        return <ModelsEvaluationPage />;
      case "reports":
        return <ReportsPage />;
      case "users":
        return <UsersRolesPage />;
      case "audit":
        return <AuditLogPage />;
      default:
        return <DashboardPage onNavigateModule={setActiveModule} />;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* Barra Lateral de los 9 Módulos Funcionales */}
      <aside className="w-full md:w-72 bg-slate-900 border-b md:border-b-0 md:border-r border-slate-800 flex flex-col shrink-0">
        <div className="p-4 border-b border-slate-800 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-600 to-sky-500 flex items-center justify-center shadow-lg">
            <Waves className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="text-sm font-extrabold tracking-tight text-white">SIPGI-IA PERÚ</div>
            <div className="text-[11px] text-sky-400 font-medium">
              Predicción Geoespacial CRISP-DM
            </div>
          </div>
        </div>

        <nav className="p-3 space-y-1 flex-1 overflow-y-auto">
          {NAVIGATION_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeModule === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveModule(item.key)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs font-semibold transition ${
                  isActive
                    ? "bg-blue-600 text-white shadow-md"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Tarjeta de Sesión y Rol Activo */}
        <div className="p-3.5 border-t border-slate-800 bg-slate-950/70 space-y-2 text-xs">
          {currentUser ? (
            <>
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-200 truncate">{currentUser.username}</span>
                <span className="px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800 text-[10px] font-bold">
                  {currentUser.role}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 truncate">{currentUser.full_name}</div>
              <div className="flex items-center gap-1.5 pt-1">
                <button
                  type="button"
                  onClick={() => setShowLoginModal(true)}
                  className="flex-1 py-1.5 px-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700 font-medium text-[11px]"
                >
                  Cambiar Rol / Usuario
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="p-1.5 bg-rose-950/70 hover:bg-rose-900 text-rose-300 rounded border border-rose-800"
                  title="Cerrar sesión"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setShowLoginModal(true)}
              className="w-full py-2 px-3 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-lg flex items-center justify-center gap-2"
            >
              <LogIn className="w-4 h-4" />
              Iniciar Sesión RBAC
            </button>
          )}
        </div>
      </aside>

      {/* Área Principal */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Cabecera Superior */}
        <header className="px-6 py-3.5 bg-slate-900/90 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-sm md:text-base font-bold text-white">
              Sistema Inteligente de Predicción Geoespacial de Inundaciones y Zonas de Exposición
            </h1>
            <p className="text-xs text-slate-400">
              Metodología CRISP-DM • 5 Modelos de IA (RF, XGBoost, LightGBM, Híbrido RF+XGB, Híbrido CNN+LSTM) vs. Índice Basado en Reglas
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded-full bg-emerald-950 text-emerald-300 border border-emerald-700 font-semibold flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5" />
              Motor IA & PostGIS/Geospatial: Activo
            </span>
          </div>
        </header>

        {/* Contenido del Módulo Activo */}
        <div className="p-5 md:p-6 flex-1 overflow-y-auto">{renderModuleContent()}</div>
      </main>

      {/* Modal de Autenticación y Conmutación Rápida de los 4 Roles RBAC */}
      {showLoginModal && (
        <div className="fixed inset-0 bg-black/75 z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white">
                Autenticación y Roles del Sistema (RBAC)
              </h3>
              <button
                type="button"
                onClick={() => setShowLoginModal(false)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Cerrar ✕
              </button>
            </div>

            {authError && (
              <div className="p-2.5 bg-red-950/70 border border-red-800 rounded text-xs text-red-200">
                {authError}
              </div>
            )}

            <form onSubmit={handleLoginSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Usuario</label>
                <input
                  type="text"
                  required
                  value={loginUsername}
                  onChange={(e) => setLoginUsername(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Contraseña</label>
                <input
                  type="password"
                  required
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
                />
              </div>
              <button
                type="submit"
                className="w-full py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-lg"
              >
                Iniciar Sesión
              </button>
            </form>

            <div className="pt-2 border-t border-slate-800 space-y-2 text-xs">
              <div className="text-slate-400 font-semibold">
                Acceso rápido de prueba para los 4 roles configurados:
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => handleQuickRoleSwitch("admin", "Admin2026!")}
                  className="p-2 bg-slate-800 hover:bg-slate-700 rounded border border-slate-700 text-left"
                >
                  <div className="font-bold text-sky-400">Administrador</div>
                  <div className="text-[10px] text-slate-400">admin / Admin2026!</div>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickRoleSwitch("investigador", "Invest2026!")}
                  className="p-2 bg-slate-800 hover:bg-slate-700 rounded border border-slate-700 text-left"
                >
                  <div className="font-bold text-emerald-400">Investigador</div>
                  <div className="text-[10px] text-slate-400">investigador / Invest2026!</div>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickRoleSwitch("analista", "Analista2026!")}
                  className="p-2 bg-slate-800 hover:bg-slate-700 rounded border border-slate-700 text-left"
                >
                  <div className="font-bold text-amber-400">Analista</div>
                  <div className="text-[10px] text-slate-400">analista / Analista2026!</div>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickRoleSwitch("consultor", "Consultor2026!")}
                  className="p-2 bg-slate-800 hover:bg-slate-700 rounded border border-slate-700 text-left"
                >
                  <div className="font-bold text-purple-400">Usuario consultor</div>
                  <div className="text-[10px] text-slate-400">consultor / Consultor2026!</div>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

