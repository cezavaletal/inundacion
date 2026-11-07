# Front Gerencia — Flood Intelligence (mock)

Implementación en Angular 20 del diseño UX/UI "Flood Intelligence — Diseño UX/UI".
**Todo es mock**: no hay llamadas al backend; cada página usa datos de demostración locales.

## Ejecutar

```bash
npm install
npm start          # http://localhost:4200  (redirige a /login)
npm run build
```

## Estructura

```
src/app/
  layout/            app-shell (sidebar + topbar con breadcrumbs), sidebar, topbar
  pages/<pantalla>/  una página standalone por artboard del diseño (lazy-loaded)
  shared/dc-page.ts  base: estado de UI local + view-model `vm` recalculado tras setState
  shared/route-map.ts  enlaces del diseño → rutas Angular
  app.routes.ts      rutas; `data.active/section/page` alimenta sidebar y breadcrumbs
```

## Rutas

| Ruta | Pantalla |
|---|---|
| /login | 01 Login (incluye recuperar contraseña) |
| /dashboard | 02 Dashboard ejecutivo |
| /notificaciones | 03 Centro de notificaciones |
| /explorador/mapa-nacional · analisis-zona · comparador · historial | 04–07 Explorador geoespacial |
| /datos/catalogo · importacion · detalle · procesamiento · calidad | 08–12 Datos y datasets |
| /eda/panel · climatico · topografico-hidrologico · territorial · correlaciones · distribucion-espacial | 13–18 EDA |
| /laboratorio/inicio · experimento · algoritmos · variables · entrenamiento · ejecucion | 19–24 Laboratorio de IA |
| /laboratorio/flujo | Flujo completo de entrenamiento (wizard) |
| /mapa-navegacion · /design-system | Arquitectura de información y design system |

Las páginas aún no diseñadas (módulos 6–9) enlazan a `/mapa-navegacion`.
Para conectar el backend, reemplazar los datos de `renderVals()` de cada página por servicios.
