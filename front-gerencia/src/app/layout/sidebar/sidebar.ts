import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';
import { DashboardApiService } from '../../services/dashboard-api.service';

type Child = [id: string, label: string];
type Mod = [id: string, label: string, icon: string, children: Child[]];

const BUILT: Record<string, string> = {
  '02': 'Dashboard.dc.html',
  '03': 'Notificaciones.dc.html',
  '04': 'MapaNacional.dc.html',
  '05': 'AnalisisZona.dc.html',
  '06': 'ComparadorMapas.dc.html',
  '07': 'HistorialGeo.dc.html',
};

const MODULES: Mod[] = [
  ['M1', 'General', 'M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', [['02', 'Dashboard ejecutivo'], ['03', 'Notificaciones']]],
  ['M2', 'Explorador geoespacial', 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14', [['04', 'Mapa nacional'], ['05', 'Análisis de zona'], ['06', 'Comparador de mapas'], ['07', 'Historial geoespacial']]],
];

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink],
  templateUrl: './sidebar.html',
  host: { style: 'display: flex' },
})
export class Sidebar extends DcPage {
  constructor(private dashboardApi: DashboardApiService) {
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
    const hrefOf = (id: string) => BUILT[id] || 'Dashboard.dc.html';
    const expanded = !this.state.collapsed;
    const modules = MODULES.map(([id, label, d, kids]) => {
      const ids = kids.map((k) => k[0]);
      const isActive = ids.includes(active);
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

    const sum = this.dashboardApi.lastSummary();
    const activeModelName = sum?.active_ai_model?.display_name?.split('(')[0]?.trim() || 'Híbrido 1: RF+XGB Stacking';
    const activeModelStatus = sum ? `PR-AUC: ${(sum.active_ai_model.metrics_test.pr_auc * 100).toFixed(1)}% · Certificado` : 'En producción';

    return {
      modules, expanded,
      width: expanded ? '248px' : '72px',
      activeModelName,
      activeModelStatus,
      toggle: () => this.setState({ collapsed: !this.state.collapsed }),
      toggleLabel: expanded ? 'Contraer menú' : 'Expandir menú',
      toggleIcon: expanded ? 'M15 6l-6 6 6 6' : 'M9 6l6 6-6 6',
    };
  }
}
