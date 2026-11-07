import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ScientificFigureCard } from "../components/scientific/ScientificFigureCard";
import { KeyRound, Shield, UserPlus, Users } from "lucide-react";

export const UsersRolesPage: React.FC = () => {
  const [usersData, setUsersData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Formulario de creación de usuario
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [institution, setInstitution] = useState("CENEPRED / INDECI / GORE");
  const [role, setRole] = useState("Analista");
  const [password, setPassword] = useState("");

  // Formulario de recuperación de contraseña
  const [resetTarget, setResetTarget] = useState("");
  const [resetNewPass, setResetNewPass] = useState("");

  const loadUsers = () => {
    setLoading(true);
    apiRequest("/users")
      .then((res) => setUsersData(res))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await apiRequest("/users", {
        method: "POST",
        body: JSON.stringify({
          username,
          email,
          full_name: fullName,
          institution,
          role,
          password,
        }),
      });
      setMessage(`Usuario '${res.username}' creado exitosamente con el rol '${res.role}'.`);
      setUsername("");
      setEmail("");
      setFullName("");
      setPassword("");
      loadUsers();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await apiRequest("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({
          username_or_email: resetTarget,
          new_password: resetNewPass,
        }),
      });
      setMessage(`${res.message} (Código de verificación: ${res.verification_code})`);
      setResetTarget("");
      setResetNewPass("");
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleToggleUserStatus = async (u: any) => {
    try {
      await apiRequest(`/users/${u.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !u.is_active }),
      });
      loadUsers();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading && !usersData) {
    return (
      <div className="p-8 text-center text-slate-300">
        Cargando administración de usuarios, perfiles y matriz de roles RBAC...
      </div>
    );
  }

  const rolesCatalog = usersData?.roles_catalog || {};
  const usersList = usersData?.users || [];

  return (
    <div className="space-y-6">
      {error && (
        <div className="p-3 bg-red-950/60 border border-red-800 rounded-lg text-xs text-red-200">
          {error}
        </div>
      )}
      {message && (
        <div className="p-3 bg-emerald-950/60 border border-emerald-700 rounded-lg text-xs text-emerald-200">
          {message}
        </div>
      )}

      {/* Creación de Usuarios y Recuperación de Contraseñas (Sección 4.8) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3">
            <UserPlus className="w-4 h-4 text-blue-400" />
            Registrar Nuevo Usuario y Asignar Rol RBAC
          </h3>
          <form onSubmit={handleCreateUser} className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Nombre de Usuario</label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="ej. jrodriguez"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Correo Institucional</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jrodriguez@entidad.gob.pe"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Nombre Completo y Cargo</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Ing. Jorge Rodríguez"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Institución</label>
              <input
                type="text"
                required
                value={institution}
                onChange={(e) => setInstitution(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Rol del Sistema (4 Roles Oficiales)</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              >
                <option value="Administrador">Administrador</option>
                <option value="Investigador">Investigador</option>
                <option value="Analista">Analista</option>
                <option value="Usuario consultor">Usuario consultor</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Contraseña Inicial</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Mínimo 6 caracteres"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div className="sm:col-span-2 pt-1">
              <button
                type="submit"
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-lg transition"
              >
                Crear Usuario y Asignar Permisos
              </button>
            </div>
          </form>
        </div>

        {/* Recuperación de Contraseña */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3">
            <KeyRound className="w-4 h-4 text-amber-400" />
            Recuperación y Restablecimiento de Contraseña
          </h3>
          <form onSubmit={handleResetPassword} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Usuario o Correo Electrónico</label>
              <input
                type="text"
                required
                value={resetTarget}
                onChange={(e) => setResetTarget(e.target.value)}
                placeholder="ej. analista o analista@sipgi-ia.gob.pe"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Nueva Contraseña Segura</label>
              <input
                type="password"
                required
                minLength={6}
                value={resetNewPass}
                onChange={(e) => setResetNewPass(e.target.value)}
                placeholder="Nueva contraseña"
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              />
            </div>
            <button
              type="submit"
              className="w-full py-2 bg-amber-600 hover:bg-amber-500 text-white font-bold rounded-lg transition"
            >
              Restablecer Contraseña
            </button>
          </form>
        </div>
      </div>

      {/* Tabla 8.1: Directorio de Usuarios Registrados y Perfiles de Acceso */}
      <ScientificFigureCard
        figureNumber="Tabla 8.1"
        isTable={true}
        title="Directorio Oficial de Usuarios Registrados, Perfiles Institucionales y Roles RBAC"
        subtitle="Administración de cuentas, instituciones adscritas y estado operacional del sistema"
        source="Módulo de Seguridad y Autenticación SIPGI-IA"
        units="Cuentas de usuario y permisos activos"
        exportData={usersList.map((u: any) => ({
          Usuario: u.username,
          Nombre_Completo: u.full_name,
          Correo_Institucional: u.email,
          Institucion: u.institution,
          Rol_Asignado: u.role,
          Estado_Cuenta: u.is_active ? "ACTIVO" : "INACTIVO",
          Cantidad_Permisos: u.permissions?.length ?? 0,
          Permisos_Detalle: u.permissions?.join(", ") || "",
        }))}
        exportFileName="tabla_8_1_directorio_usuarios_rbac"
        technicalInterpretation="Implementa el control de acceso basado en roles (RBAC) con tokens JWT criptográficos (algoritmo HS256), hashing Bcrypt de contraseñas y separación de privilegios según perfil de usuario."
        resultsExplanation="Garantiza que únicamente el personal autorizado de CENEPRED, INDECI o Gobiernos Regionales pueda ejecutar simulaciones de IA, reentrenar modelos o importar datasets oficiales."
        didacticGuide="1. Revise los usuarios registrados y su rol asignado. 2. La columna 'Estado' permite verificar si una cuenta está activa. 3. Haga clic en 'Guardar en Excel (.xlsx)' para exportar el directorio auditable de usuarios del sistema."
        limitations="El usuario administrador ('admin') no puede ser desactivado para asegurar la continuidad operativa de la plataforma."
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Usuario</th>
                <th className="py-2.5 px-3">Nombre Completo</th>
                <th className="py-2.5 px-3">Institución</th>
                <th className="py-2.5 px-3">Rol Asignado</th>
                <th className="py-2.5 px-3">Permisos Activos</th>
                <th className="py-2.5 px-3">Estado</th>
                <th className="py-2.5 px-3">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {usersList.map((u: any) => (
                <tr key={u.id} className="hover:bg-slate-800/40">
                  <td className="py-2.5 px-3 font-mono font-bold text-sky-400">{u.username}</td>
                  <td className="py-2.5 px-3 text-slate-200">
                    <div>{u.full_name}</div>
                    <div className="text-[10px] text-slate-400">{u.email}</div>
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">{u.institution}</td>
                  <td className="py-2.5 px-3 font-semibold text-amber-300">{u.role}</td>
                  <td className="py-2.5 px-3">
                    <div className="flex flex-wrap gap-1">
                      {u.permissions?.map((p: string) => (
                        <span
                          key={p}
                          className="px-1.5 py-0.5 text-[10px] bg-slate-800 text-slate-300 rounded font-mono"
                        >
                          {p}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        u.is_active
                          ? "bg-emerald-950 text-emerald-300 border border-emerald-700"
                          : "bg-red-950 text-red-300 border border-red-700"
                      }`}
                    >
                      {u.is_active ? "ACTIVO" : "INACTIVO"}
                    </span>
                  </td>
                  <td className="py-2.5 px-3">
                    {u.username !== "admin" && (
                      <button
                        type="button"
                        onClick={() => handleToggleUserStatus(u)}
                        className="px-2 py-1 text-[11px] bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700"
                      >
                        {u.is_active ? "Desactivar" : "Reactivar"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ScientificFigureCard>

      {/* Tabla 8.2: Matriz Oficial de Roles y Permisos RBAC */}
      <ScientificFigureCard
        figureNumber="Tabla 8.2"
        isTable={true}
        title="Matriz de Roles RBAC y Asignación de Permisos del Sistema"
        subtitle="Definición de privilegios de acceso para los 4 roles normativos del sistema"
        source="Políticas de Seguridad de la Información SIPGI-IA"
        units="Permisos y alcances funcionales"
        exportData={Object.entries(rolesCatalog).map(([roleName, rInfo]: [string, any]) => ({
          Rol_Sistema: roleName,
          Clave_Rol: rInfo.key,
          Descripcion_Perfil: rInfo.description,
          Cantidad_Permisos: rInfo.permissions?.length ?? 0,
          Permisos_Otorgados: rInfo.permissions?.join(", ") || "",
        }))}
        exportFileName="tabla_8_2_matriz_roles_permisos"
        technicalInterpretation="Matriz de control de acceso basada en el principio de mínimo privilegio (PoLP). El rol Administrador posee control total, Investigador reentrena modelos y gestiona datasets, Analista ejecuta simulaciones de exposición y genera reportes, y Usuario Consultor dispone de acceso de solo lectura."
        resultsExplanation="Evita modificaciones accidentales de modelos o datasets por parte de usuarios externos o consultores, garantizando la integridad de los resultados."
        didacticGuide="1. Identifique su rol de usuario para conocer qué acciones tiene habilitadas. 2. Los 4 roles están diseñados según el perfil del funcionario en el SINAGERD. 3. Puede exportar esta matriz en Excel con el botón superior."
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {Object.entries(rolesCatalog).map(([roleName, rInfo]: [string, any]) => (
            <div key={roleName} className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="flex items-center gap-2 text-xs font-bold text-sky-400">
                <Shield className="w-4 h-4" />
                {roleName} ({rInfo.key})
              </div>
              <p className="text-xs text-slate-300">{rInfo.description}</p>
              <div className="pt-1 flex flex-wrap gap-1">
                {rInfo.permissions.map((p: string) => (
                  <span
                    key={p}
                    className="px-1.5 py-0.5 text-[10px] bg-slate-900 text-slate-400 border border-slate-800 rounded font-mono"
                  >
                    {p}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </ScientificFigureCard>
    </div>
  );
};

