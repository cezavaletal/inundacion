import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

@Component({
  selector: 'app-topbar',
  imports: [RouterLink],
  templateUrl: './topbar.html',
  host: { style: 'display: block' },
})
export class Topbar extends DcPage {
  @Input() section = 'General';
  @Input() page = 'Dashboard ejecutivo';

  /** Sin caché: depende sólo de los inputs. */
  override get vm(): any {
    return this.renderVals();
  }

  renderVals() {
    return { section: this.section, page: this.page };
  }
}
