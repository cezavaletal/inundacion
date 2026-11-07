// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-calidad-datos',
  imports: [RouterLink],
  templateUrl: './calidad-datos.html',
  host: { class: 'page-host' },
})
export class CalidadDatosPage extends DcPage {
  constructor() { super(); this.state = { ds: 'final', sev: 'all', generated: false }; }
  renderVals() {
    const s = this.state;
    const ST = { ok: ['Aceptable', '#DDF2EE', '#0B7A6D', '#0E9F8E'], warn: ['Revisar', '#FDF3D2', '#6B4F00', '#F2C94C'], bad: ['Crítico', '#F9DCDC', '#A32A2A', '#C62E2E'] };
    const DATA = {
      final: {
        dims: [['Completitud', '97.6 %', 97.6, 'ok', '2.4 % de celdas con algún faltante'], ['Consistencia', '99.1 %', 99.1, 'ok', 'Rangos físicos válidos por variable'], ['Duplicados', '0.3 %', 70, 'ok', 'Celdas repetidas tras la integración'], ['Valores atípicos', '1.9 %', 60, 'warn', 'Lluvia > p99.9 y pendientes extremas'], ['Errores de coordenadas', '0 filas', 100, 'ok', 'Todas dentro de la máscara regional'], ['Resolución espacial', '30 m', 100, 'ok', 'Homogénea tras el remuestreo'], ['Desbalance de clases', '1 : 15', 25, 'bad', 'Inundado 6.2 % frente a 93.8 %']],
        issues: [['bad', 'Desbalance de clases', 'La clase positiva representa el 6.2 % de las celdas.', 'Usar class_weight o submuestreo'], ['warn', 'Valores atípicos', '1 204 celdas con lluvia diaria > 180 mm en 2017.', 'Verificar con estaciones'], ['warn', 'Completitud', 'Cobertura vegetal sin dato en 2.1 % de Tumbes.', 'Imputar clase «sin dato»'], ['ok', 'Duplicados', '312 celdas duplicadas en bordes de teselas.', 'Eliminar automáticamente']],
        cls: [6.2, 93.8], interp: 'Interpretación: con este desbalance la Accuracy no es informativa; priorizar Recall y AUC-PR y aplicar una estrategia de balanceo solo sobre el conjunto de entrenamiento.'
      },
      cp: {
        dims: [['Completitud', '99.4 %', 99.4, 'ok', 'Pocas filas sin población'], ['Consistencia', '96.0 %', 96, 'warn', 'Texto en columnas numéricas'], ['Duplicados', '0.4 %', 60, 'warn', 'Ubigeo repetido'], ['Valores atípicos', '0.2 %', 90, 'ok', 'Poblaciones fuera de rango'], ['Errores de coordenadas', '31 filas', 30, 'bad', 'Fuera del límite departamental'], ['Resolución espacial', 'Puntual', 100, 'ok', 'Coordenadas de centro poblado'], ['Desbalance de clases', 'No aplica', 100, 'ok', 'Dataset sin variable objetivo']],
        issues: [['bad', 'Errores de coordenadas', '31 filas con lat/lon invertidas o fuera de Piura.', 'Invertir ejes y revalidar'], ['warn', 'Consistencia', '6 filas con texto en pob_2017.', 'Corregir en origen'], ['warn', 'Duplicados', '12 ubigeos repetidos.', 'Conservar primera aparición']],
        cls: null, interp: 'Este dataset es de exposición y no tiene variable objetivo, por lo que el desbalance no aplica.'
      }
    };
    const D = DATA[s.ds];
    const dims = D.dims.map(([k, v, w, st, d]) => ({ k, v, d, w: w + '%', st: ST[st][0], bg: ST[st][1], fg: ST[st][2], bar: ST[st][3] }));
    const issues = D.issues.filter(i => s.sev === 'all' || i[0] === s.sev).map(([st, dim, d, a]) => ({ s: ST[st][0], bg: ST[st][1], fg: ST[st][2], dim, d, a }));
    const sevTabs = [['all', 'Todos'], ['bad', 'Críticos'], ['warn', 'Revisar'], ['ok', 'Aceptables']].map(([id, label]) => ({ label, sel: String(s.sev === id), bg: s.sev === id ? '#0B1F3A' : '#FFFFFF', fg: s.sev === id ? '#FFFFFF' : '#0F1B2D', border: s.sev === id ? '#0B1F3A' : '#C9D3DF', pick: () => this.setState({ sev: id }) }));
    const classes = D.cls ? [{ k: 'Inundado (1)', v: D.cls[0] + ' %', w: D.cls[0] + '%', c: '#C62E2E' }, { k: 'No inundado (0)', v: D.cls[1] + ' %', w: D.cls[1] + '%', c: '#3FAE9C' }] : [];
    return {
      dims, issues, sevTabs, classes, ds: s.ds, imbInterp: D.interp, generated: s.generated,
      setDs: (e) => this.setState({ ds: e.target.value, generated: false }),
      gen: () => this.setState({ generated: true })
    };
  }
}
