/** Mapa de artboards del diseño → rutas de la app. */
export const ROUTE_BY_FILE: Record<string, string> = {
  'Login.dc.html': '/dashboard',
  'Main.dc.html': '/mapa-navegacion',
  'DesignSystem.dc.html': '/design-system',
  'Dashboard.dc.html': '/dashboard',
  'Notificaciones.dc.html': '/notificaciones',
  'MapaNacional.dc.html': '/explorador/mapa-nacional',
  'AnalisisZona.dc.html': '/explorador/analisis-zona',
  'ComparadorMapas.dc.html': '/explorador/comparador',
  'HistorialGeo.dc.html': '/explorador/historial',
  'Catalogo.dc.html': '/datos/catalogo',
  'Importacion.dc.html': '/datos/importacion',
  'DetalleDataset.dc.html': '/datos/detalle',
  'Procesamiento.dc.html': '/datos/procesamiento',
  'CalidadDatos.dc.html': '/datos/calidad',
  'EDAPanel.dc.html': '/eda/panel',
  'EDAClimatico.dc.html': '/eda/climatico',
  'EDATopoHidro.dc.html': '/eda/topografico-hidrologico',
  'EDATerritorial.dc.html': '/eda/territorial',
  'EDACorrelaciones.dc.html': '/eda/correlaciones',
  'EDAEspacial.dc.html': '/eda/distribucion-espacial',
  'LabInicio.dc.html': '/laboratorio/inicio',
  'LabExperimento.dc.html': '/laboratorio/experimento',
  'LabAlgoritmos.dc.html': '/laboratorio/algoritmos',
  'LabVariables.dc.html': '/laboratorio/variables',
  'LabEntrenamiento.dc.html': '/laboratorio/entrenamiento',
  'LabEjecucion.dc.html': '/laboratorio/ejecucion',
  'FlujoIA.dc.html': '/laboratorio/flujo'
};

/** Páginas aún no diseñadas apuntan al mapa de navegación. */
export function linkFor(file: string): string {
  return ROUTE_BY_FILE[file] ?? '/mapa-navegacion';
}
