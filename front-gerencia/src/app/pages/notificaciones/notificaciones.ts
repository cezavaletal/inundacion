// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-notificaciones',
  imports: [RouterLink],
  templateUrl: './notificaciones.html',
  host: { class: 'page-host' },
})
export class NotificacionesPage extends DcPage {
  constructor() { super(); this.state = { tab: 'all', read: { n4: true, n5: true, n6: true } }; }
  renderVals() {
    const I = {
      alert: 'M12 3l9 16H3zM12 10v4M12 17v.5',
      proc: 'M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3M18 3v4h-4M6 21v-4h4',
      err: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v6M12 16.5v.5',
      data: 'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6'
    };
    const N = [
      { id: 'n1', cat: 'Errores', type: 'err', t: 'Error de procesamiento PRC-0112', d: 'Remuestreo del DEM de Piura detenido: CRS de origen no declarado en el archivo.', time: 'Hoy · 09:31', href: 'Procesamiento.dc.html', action: 'Ver proceso' },
      { id: 'n2', cat: 'Alertas', type: 'alert', t: 'Validación fallida en dataset', d: 'Centros poblados: 3 columnas con coordenadas fuera del límite nacional.', time: 'Hoy · 08:17', href: 'CalidadDatos.dc.html', action: 'Revisar calidad' },
      { id: 'n3', cat: 'Datasets', type: 'data', t: 'Dataset actualizado', d: 'Precipitación diaria (PISCO) agregó los registros de octubre 2026.', time: 'Hoy · 06:00', href: 'DetalleDataset.dc.html', action: 'Ver dataset' },
      { id: 'n4', cat: 'Procesos', type: 'proc', t: 'Proceso finalizado PRC-0109', d: 'Homogeneización de CRS a EPSG:32717 completada en 4 capas.', time: 'Ayer · 18:42', href: 'Procesamiento.dc.html', action: 'Ver resultado' },
      { id: 'n5', cat: 'Datasets', type: 'data', t: 'Nuevo dataset importado', d: 'Red hidrográfica (ANA) importada por Analista · 12 capas.', time: 'Ayer · 11:05', href: 'Catalogo.dc.html', action: 'Abrir catálogo' },
      { id: 'n6', cat: 'Modelos', type: 'proc', t: 'Modelo Campeón en Producción', d: 'Híbrido 1 (Spatial OOF Stacking) publicado con PR-AUC 0.9997 y calibración espacial.', time: 'Sistema', href: 'Dashboard.dc.html', action: 'Ver métricas' },
      { id: 'n7', cat: 'Alertas', type: 'alert', t: 'Directiva Operativa INDECI', d: 'Se recomienda cota de seguridad de 35 msnm en sectores críticos de la llanura baja.', time: 'Hoy · 07:30', href: 'Dashboard.dc.html', action: 'Ver mapa' }
    ];
    const colors = { err: ['#F9DCDC', '#A32A2A'], alert: ['#FDF3D2', '#6B4F00'], proc: ['#DDF2EE', '#0B7A6D'], data: ['#E5F1FB', '#1F6FA8'] };
    const read = this.state.read;
    const cats = ['Todas', 'Alertas', 'Procesos', 'Entrenamientos', 'Errores', 'Datasets', 'Modelos'];
    const ids = ['all', 'Alertas', 'Procesos', 'Entrenamientos', 'Errores', 'Datasets', 'Modelos'];
    const tab = this.state.tab;
    const tabs = cats.map((label, i) => {
      const id = ids[i]; const sel = tab === id;
      return { label, count: id === 'all' ? N.length : N.filter(n => n.cat === id).length, sel: String(sel), bg: sel ? '#0B1F3A' : '#FFFFFF', fg: sel ? '#FFFFFF' : '#0F1B2D', border: sel ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ tab: id }) };
    });
    const list = N.filter(n => tab === 'all' || n.cat === tab);
    const items = list.map(n => {
      const r = !!read[n.id];
      return { ...n, icon: I[n.type], iconBg: colors[n.type][0], iconFg: colors[n.type][1], rowBg: r ? '#FFFFFF' : '#F7FAFF', weight: r ? '500' : '700', dot: r ? 'transparent' : '#1D5FD1', toggleLabel: r ? 'Marcar como no leída' : 'Marcar como leída', toggle: () => this.setState({ read: { ...read, [n.id]: !r } }) };
    });
    const unread = N.filter(n => !read[n.id]).length;
    const emptyMap = {
      Entrenamientos: ['Aún no hay entrenamientos', 'Aquí verás entrenamientos completados, fallidos o cancelados cuando se ejecute el primer experimento con datos reales.'],
      Modelos: ['Sin cambios de estado de modelos', 'Las publicaciones, activaciones y desactivaciones de versiones aparecerán aquí.']
    };
    const e = emptyMap[tab] || ['Sin notificaciones', 'No hay avisos de este tipo.'];
    return {
      tabs, items, hasItems: items.length > 0, empty: items.length === 0,
      emptyTitle: e[0], emptyText: e[1],
      unreadText: unread === 0 ? 'Todo al día.' : unread + ' sin leer · alertas del sistema, procesos, entrenamientos, errores, datasets y modelos',
      markAll: () => this.setState({ read: N.reduce((a, n) => ({ ...a, [n.id]: true }), {}) })
    };
  }
}
