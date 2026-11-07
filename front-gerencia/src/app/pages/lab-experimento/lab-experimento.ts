// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-experimento',
  imports: [RouterLink],
  templateUrl: './lab-experimento.html',
  host: { class: 'page-host' },
})
export class LabExperimentoPage extends DcPage {
  constructor() { super(); this.state = { regions: { Loreto: true }, split: 'spatial', metrics: { recall: true, aucpr: true, f1: true, auc: true }, saved: false }; }
  renderVals() {
    const s = this.state;
    const D = ['Tumbes', 'Piura', 'Lambayeque', 'La Libertad', 'Loreto'];
    const SP = [['random', 'Aleatoria', 'Mezcla celdas al azar.', 'No recomendada', '#A32A2A'], ['spatial', 'Bloques espaciales', 'Bloques de 10 km asignados completos a un conjunto.', 'Recomendada', '#0B7A6D'], ['temporal', 'Temporal', 'Entrena con años anteriores y prueba con los más recientes.', 'Para series', '#1F6FA8'], ['spt', 'Espacio-temporal', 'Combina bloques espaciales y corte por años.', 'Más exigente', '#1F6FA8']];
    const MT = [['recall', 'Recall (sensibilidad)', 'Prioridad: no omitir zonas afectadas'], ['aucpr', 'AUC-PR', 'Adecuada con clases desbalanceadas'], ['f1', 'F1-score', 'Equilibrio precisión / recall'], ['auc', 'AUC-ROC', 'Capacidad de ordenamiento global'], ['prec', 'Precision', 'Proporción de alertas correctas'], ['spec', 'Especificidad', 'Acierto en zonas no afectadas'], ['acc', 'Accuracy', 'Engañosa con 1 : 15; no usar como criterio principal']];
    const selRegions = D.filter(d => s.regions[d]);
    const selMetrics = MT.filter(m => s.metrics[m[0]]).map(m => m[1].split(' ')[0]);
    return {
      regions: D.map(d => ({ label: d, sel: String(!!s.regions[d]), bg: s.regions[d] ? '#0B1F3A' : '#FFFFFF', fg: s.regions[d] ? '#FFFFFF' : '#0F1B2D', border: s.regions[d] ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ regions: { ...s.regions, [d]: !s.regions[d] }, saved: false }) })),
      splits: SP.map(([id, t, d, tag, tagC]) => ({ t, d, tag, tagC, sel: String(s.split === id), border: s.split === id ? '2px solid #1D5FD1' : '1px solid #DDE3EA', bg: s.split === id ? '#E8F0FD' : '#FFFFFF', pick: () => this.setState({ split: id, saved: false }) })),
      randomWarn: s.split === 'random',
      metrics: MT.map(([id, n, note]) => ({ n, note, nc: id === 'acc' ? '#8A3E06' : '#5B6B80', on: !!s.metrics[id], toggle: () => this.setState({ metrics: { ...s.metrics, [id]: !s.metrics[id] }, saved: false }) })),
      summary: [{ k: 'Dataset', v: 'loreto_v0' }, { k: 'Región', v: selRegions.length ? selRegions.join(', ') : 'Sin seleccionar' }, { k: 'Periodo', v: '2000–2025' }, { k: 'División', v: SP.find(x => x[0] === s.split)[1] }, { k: 'Métricas', v: selMetrics.join(', ') || 'Ninguna' }, { k: 'Estado', v: 'Borrador' }],
      saved: s.saved, save: () => this.setState({ saved: true })
    };
  }
}
