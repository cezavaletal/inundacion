import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';
import { AuthService } from '../../services/auth.service';
import { DashboardApiService } from '../../services/dashboard-api.service';

@Component({
  selector: 'app-topbar',
  imports: [RouterLink],
  templateUrl: './topbar.html',
  host: { style: 'display: block' },
})
export class Topbar extends DcPage {
  @Input() section = 'General';
  @Input() page = 'Dashboard ejecutivo';

  constructor(
    private auth: AuthService,
    private dashboardApi: DashboardApiService
  ) {
    super();
  }

  /** Sin caché: depende de los inputs y del estado del usuario. */
  override get vm(): any {
    return this.renderVals();
  }

  renderVals() {
    const user = this.auth.currentUser();
    const isLive = this.dashboardApi.isLiveApi();
    const initials = user?.fullName
      ? user.fullName
          .split(' ')
          .slice(0, 2)
          .map((n) => n[0])
          .join('')
          .toUpperCase()
      : 'AD';

    return {
      section: this.section,
      page: this.page,
      userName: user?.fullName || 'Directorio Ejecutivo',
      userRole: `Rol: ${user?.role || 'Directivo'}`,
      initials,
      isLive,
    };
  }
}
