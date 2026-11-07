import { Directive } from '@angular/core';
import { linkFor } from './route-map';

/**
 * Base de las páginas mock. Cada página guarda su estado de UI local y
 * expone un view-model (`vm`) calculado en `renderVals()` a partir de ese
 * estado. No hay llamadas al backend: todos los datos son de demostración.
 */
@Directive()
export abstract class DcPage {
  state: any = {};
  props: any = {};
  private cachedVm: any;

  /** View-model de la plantilla; se recalcula sólo tras `setState`. */
  get vm(): any {
    if (this.cachedVm === undefined) this.cachedVm = this.renderVals();
    return this.cachedVm;
  }

  setState(patch: any): void {
    const next = typeof patch === 'function' ? patch(this.state) : patch;
    this.state = { ...this.state, ...next };
    this.invalidate();
  }

  protected invalidate(): void {
    this.cachedVm = undefined;
  }

  /** Traduce un enlace del diseño (`Dashboard.dc.html`) a su ruta Angular. */
  link(file: string): string {
    return linkFor(file);
  }

  abstract renderVals(): any;
}
