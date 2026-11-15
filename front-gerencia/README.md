# Front Gerencia — Flood Intelligence (Portal Ejecutivo SIPGI-IA)

Implementación en **Angular 20** del diseño UX/UI "Flood Intelligence" concebida como el **Portal Ejecutivo Gerencial Post-Entrenamiento (Fase 8 CRISP-DM)** del proyecto SIPGI-IA.

---

## 🎯 Propósito y Separación Arquitectónica

* **Streamlit (`streamlit_app/`):** Laboratorio de Ingeniería de IA, I+D y Experimentación Científica. Orientado a Científicos de Datos para entrenar modelos, sintonizar con Optuna, evaluar curvas ROC/PR y explorar interpretabilidad SHAP.
* **Angular (`front-gerencia/`):** Portal Ejecutivo y de Gobernanza para Ministros, Gobernadores Regionales, Directores de INDECI / CENEPRED y Jefes de Operaciones. Opera en **Modo Consulta (Read-Only Post-Entrenamiento)** para monitorear el territorio, consultar el Modelo Campeón activo y descargar reportes oficiales.

---

## 🚀 Conexión con la API REST (FastAPI)

La aplicación se comunica en tiempo real con el backend de FastAPI en `http://localhost:8000/api/v1` mediante servicios tipados (`HttpClient` y RxJS):

* `AuthService`: Gestión de sesión JWT e interceptor HTTP automático (`auth.interceptor.ts`).
* `DashboardApiService`: Consume `GET /api/v1/dashboard/summary` (KPIs macro, superficie CENEPRED a 5 niveles, modelo activo y evolución temporal).
* `GeoExplorerApiService`: Consume `GET /api/v1/geo/explorer` y `POST /api/v1/exposure/analyze`.
* `ModelsApiService`: Consume `GET /api/v1/models` para exhibir el modelo campeón.
* `ReportsApiService`: Descarga con un solo clic los reportes tripartitos certificados (PDF, Word, Excel).

> **Resiliencia y Modo Híbrido:** Si el backend FastAPI no está corriendo, la aplicación recurre automáticamente al *Modo Demostración Local* sin interrumpir la experiencia de usuario.

---

## 💻 Comandos de Ejecución

```bash
# 1. Instalar dependencias
npm install

# 2. Iniciar servidor de desarrollo (http://localhost:4200)
npm start

# 3. Compilar para producción
npm run build
```

---

## 🧭 Estructura del Código

```
src/
  app/
    environments/      configuración de URLs de API (environment.ts)
    services/          servicios HTTP tipados (dashboard, geo, models, reports, auth)
    layout/            app-shell, sidebar reactiva y topbar con sesión
    pages/             páginas standalone (dashboard, mapa-nacional, notificaciones, etc.)
    shared/dc-page.ts  base con estado local y soporte para datos en vivo/fallback
```
