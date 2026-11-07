import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

type Child = [id: string, label: string];
type Mod = [id: string, label: string, icon: string, children: Child[]];

const BUILT: Record<string, string> = {
  '02': 'Dashboard.dc.html', '03': 'Notificaciones.dc.html', '04': 'MapaNacional.dc.html', '05': 'AnalisisZona.dc.html',
  '06': 'ComparadorMapas.dc.html', '07': 'HistorialGeo.dc.html', '08': 'Catalogo.dc.html', '09': 'Importacion.dc.html',
  '10': 'DetalleDataset.dc.html', '11': 'Procesamiento.dc.html', '12': 'CalidadDatos.dc.html', '13': 'EDAPanel.dc.html',
  '14': 'EDAClimatico.dc.html', '15': 'EDATopoHidro.dc.html', '16': 'EDATerritorial.dc.html', '17': 'EDACorrelaciones.dc.html',
  '18': 'EDAEspacial.dc.html', '19': 'LabInicio.dc.html', '20': 'LabExperimento.dc.html', '21': 'LabAlgoritmos.dc.html',
  '22': 'LabVariables.dc.html', '23': 'LabEntrenamiento.dc.html', '24': 'LabEjecucion.dc.html', FL: 'FlujoIA.dc.html',
};

const MODULES: Mod[] = [
  ['M1', 'General', 'M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', [['02', 'Dashboard ejecutivo'], ['03', 'Notificaciones']]],
  ['M2', 'Explorador geoespacial', 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14', [['04', 'Mapa nacional'], ['05', 'Análisis de zona'], ['06', 'Comparador de mapas'], ['07', 'Historial geoespacial']]],
  ['M3', 'Datos y datasets', 'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3', [['08', 'Catálogo'], ['09', 'Importación'], ['11', 'Procesamiento'], ['12', 'Calidad de datos']]],
  ['M4', 'Análisis exploratorio', 'M4 20V10M10 20V4M16 20v-7M22 20H2', [['13', 'Panel EDA'], ['14', 'Climático'], ['15', 'Topográfico e hidrológico'], ['16', 'Territorial'], ['17', 'Correlaciones'], ['18', 'Distribución espacial']]],
  ['M5', 'Laboratorio de IA', 'M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3', [['19', 'Inicio'], ['20', 'Nuevo experimento'], ['21', 'Algoritmos'], ['22', 'Variables'], ['23', 'Entrenamiento'], ['24', 'Ejecución'], ['FL', 'Flujo completo'], ['30', 'Comparación de modelos'], ['32', 'Registro de experimentos']]],
  ['M6', 'Modelos', 'M12 3l9 5-9 5-9-5 9-5zM3 13l9 5 9-5', [['33', 'Registro de modelos'], ['35', 'Publicación'], ['36', 'Monitoreo']]],
  ['M7', 'Predicciones', 'M3 12c2.5-3 5-3 7.5 0s5 3 7.5 0 3-2 3-2M3 17c2.5-3 5-3 7.5 0s5 3 7.5 0 3-2 3-2M12 3v5', [['37', 'Nueva predicción'], ['39', 'Exposición'], ['40', 'Escenarios'], ['41', 'Historial']]],
  ['M8', 'Reportes', 'M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6', [['42', 'Centro de reportes'], ['43', 'Generador'], ['44', 'Historial']]],
  ['M9', 'Administración', 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z', [['45', 'Usuarios'], ['46', 'Roles y permisos'], ['47', 'Auditoría'], ['48', 'Configuración']]],
];

const LAB_IDS = ['19', '20', '21', '22', '23', '24', '25', '26', '27', '28', '29', '30', '31', '32', 'FL'];

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink],
  templateUrl: './sidebar.html',
  host: { style: 'display: flex' },
})
export class Sidebar extends DcPage {
  constructor() {
    super();
    this.state = { collapsed: false };
  }

  /** Id de la página activa (ver `data.active` en las rutas). */
  @Input() set active(value: string) {
    this.props = { ...this.props, active: value };
    this.invalidate();
  }

  renderVals() {
    const active = String(this.props.active ?? '02');
    const hrefOf = (id: string) => BUILT[id] || 'Main.dc.html';
    const expanded = !this.state.collapsed;
    const modules = MODULES.map(([id, label, d, kids]) => {
      const ids = kids.map((k) => k[0]);
      const isActive = ids.includes(active) || (id === 'M5' && LAB_IDS.includes(active)) || (id === 'M3' && active === '10');
      return {
        label, d, href: hrefOf(kids[0][0]),
        bg: isActive ? '#1D5FD1' : 'transparent',
        fg: isActive ? '#FFFFFF' : '#C9D6E8',
        weight: isActive ? '600' : '500',
        open: isActive && expanded,
        children: kids.map(([cid, t]) => ({
          t, href: hrefOf(cid),
          fg: cid === active ? '#FFFFFF' : '#9FB4CF',
          bg: cid === active ? '#13294B' : 'transparent',
        })),
      };
    });
    return {
      modules, expanded,
      width: expanded ? '248px' : '72px',
      toggle: () => this.setState({ collapsed: !this.state.collapsed }),
      toggleLabel: expanded ? 'Contraer menú' : 'Expandir menú',
      toggleIcon: expanded ? 'M15 6l-6 6 6 6' : 'M9 6l6 6-6 6',
    };
  }
}
