// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-login',
  imports: [RouterLink],
  templateUrl: './login.html',
})
export class LoginPage extends DcPage {
  constructor() { super(); this.state = { mode: 'login', showPw: false }; }
  renderVals() {
    const R = [[8,11],[6,14],[1,15],[0,16],[0,17],[1,17],[1,16],[2,15],[3,16],[3,18],[4,18],[5,17],[5,16],[6,16],[7,17],[8,18],[9,18],[10,19],[11,19],[12,19],[13,19],[14,19],[15,18],[16,17]];
    const pal = ['#B7E1EE','#3FAE9C','#F2C94C','#EE8434','#C62E2E'];
    const lvl = (x, y) => {
      const n = ((x * 73 + y * 151) % 17) / 17; const d = x - R[y][0];
      if (y <= 6 && d <= 3) return n < 0.5 ? 4 : 3;
      if (y >= 7 && y <= 10 && d <= 2) return n < 0.4 ? 3 : 2;
      if (x >= 10 && y <= 9) return (x + y) % 5 === 0 ? 3 : (n < 0.5 ? 2 : 1);
      if (d <= 1) return n < 0.3 ? 2 : 1;
      return n < 0.6 ? 0 : 1;
    };
    const cells = [];
    for (let y = 0; y < R.length; y++) for (let x = 0; x < 20; x++) {
      const inside = x >= R[y][0] && x <= R[y][1];
      cells.push({ bg: inside ? pal[lvl(x, y)] : 'transparent' });
    }
    const m = this.state.mode;
    return {
      cells,
      points: ['Laboratorio con 5 modelos y validación espacial', 'Mapas de susceptibilidad en 5 niveles', 'Reportes científicos, operacionales y ejecutivos'],
      isLogin: m === 'login', isRecover: m === 'recover', isSent: m === 'sent',
      pwType: this.state.showPw ? 'text' : 'password',
      pwLabel: this.state.showPw ? 'Ocultar' : 'Mostrar',
      togglePw: () => this.setState({ showPw: !this.state.showPw }),
      goRecover: () => this.setState({ mode: 'recover' }),
      goLogin: () => this.setState({ mode: 'login' }),
      sendLink: () => this.setState({ mode: 'sent' })
    };
  }
}
