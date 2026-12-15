# solar-roof-planner

3D shading and per-panel seasonal PV yield simulation for a semi-detached house, built from roof plans (ray casting + PVGIS).

Estudio de placas solares para el pareado **U-38 / U-40**: qué placas reciben sombra, cuánta y a qué hora en cada estación, y la mejor configuración para cada vivienda (mínimo 16 placas de 440 Wp).

## Resultados

| Vivienda | Con 16 placas | Recomendado | Pérdida por sombra (inv / prim / ver / oto) |
|---|---|---|---|
| Sur · U-38 | 9.366 kWh/año · 0,9% | 22 placas (9,68 kWp) · 12.393 kWh/año · 2,7% | 2,0% / 2,7% / 3,3% / 2,3% |
| Norte · U-40 | 9.078 kWh/año · 4,0% | 21 placas (9,24 kWp) · 11.537 kWh/año · 5,5% | 9,0% / 4,4% / 4,2% / 7,3% |

- [`informe_placas_solares.pdf`](informe_placas_solares.pdf): informe visual (portada, plano de cubierta, franjas horarias de sombra y mapa de calor por placa).
- [`informe_placas_solares.html`](informe_placas_solares.html): versión interactiva (pasa el ratón por cada placa).
- [`resumen.md`](resumen.md): mismo contenido en texto.
- [`paneles_por_vivienda.csv`](paneles_por_vivienda.csv): todos los huecos, con pérdida y horas de sombra por estación y kWh mensuales.

## Simulador de ahorro y amortización

[`index.html`](index.html) es una web de un solo archivo que funciona sin conexión. Eliges vivienda, número de placas y potencia de cada placa (Wp; el estudio usa 440 Wp y la producción se escala) e introduces los datos de la factura: potencia contratada P1/P2 en €/kW·día, los kWh de punta, llano y valle de cada mes (con un botón para copiar enero al resto si solo tienes una factura) y el precio de cada tramo, igual todo el año. Opcionalmente añades una batería (capacidad útil en kWh, potencia, rendimiento y coste). Añades también el coste total de la instalación y el total de ayudas (subvenciones, bonificación del IBI, deducción del IRPF, ICIO…). La web calcula hora a hora, con la tarifa 2.0TD:

- factura anual y mensual con y sin placas (impuesto eléctrico e IVA incluidos);
- autoconsumo, excedentes compensados y autosuficiencia;
- tabla de ahorro mes a mes (consumo, producción, autoconsumo, excedente y factura de cada mes), que marca el mes de más y de menos ahorro;
- con batería: cuánto ahorra de más frente a no tenerla y en cuántos años se paga ella sola (se carga solo con excedentes y se descarga cuando faltan, hora a hora);
- años de amortización y beneficio neto, con subida de la luz, pérdida de rendimiento de las placas y mantenimiento.

Para generarla: `.venv/bin/python modelo/web.py` (usa `modelo/web_template.html` y `modelo/result.json`).

## Cómo funciona

- `modelo/sim.py`: modelo 3D de la cubierta (quebrada 32° + 15°, muro de buhardilla, chimenea en la medianera, porche) y de los pareados vecinos. Calcula la posición del sol cada 5 minutos el día 21 de cada mes y lanza rayos (Möller–Trumbore) desde 24 puntos de cada placa. Guarda en `modelo/result.json` los kWh de cada mes y su reparto hora a hora para cada placa.
- `modelo/gen.py`: elige la configuración (las 16 mejores + ampliación con huecos de ≤ 12,5% de pérdida) y genera el informe HTML, el Markdown y el CSV.
- `modelo/report_pdf.py`: genera el PDF con Chrome en modo headless.
- `modelo/pvgis_*.json`: producción mensual por orientación y pendiente de [PVGIS 5.3](https://re.jrc.ec.europa.eu/pvg_tools/) (14% de pérdidas de sistema).

```bash
python3 -m venv .venv && .venv/bin/pip install numpy
.venv/bin/python modelo/sim.py   # ~25 s
.venv/bin/python modelo/gen.py   # necesita Google Chrome para el PDF
```

## Límites

La geometría sale de fotos de los planos y la altura de la chimenea es estimada. No se modelan árboles ni antenas. La ubicación está redondeada (40,4° N, 3,5° O) a propósito. Es un estudio orientativo: el instalador debe verificar cotas, estructura y normativa antes de instalar.
