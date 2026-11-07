// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-lab-variables',
  imports: [RouterLink],
  templateUrl: './lab-variables.html',
  host: { class: 'page-host' },
})
export class LabVariablesPage extends DcPage {
  constructor() { super(); this.state = { mode: 'manual', off: { orient: true, dvias: true, flujo: true, pacum: true, pob: true, curv: true } }; }
  renderVals() {
    const s = this.state;
    const V = [
      ['Topográficas', [['elev', 'Elevación', 0.16], ['pend', 'Pendiente', 0.14], ['curv', 'Curvatura', 0.02], ['orient', 'Orientación', 0.005]]],
      ['Climáticas', [['pacum', 'Precip. acumulada anual', 0.07, 'r = 0.88 con precip. máxima'], ['pmax', 'Precip. máxima diaria', 0.11], ['p3', 'Precip. acumulada 3 días', 0.10], ['p7', 'Precip. acumulada 7 días', 0.09]]],
      ['Hidrológicas', [['twi', 'TWI', 0.18, 'VIF 6.8'], ['flujo', 'Acumulación de flujo', 0.15, 'r = 0.83 con TWI'], ['drio', 'Distancia a ríos', 0.21], ['ddren', 'Densidad de drenaje', 0.05]]],
      ['Territoriales', [['uso', 'Uso del suelo', 0.06], ['cob', 'Cobertura vegetal', 0.04], ['suelo', 'Tipo de suelo', 0.03], ['urb', 'Urbanización', 0.04], ['pob', 'Densidad poblacional', 0.03, 'Variable de exposición'], ['dvias', 'Distancia a vías', 0.008, 'Variable de exposición']]]
    ];
    const WHY = { orient: 'Información mutua < 0.02; sin relación física directa con la inundación.', dvias: 'Mide exposición, no susceptibilidad; se usa en el análisis de exposición.', flujo: 'Redundante con TWI (r = 0.83); se conserva TWI por mayor información mutua.', pacum: 'Redundante con precipitación máxima (r = 0.88).', pob: 'Mide exposición, no susceptibilidad; evitaría sesgo hacia zonas pobladas.', curv: 'Información mutua baja (0.02) y ruido en terreno plano.' };
    const flat = []; V.forEach(g => g[1].forEach(v => flat.push(v)));
    const groups = V.map(([name, vars]) => ({ name, count: vars.filter(v => !s.off[v[0]]).length + ' de ' + vars.length, vars: vars.map(([id, n, imp, flag]) => ({ n, imp: imp.toFixed(3).replace(/0+$/, '').replace(/\.$/, ''), w: Math.round(imp / 0.21 * 100) + '%', on: !s.off[id], bg: s.off[id] ? '#F6F8FB' : '#FFFFFF', hasFlag: !!flag, flag: flag || '', toggle: () => this.setState({ off: { ...s.off, [id]: !s.off[id] } }) })) }));
    const excluded = flat.filter(v => s.off[v[0]]).map(v => ({ n: v[1], why: WHY[v[0]] || '', border: WHY[v[0]] ? '#C9D3DF' : '#C23434' }));
    return {
      groups, excluded, hasExcl: excluded.length > 0, noExcl: excluded.length === 0,
      nSel: flat.length - excluded.length, isAuto: s.mode === 'auto',
      modes: [['manual', 'Selección manual'], ['auto', 'Selección automática']].map(([id, label]) => ({ label, sel: String(s.mode === id), bg: s.mode === id ? '#FFFFFF' : 'transparent', pick: () => this.setState({ mode: id }) })),
      applyAuto: () => this.setState({ off: { orient: true, dvias: true, flujo: true, pacum: true, pob: true, curv: true } })
    };
  }
}
