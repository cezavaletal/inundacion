// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-design-system',
  imports: [],
  templateUrl: './design-system.html',
})
export class DesignSystemPage extends DcPage {
  renderVals() {
    const ui = [
      { name: 'Azul marino', hex: '#0B1F3A', use: 'navegación' },
      { name: 'Marino 2', hex: '#13294B', use: 'hover sidebar' },
      { name: 'Azul tecnológico', hex: '#1D5FD1', use: 'acción principal' },
      { name: 'Celeste', hex: '#4BA3E3', use: 'información' },
      { name: 'Turquesa', hex: '#0E9F8E', use: 'positivo' },
      { name: 'Texto', hex: '#0F1B2D', use: 'texto principal' },
      { name: 'Texto 2', hex: '#4A5A70', use: 'secundario' },
      { name: 'Gris claro', hex: '#F3F5F8', use: 'fondo de trabajo' },
      { name: 'Blanco', hex: '#FFFFFF', use: 'superficies' }
    ];
    const risk = [
      { name: 'Muy bajo', short: 'MB', hex: '#B7E1EE', soft: '#E3F3F8', ink: '#1E5466' },
      { name: 'Bajo', short: 'B', hex: '#3FAE9C', soft: '#DDF2EE', ink: '#1C5D53' },
      { name: 'Moderado', short: 'M', hex: '#F2C94C', soft: '#FDF3D2', ink: '#6B4F00' },
      { name: 'Alto', short: 'A', hex: '#EE8434', soft: '#FDE6D3', ink: '#8A3E06' },
      { name: 'Muy alto', short: 'MA', hex: '#C62E2E', soft: '#F9DCDC', ink: '#8C1D1D' }
    ];
    const states = [
      { name: 'Pendiente', bg: '#EEF1F5', fg: '#4A5A70' },
      { name: 'Preparando datos', bg: '#E5F1FB', fg: '#1F6FA8' },
      { name: 'Entrenando', bg: '#E8F0FD', fg: '#1D5FD1' },
      { name: 'Validando', bg: '#E8F0FD', fg: '#1D5FD1' },
      { name: 'Evaluando', bg: '#EFEAFB', fg: '#5B3FB0' },
      { name: 'Completado', bg: '#DDF2EE', fg: '#0B7A6D' },
      { name: 'Fallido', bg: '#F9DCDC', fg: '#A32A2A' },
      { name: 'Cancelado', bg: '#EEF1F5', fg: '#5B6B80' }
    ];
    const rows = [
      { n: 'Red hidrográfica nacional', f: 'SHP', res: '1:100 000', v: 'Validado', bg: '#DDF2EE', fg: '#0B7A6D' },
      { n: 'Precipitación diaria (PISCO)', f: 'NetCDF', res: '0.1°', v: 'En revisión', bg: '#FDF3D2', fg: '#6B4F00' },
      { n: 'Centros poblados 2017', f: 'CSV', res: 'Puntual', v: 'Con errores', bg: '#F9DCDC', fg: '#A32A2A' }
    ];
    return { ui, risk, states, rows };
  }
}
