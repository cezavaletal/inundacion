// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-mapa-navegacion',
  imports: [RouterLink],
  templateUrl: './mapa-navegacion.html',
})
export class MapaNavegacionPage extends DcPage {
  renderVals() {
    const cycleLabels = ['Datos','EDA','Preparación','Entrenamiento','Validación','Comparación','Selección','Publicación','Predicción','Exposición','Reportes'];
    const cycle = cycleLabels.map((label, i) => ({ label, arrow: i < cycleLabels.length - 1 }));
    const built = { '01': 'Login.dc.html', '02': 'Dashboard.dc.html', '03': 'Notificaciones.dc.html', '04': 'MapaNacional.dc.html', '05': 'AnalisisZona.dc.html', '06': 'ComparadorMapas.dc.html', '07': 'HistorialGeo.dc.html', '08': 'Catalogo.dc.html', '09': 'Importacion.dc.html', '10': 'DetalleDataset.dc.html', '11': 'Procesamiento.dc.html', '12': 'CalidadDatos.dc.html', '13': 'EDAPanel.dc.html', '14': 'EDAClimatico.dc.html', '15': 'EDATopoHidro.dc.html', '16': 'EDATerritorial.dc.html', '17': 'EDACorrelaciones.dc.html', '18': 'EDAEspacial.dc.html', '19': 'LabInicio.dc.html', '20': 'LabExperimento.dc.html', '21': 'LabAlgoritmos.dc.html', '22': 'LabVariables.dc.html', '23': 'LabEntrenamiento.dc.html', '24': 'LabEjecucion.dc.html' };
    const raw = [
      ['M1','General','E1',[['01','Login'],['02','Dashboard ejecutivo'],['03','Centro de notificaciones','E2']]],
      ['M2','Explorador geoespacial','E2',[['04','Mapa interactivo nacional','E1'],['05','Análisis geográfico de zona'],['06','Comparador de mapas'],['07','Historial geoespacial']]],
      ['M3','Datos y datasets','E2',[['08','Catálogo de datasets'],['09','Importación de datasets'],['10','Detalle de dataset'],['11','Procesamiento geoespacial'],['12','Calidad de datos']]],
      ['M4','Análisis exploratorio (EDA)','E3',[['13','Panel EDA'],['14','Análisis climático'],['15','Topográfico e hidrológico'],['16','Análisis territorial'],['17','Correlaciones y relaciones'],['18','Distribución espacial de eventos']]],
      ['M5','Laboratorio de IA','E3',[['19','Inicio del laboratorio'],['20','Configuración de experimentos'],['21','Selección de algoritmos'],['22','Feature selection'],['23','Configuración de entrenamiento'],['24','Ejecución de entrenamiento'],['25','Optimización de hiperparámetros','E4'],['26','Validación cruzada','E4'],['27','Evaluación de modelos','E4'],['28','Explicabilidad (SHAP)','E4'],['29','Pruebas estadísticas','E4'],['30','Comparación de modelos','E4'],['31','Selección del mejor modelo','E4'],['32','Registro de experimentos','E4']]],
      ['M6','Gestión y publicación de modelos','E4',[['33','Registro de modelos'],['34','Detalle del modelo'],['35','Publicación de modelos'],['36','Monitoreo de modelos']]],
      ['M7','Predicciones y exposición','E5',[['37','Nueva predicción'],['38','Resultado de predicción'],['39','Análisis de exposición'],['40','Comparación de escenarios'],['41','Historial de predicciones']]],
      ['M8','Reportes','E5',[['42','Centro de reportes'],['43','Generador de reportes'],['44','Historial de reportes']]],
      ['M9','Administración','E5',[['45','Gestión de usuarios'],['46','Roles y permisos'],['47','Bitácora de auditoría'],['48','Configuración general'],['49','Perfil de usuario']]]
    ];
    const modules = raw.map(([code, name, e, pages]) => ({
      code, name,
      count: pages.length + (pages.length === 1 ? ' página' : ' páginas'),
      pages: pages.map(([id, t, pe]) => {
        const isBuilt = !!built[id];
        return {
          id, t, e: isBuilt ? ((pe || e) + ' ✓') : (pe || e),
          built: isBuilt, notBuilt: !isBuilt, href: built[id] || '',
          bg: isBuilt ? '#E8F0FD' : 'transparent',
          numColor: isBuilt ? '#1D5FD1' : '#7A889B',
          tagColor: isBuilt ? '#1D5FD1' : '#7A889B'
        };
      })
    }));
    const flows = [
      { e: 'E1', name: 'Entrenamiento de IA (23 etapas)', path: 'Wizard: dataset → calidad → EDA → variables → división espacial/temporal → algoritmos → entrenamiento → validación → SHAP → comparación con índice por reglas → selección → publicación → predicción → monitoreo.' },
      { e: 'E4', name: 'Publicación de modelos', path: '31 Selección → 34 Detalle → 35 Validar requisitos → aprobación → activar versión → desactivar anterior → 36 Monitoreo.' },
      { e: 'E5', name: 'Predicciones', path: '37 Nueva predicción → 38 Resultado → 39 Exposición → 40 Escenarios (simulación, no pronóstico oficial) → 41 Historial.' },
      { e: 'E5', name: 'Generación de reportes', path: '42 Centro → 43 Generador (tipo, región, modelo, mapas, tablas) → PDF / DOCX / XLSX → 44 Historial y descarga.' }
    ];
    return { cycle, modules, flows };
  }
}
