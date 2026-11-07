// @ts-nocheck -- view-model mock portado 1:1 desde el diseño (datos de demostración sin tipar).
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DcPage } from '../../shared/dc-page';

/** Mock: datos de demostración, sin conexión al backend. */
@Component({
  selector: 'app-flujo-ia',
  imports: [RouterLink],
  templateUrl: './flujo-ia.html',
  host: { class: 'page-host' },
})
export class FlujoIaPage extends DcPage {
  constructor() { super(); this.state = { cur: 3, showLog: false, saved: false }; }
  renderVals() {
    const NR = 'Sin resultados. Se generarán cuando la etapa se ejecute con datos reales.';
    const NI = 'Pendiente: la interpretación se redacta a partir de los resultados reales de la etapa.';
    const S = [
      ['Datos','Seleccionar dataset','Elegir el dataset integrado que alimentará el experimento.',[['Dataset','costa_norte_v0 (DEMO)'],['Región','Piura, Tumbes, Lambayeque'],['Periodo','2000–2025'],['Resolución','30 m']],'Catálogo de datasets validados (página 08).','Se fija la versión del dataset para garantizar reproducibilidad.','El dataset tiene CRS homogéneo y cobertura completa de la región.','cfg'],
      ['Datos','Validar calidad de datos','Detectar faltantes, duplicados, atípicos y errores de coordenadas.',[['Umbral de faltantes','5 %'],['Atípicos','IQR × 1.5'],['Coordenadas','dentro del límite regional'],['Duplicados','eliminar']],'Dataset seleccionado.','Se ejecutan las reglas de calidad y se genera el reporte (página 12).','Sin errores críticos; faltantes bajo el umbral o con tratamiento definido.','cfg'],
      ['Datos','Ejecutar EDA','Comprender distribuciones, correlaciones y desbalance antes de modelar.',[['Variables','todas las predictoras'],['Correlación','Spearman'],['Mapas','precipitación, DEM, TWI'],['Desbalance','reportar proporción']],'Dataset validado.','Se generan estadísticas, histogramas, matriz de correlación y mapas (módulo 4).','EDA revisado y hallazgos anotados por el investigador.','cfg'],
      ['Preparación','Definir variable objetivo','Establecer qué se predice: presencia o ausencia de inundación por celda.',[['Variable objetivo','inundado (0/1)'],['Fuente de etiquetas','inventario de eventos'],['Pseudo-ausencias','muestreo estratificado'],['Unidad','celda 30 m']],'Inventario histórico de eventos.','Se construyen las etiquetas y se documenta el criterio de ausencia.','Etiquetas documentadas; proporción de clases conocida.','cur'],
      ['Preparación','Seleccionar variables predictoras','Elegir variables climáticas, topográficas, hidrológicas y territoriales.',[['Modo','manual + automático'],['Umbral VIF','< 5'],['Excluir','|r| > 0.85'],['Grupos','4 familias']],'Variables del EDA.','Importancia preliminar y multicolinealidad; se justifica cada exclusión.','Cada variable excluida tiene justificación registrada.','pend'],
      ['Preparación','Feature engineering','Derivar variables como TWI, distancia a ríos y precipitación acumulada.',[['Ventanas de lluvia','1, 3, 7 días'],['Distancia a ríos','euclidiana'],['Escalado','según algoritmo'],['Codificación','uso de suelo one-hot']],'Variables seleccionadas.','Se generan y versionan las variables derivadas.','Variables derivadas sin fugas de información del objetivo.','pend'],
      ['Preparación','Configurar división espacial y temporal','Evitar sobreestimar el desempeño por autocorrelación espacial y temporal.',[['Estrategia','bloques espaciales'],['Tamaño de bloque','10 km'],['Corte temporal','prueba: últimos años'],['Proporción','70 / 15 / 15']],'Dataset con variables finales.','No se impone división aleatoria: se usan bloques espaciales y corte temporal cuando la estructura lo exige.','Sin solapamiento espacial ni temporal entre entrenamiento y prueba.','pend'],
      ['Modelado','Seleccionar algoritmos','Elegir los modelos a comparar.',[['Modelos','RF, XGBoost, LightGBM'],['Ensemble','RF + XGBoost'],['Profundo','CNN + LSTM'],['Referencia','índice por reglas']],'División configurada.','Cada algoritmo declara su tipo de entrada y requerimientos (página 21).','Al menos un modelo seleccionado y compatible con el formato de datos.','pend'],
      ['Modelado','Configurar hiperparámetros','Definir valores iniciales y espacios de búsqueda.',[['RF n_estimators','100–800'],['XGB learning_rate','0.01–0.3'],['LGBM num_leaves','15–127'],['Semilla','42']],'Algoritmos seleccionados.','Se registra cada espacio de búsqueda para reproducibilidad.','Espacios definidos para todos los modelos seleccionados.','pend'],
      ['Modelado','Ejecutar entrenamiento','Entrenar los modelos seleccionados.',[['Cómputo','CPU / GPU'],['Desbalance','class_weight'],['Parada temprana','sí'],['Logs','detallados']],'Datos de entrenamiento y configuración.','Seguimiento en tiempo real: etapa, iteración, métrica actual y logs (página 24).','Todos los modelos terminan sin error.','pend'],
      ['Modelado','Ejecutar optimización','Buscar los mejores hiperparámetros.',[['Método','Optuna'],['Iteraciones','100'],['Métrica objetivo','AUC-PR'],['Tiempo máximo','2 h']],'Modelos base entrenados.','Se comparan configuraciones y su evolución de métrica (página 25).','La mejora se estabiliza o se alcanza el presupuesto.','pend'],
      ['Modelado','Realizar validación cruzada','Medir estabilidad del desempeño.',[['Tipo','validación espacial'],['Folds','5'],['Agrupación','GroupKFold por bloque'],['IC','95 %']],'Modelos optimizados.','Resultados por fold, promedio, desviación e intervalo de confianza (página 26).','Desviación entre folds aceptable para el estudio.','pend'],
      ['Evaluación','Evaluar los modelos','Medir desempeño en el conjunto de prueba.',[['Métricas','Recall, F1, AUC-PR, AUC'],['Umbral','optimizado en validación'],['Conjuntos','train / val / test'],['Por clase','sí']],'Modelos validados y conjunto de prueba.','Se calculan métricas sobre datos nunca vistos (página 27).','Métricas calculadas para todos los modelos.','pend'],
      ['Evaluación','Generar matrices de confusión','Ver aciertos y errores por clase.',[['Normalización','por fila'],['Umbral','el del paso 13'],['Conjunto','prueba'],['Exportar','PNG / SVG']],'Predicciones de prueba.','Se generan matrices por modelo con conteos y proporciones.','Matrices revisadas, en especial los falsos negativos.','pend'],
      ['Evaluación','Generar curvas ROC y Precision-Recall','Comparar desempeño en todos los umbrales.',[['Curvas','ROC y PR'],['Superponer','todos los modelos'],['Línea base','prevalencia'],['Exportar','PNG / SVG']],'Probabilidades de prueba.','Con clases desbalanceadas se prioriza la curva PR.','Curvas generadas y comparables.','pend'],
      ['Evaluación','Ejecutar pruebas estadísticas','Saber si las diferencias entre modelos son significativas.',[['Pruebas','McNemar, DeLong, Bootstrap'],['Alfa','0.05'],['Remuestreos','1000'],['Corrección','Holm']],'Predicciones pareadas de prueba.','Solo se muestran pruebas aplicables, con hipótesis, estadístico y valor p (página 29).','Conclusión estadística redactada para cada comparación.','pend'],
      ['Evaluación','Aplicar explicabilidad SHAP','Entender qué variables explican las predicciones.',[['Explicador','TreeExplainer'],['Muestra','2000 celdas'],['Gráficos','summary y dependence'],['Local','zonas seleccionadas']],'Modelos evaluados.','Explicación global y local, con sus limitaciones (página 28).','Las variables influyentes son coherentes con el fenómeno.','pend'],
      ['Evaluación','Comparar contra el índice por reglas','Verificar que la IA aporta valor frente a un método simple.',[['Índice','reglas ponderadas'],['Pesos','criterio experto'],['Métricas','las mismas del paso 13'],['Mapa','diferencias espaciales']],'Modelos evaluados e índice de referencia.','Se evalúa el índice con el mismo conjunto de prueba (página 30).','La comparación usa los mismos datos y métricas.','pend'],
      ['Decisión','Seleccionar el mejor modelo','Elegir el modelo por detección de zonas afectadas y generalización espacial.',[['Criterio principal','Recall y AUC-PR'],['Criterio 2','validación espacial'],['Criterio 3','estabilidad'],['Responsable','investigador/a']],'Comparación completa.','No se decide solo por Accuracy; se justifica con evidencia estadística (página 31).','Justificación y limitaciones registradas.','pend'],
      ['Decisión','Aprobar y publicar','Activar el modelo para predicciones.',[['Versión','v1.0.0'],['Aprobador','administrador/a'],['Versión anterior','desactivar'],['Notas','limitaciones']],'Modelo seleccionado.','Se validan requisitos, se aprueba y se activa (página 35).','Aprobación registrada en la bitácora.','pend'],
      ['Operación','Ejecutar predicciones geoespaciales','Aplicar el modelo publicado a una región y periodo.',[['Modelo','publicado'],['Región','a elegir'],['Escenario','referencia'],['Salida','raster 5 niveles']],'Modelo publicado y datos de entrada.','Se genera el raster de probabilidad y su clasificación (página 37).','Predicción completada sin errores.','pend'],
      ['Operación','Generar mapas de susceptibilidad y exposición','Cruzar la susceptibilidad con población e infraestructura.',[['Capas','población, salud, educación, vías'],['Agregación','distrito'],['Niveles','5'],['Exportar','PNG / PDF']],'Predicción y capas de exposición.','Superposición espacial y resultados agregados (página 39).','Mapas y tablas revisados.','pend'],
      ['Operación','Monitorear el modelo','Detectar data drift y necesidad de reentrenar.',[['Drift','PSI por variable'],['Frecuencia','mensual'],['Alerta','PSI > 0.2'],['Model drift','con etiquetas nuevas']],'Predicciones en producción.','Seguimiento de distribución de variables y desempeño observado (página 36).','Alertas configuradas y responsables asignados.','pend']
    ];
    const curIdx = this.state.cur;
    const ST = {
      cfg: { label: 'Configurado · no ejecutado', bg: '#E8F0FD', fg: '#1D5FD1', bar: '#1D5FD1' },
      cur: { label: 'En configuración', bg: '#FDF3D2', fg: '#6B4F00', bar: '#F2C94C' },
      pend: { label: 'Pendiente', bg: '#EEF1F5', fg: '#4A5A70', bar: '#D5DDE6' }
    };
    let lastPhase = '';
    const steps = S.map((r, i) => {
      const st = ST[r[7]]; const isCur = i === curIdx;
      const phaseStart = r[0] !== lastPhase; lastPhase = r[0];
      return {
        n: String(i + 1).padStart(2, '0'), title: r[1], phase: r[0], phaseStart,
        bar: st.bar, current: isCur ? 'step' : 'false',
        rowBg: isCur ? '#E8F0FD' : 'transparent', weight: isCur ? '600' : '400',
        dotBg: r[7] === 'cfg' ? '#1D5FD1' : (r[7] === 'cur' ? '#F2C94C' : '#FFFFFF'),
        dotFg: r[7] === 'cfg' ? '#FFFFFF' : '#0F1B2D',
        dotBorder: r[7] === 'pend' ? '#B8C3D1' : 'transparent',
        pick: () => this.setState({ cur: i, saved: false })
      };
    });
    const r = S[curIdx]; const st = ST[r[7]];
    const cur = {
      n: String(curIdx + 1).padStart(2, '0'), phase: r[0], title: r[1], obj: r[2],
      config: r[3].map(([k, v]) => ({ k, v })), input: r[4], process: r[5], criteria: r[6],
      status: st.label, stBg: st.bg, stFg: st.fg,
      result: NR, interp: NI, isPast: r[7] === 'cfg'
    };
    const phaseDefs = [['Datos','01–03','#E8F0FD','#1D5FD1'],['Preparación','04–07','#FDF3D2','#6B4F00'],['Modelado','08–12','#EEF1F5','#4A5A70'],['Evaluación','13–18','#EEF1F5','#4A5A70'],['Decisión','19–20','#EEF1F5','#4A5A70'],['Operación','21–23','#EEF1F5','#4A5A70']];
    const phases = phaseDefs.map(([name, range, bg, fg]) => ({ name, range, bg, fg }));
    return {
      steps, cur, phases,
      doneCount: String(S.filter(x => x[7] === 'cfg').length),
      isFirst: curIdx === 0, isLast: curIdx === S.length - 1,
      prev: () => this.setState({ cur: Math.max(0, curIdx - 1), saved: false }),
      next: () => this.setState({ cur: Math.min(S.length - 1, curIdx + 1), saved: false }),
      saveStep: () => this.setState({ saved: true }),
      saved: this.state.saved,
      showLog: this.state.showLog,
      logLabel: this.state.showLog ? 'Ocultar historial' : 'Historial de cambios',
      toggleLog: () => this.setState({ showLog: !this.state.showLog })
    };
  }
}
