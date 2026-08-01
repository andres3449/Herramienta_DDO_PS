# -*- coding: utf-8 -*-
"""
Herramienta para regenerar las reglas de exclusion de alarmas (baseVars +
excepciones por receta) en los 5 dashboards de la Duplica Digital de Pad
Steam, a partir de UNA sola fuente de verdad: alarm_rules_config.json.

Uso:
  1. Editar alarm_rules_config.json (agregar/quitar variables de base_vars,
     o agregar/quitar/editar grupos de receta y sus excepciones).
  2. Correr: py -3 generate_alarm_rules.py
  3. Reimportar los 5 dashboard.json actualizados en Grafana.

Que NO toca este script (se preserva tal cual en cada archivo):
  - El resto de la logica del panel (reloj, banner, tooltips, gestion de
    zonas, el fix de "2 pasadas" de Completo para el orden de series, etc.)
  - La deteccion de exceso de limite (valor >= limite_superior / <= inferior)
  - El gate de "MAQUINA PARADA"
Solo reemplaza el bloque de "que variable se excluye, en que receta".

Estructura de cada uno de los 5 archivos (2 estilos distintos, ya
existentes antes de esta tool, se preservan):
  - Impacta / Lavadora 1 / Lavadora 2 / Vaporizador: usan una funcion
    standalone `function isAlarmExcluded(desc, receta) { ... }`.
  - Completo: usa un bloque inline dentro del loop principal (con la
    variable dNorm de respaldo para guiones, que se preserva).
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "alarm_rules_config.json")

FUNCTION_STYLE_FILES = [
    "Impacta-1784911136582.json",
    "Lavadora 1-1784911174622.json",
    "Lavadora 2-1784911183088.json",
    "Vaporizador-1784911195502.json",
]
COMPLETO_FILE = "Completo-1784911028188.json"


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Generador de la funcion isAlarmExcluded (4 archivos)
# ---------------------------------------------------------------------------

def build_function_style(config):
    base_vars = config["base_vars"]
    base_vars_lines = ",\n".join('    "{}"'.format(v) for v in base_vars)

    recipe_blocks = []
    for group in config["recipe_groups"]:
        match_expr = " || ".join('rU.includes("{}")'.format(m) for m in group["match"])
        checks = "\n".join(
            '    if (dL.includes("{}")) return true;'.format(x) for x in group["exclusions"]
        )
        if group["exclusions"]:
            comment = "  // {} -> base + {}".format(group["name"], ", ".join(group["exclusions"]))
        else:
            comment = "  // {} -> nada mas que la base".format(group["name"])
        block = (
            "{comment}\n"
            "  if ({match_expr}) {{\n"
            "{checks}\n"
            "    return false;\n"
            "  }}"
        ).format(comment=comment, match_expr=match_expr, checks=checks)
        recipe_blocks.append(block)

    recipe_blocks_str = "\n\n".join(recipe_blocks)

    return (
        "function isAlarmExcluded(desc, receta) {{\n"
        '  var dL = (desc || "").toLowerCase();\n'
        '  var rU = String(receta || "").toUpperCase();\n'
        "\n"
        "  // BASE: siempre desactivadas, en cualquier receta (_base_vars)\n"
        "  var baseVars = [\n"
        "{base_vars_lines}\n"
        "  ];\n"
        "  for (var i = 0; i < baseVars.length; i++) {{\n"
        "    if (dL.includes(baseVars[i])) return true;\n"
        "  }}\n"
        "\n"
        "  // DEFAULT y BLANQUEO QUIMICO (I/II, 1ER/2DO) -> nada mas que la base\n"
        '  if (rU === "" || rU === "DEFAULT" || rU.includes("BLANQUEO QUIMICO")) {{\n'
        "    return false;\n"
        "  }}\n"
        "\n"
        "{recipe_blocks_str}\n"
        "\n"
        "  return false;\n"
        "}}"
    ).format(base_vars_lines=base_vars_lines, recipe_blocks_str=recipe_blocks_str)


def patch_function_style_file(path, config):
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)

    target_panel = None
    for p in d["panels"]:
        code = p.get("options", {}).get("onRender", "")
        if code and "isAlarmExcluded" in code:
            target_panel = p
    assert target_panel is not None, "isAlarmExcluded no encontrado en " + path

    code = target_panel["options"]["onRender"]
    start = code.index("function isAlarmExcluded")
    end = code.index("\nfunction setTag")
    new_func = build_function_style(config)
    new_code = code[:start] + new_func + code[end:]

    target_panel["options"]["onRender"] = new_code
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Generador del bloque inline de Completo
# ---------------------------------------------------------------------------

def build_inline_style(config):
    base_vars = config["base_vars"]
    base_vars_inline = ", ".join('"{}"'.format(v) for v in base_vars)

    # Completo usa if / else if encadenados (solo el primer grupo que
    # matchee gana), igual que la funcion, pero con "error = false" en vez
    # de "return true/false".
    branches = []
    for idx, group in enumerate(config["recipe_groups"]):
        match_expr = " || ".join('rUpper.includes("{}")'.format(m) for m in group["match"])
        checks_expr_parts = ['dLower.includes("{}")'.format(x) for x in group["exclusions"]]
        # respaldo dNorm para excepciones con guion (ej. m15-m16 -> m1516)
        for x in list(group["exclusions"]):
            if "-" in x:
                norm = x.replace("-", "")
                checks_expr_parts.append('dNorm.includes("{}")'.format(norm))
        checks_expr = " ||\n                         ".join(checks_expr_parts)
        kw = "if" if idx == 0 else "else if"
        branch = (
            "                  {kw} ({match_expr}) {{\n"
            "                     if ({checks_expr}) error = false;\n"
            "                  }}"
        ).format(kw=kw, match_expr=match_expr, checks_expr=checks_expr)
        branches.append(branch)

    branches_str = "\n\n".join(branches)

    return (
        "                var dLower = desc.toLowerCase();\n"
        "                var dNorm = dLower.replace(/[\\s\\-_\\u2013\\u2014]/g, '');\n"
        "                var rUpper = String(receta).toUpperCase();\n"
        "\n"
        "                // 1. Exclusiones Globales (alarma: false en YAML)\n"
        "                var baseVars = [\n"
        "                  {base_vars_inline}\n"
        "                ];\n"
        "                for(var e=0; e<baseVars.length; e++) {{\n"
        "                   if(dLower.includes(baseVars[e])) error = false;\n"
        "                }}\n"
        "\n"
        "                // 2. Excepciones adicionales por Receta (DEFAULT y BLANQUEO QUIMICO no agregan nada mas)\n"
        "                if (error) {{\n"
        "{branches_str}\n"
        "                }}\n"
        "            }}"
    ).format(base_vars_inline=base_vars_inline, branches_str=branches_str)


def patch_completo_file(path, config):
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)

    target_panel = None
    for p in d["panels"]:
        code = p.get("options", {}).get("onRender", "")
        if code and "baseVars" in code:
            target_panel = p
    assert target_panel is not None, "baseVars no encontrado en " + path

    code = target_panel["options"]["onRender"]
    start = code.index("                var dLower = desc.toLowerCase();")
    # el bloque termina en el "}" que cierra el "if (error) {" de la linea 92
    # (justo antes del siguiente "if (error) {\n              anyAlarm = true;")
    end_marker = "\n\n            if (error) {\n              anyAlarm = true;"
    end = code.index(end_marker, start)

    new_block = build_inline_style(config)
    new_code = code[:start] + new_block + code[end:]

    target_panel["options"]["onRender"] = new_code
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def main():
    config = load_config()

    for fname in FUNCTION_STYLE_FILES:
        path = os.path.join(BASE_DIR, fname)
        patch_function_style_file(path, config)
        print("OK (funcion isAlarmExcluded) ->", fname)

    patch_completo_file(os.path.join(BASE_DIR, COMPLETO_FILE), config)
    print("OK (bloque inline) ->", COMPLETO_FILE)


if __name__ == "__main__":
    main()
