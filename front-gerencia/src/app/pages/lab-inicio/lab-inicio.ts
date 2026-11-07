// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-inicio',
  imports: [RouterLink],
  templateUrl: './lab-inicio.html',
  host: { class: 'page-host' },
})
export class LabInicioPage extends DcPage {
  constructor() { super(); this.state = { f: 'all' }; }
  renderVals() {
    const E = [{ id: 'EXP-0001', n: 'Susceptibilidad costa norte', ds: 'costa_norte_v0', m: '5 + índice', u: 'Investigador/a', s: 'Borrador', k: 'draft', href: 'FlujoIA.dc.html' }, { id: 'EXP-0002', n: 'Llanuras amazónicas Loreto', ds: 'loreto_v0', m: '3 + índice', u: 'Investigador/a', s: 'Pendiente', k: 'pend', href: 'LabExperimento.dc.html' }];
    const C = { draft: ['#EEF1F5', '#4A5A70'], pend: ['#FDF3D2', '#6B4F00'] };
    const list = E.filter(e => this.state.f === 'all' || e.k === this.state.f);
    return {
      exps: list.map(e => ({ ...e, bg: C[e.k][0], fg: C[e.k][1] })), hasExp: list.length > 0, noExp: list.length === 0,
      filters: [['all', 'Todos'], ['draft', 'Borradores'], ['pend', 'Pendientes'], ['run', 'En ejecución']].map(([id, label]) => ({ label, sel: String(this.state.f === id), bg: this.state.f === id ? '#0B1F3A' : '#FFFFFF', fg: this.state.f === id ? '#FFFFFF' : '#0F1B2D', border: this.state.f === id ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ f: id }) })),
      kpis: [{ k: 'Experimentos', v: '2', s: '1 borrador · 1 pendiente', size: '24px' }, { k: 'Modelos entrenados', v: '0', s: 'sin ejecuciones', size: '24px' }, { k: 'En ejecución', v: '0', s: 'cola vacía', size: '24px' }, { k: 'Pendientes', v: '1', s: 'esperando configuración', size: '24px' }, { k: 'Mejor modelo', v: '—', s: 'requiere comparación', size: '24px' }, { k: 'Último entrenamiento', v: '—', s: 'ninguno', size: '24px' }],
      algos: [['Random Forest', 'Ensamble de árboles; robusto y explicable.'], ['XGBoost', 'Boosting de gradiente con regularización.'], ['LightGBM', 'Boosting rápido para muchos datos.'], ['RF + XGBoost', 'Ensamble que combina ambos.'], ['CNN + LSTM', 'Patrones espaciales y temporales.'], ['Índice por reglas', 'Línea base de referencia, siempre incluida.']].map(([n, d], i) => ({ n, d, bg: i === 5 ? '#F6F8FB' : '#FFFFFF' }))
    };
  }
}
