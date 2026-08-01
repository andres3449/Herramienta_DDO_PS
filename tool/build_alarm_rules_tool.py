# -*- coding: utf-8 -*-
"""
Ensambla alarm_rules_tool.html a partir de:
  - alarm_rules_tool_template.html (UI + logica JS, con placeholders __MOLD_*__)
  - los 5 dashboard.json actuales (los "moldes")

Corrida unica; el resultado final (alarm_rules_tool.html) es un archivo
standalone, sin dependencias externas, para abrir directo en el navegador.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "alarm_rules_tool_template.html")
OUTPUT_PATH = os.path.join(BASE_DIR, "alarm_rules_tool.html")

MOLDS = {
    "__MOLD_COMPLETO__": "Completo-1784911028188.json",
    "__MOLD_IMPACTA__": "Impacta-1784911136582.json",
    "__MOLD_LAVADORA1__": "Lavadora 1-1784911174622.json",
    "__MOLD_LAVADORA2__": "Lavadora 2-1784911183088.json",
    "__MOLD_VAPORIZADOR__": "Vaporizador-1784911195502.json",
}


def safe_for_script_tag(raw_text):
    # Evita que un literal "</script" dentro del JSON cierre el tag antes de tiempo.
    # Como solo puede aparecer dentro de un string JSON, "\/" es un escape valido
    # y JSON.parse lo decodifica de vuelta a "/".
    return raw_text.replace("</script", "<\\/script")


def main():
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    for placeholder, fname in MOLDS.items():
        path = os.path.join(BASE_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        assert placeholder in html, "placeholder no encontrado: " + placeholder
        html = html.replace(placeholder, safe_for_script_tag(raw))

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    print("OK ->", OUTPUT_PATH, "(", len(html), "bytes )")


if __name__ == "__main__":
    main()
