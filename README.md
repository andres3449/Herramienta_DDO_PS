# Herramienta DDO Pad Steam

Duplica Digital Operativa (DDO) de Pad Steam — dashboards de Grafana + herramienta
para editar las reglas de exclusión de alarmas sin tocar código a mano.

## Contenido

- **`dashboards/`** — los 5 dashboards de la Duplica Digital, listos para importar en Grafana:
  - `Completo.json` — vista general con el plano de planta (todas las zonas).
  - `Impacta.json`, `Lavadora_1.json`, `Lavadora_2.json`, `Vaporizador.json` — vista de detalle por zona.

- **`tool/`**
  - `alarm_rules_tool.html` — la herramienta. Es un archivo único, sin dependencias,
    100% local (no sube nada a ningún servidor). Ábrelo con doble clic en cualquier navegador.
  - `pad_steam_variables.json` — lista de variables conocidas de Pad Steam, para cargar en la
    herramienta y tener autocompletado al armar reglas (opcional).
  - `alarm_rules_tool_template.html`, `build_alarm_rules_tool.py`, `alarm_rules_config.json`,
    `generate_alarm_rules.py` — fuente de la herramienta y variante en Python del mismo
    generador (por si se prefiere correr desde línea de comandos en vez del navegador).

## Cómo usarlo

1. **Poner en pie la Duplica Digital**: importa los 5 archivos de `dashboards/` en tu Grafana
   (Dashboards → Import → subir JSON). Cada uno trae su propio `uid`, así que se pueden
   reimportar las veces que haga falta sin duplicar.

2. **Cambiar qué variables se excluyen de alarma** (globalmente o por receta):
   - Abre `tool/alarm_rules_tool.html` en tu navegador.
   - (Opcional) Carga `tool/pad_steam_variables.json` en la sección "0. Variables disponibles"
     para tener sugerencias al escribir.
   - Sección 1: variables que nunca deben alarmar, en ninguna receta.
   - Sección 2: por cada receta, qué variables adicionales se excluyen solo ahí.
   - Click en **"Generar y descargar los 5 dashboards"** — te descarga los 5 JSON ya con la
     configuración aplicada (todo lo demás del dashboard queda intacto: reloj, banner, zonas,
     lógica de detección de excedido de límites, etc.).
   - Reimporta esos 5 JSON en Grafana (mismo paso que el punto 1) para que tomen el cambio.

## Lógica de alarma (referencia rápida)

- Una variable alarma si `valor >= limite_superior` o `valor <= limite_inferior`.
- Si la máquina está en estado "MAQUINA PARADA", se apagan todas las alarmas.
- Las exclusiones (base + por receta) se evalúan encima de eso — apagan la alarma aunque el
  valor esté fuera de límite, para variables que se sabe que no deben alarmar en ese contexto.
- No incluye escalado de severidad por tiempo (Posible/Media/Alta con minutos) — eso vive en el
  job de Flink (`alarmas_config.yaml`), no en estos dashboards de Grafana.
