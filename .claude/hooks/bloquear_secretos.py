"""Hook PreToolUse: impide que Claude Code lea o toque el token (.env) y el Excel confidencial.

Claude Code envía por stdin un JSON con tool_name y tool_input.
Salir con código 2 bloquea la herramienta y el mensaje de stderr se le muestra a Claude.
"""
import json
import re
import sys

PROHIBIDO = [
    re.compile(r"(^|[\\/\s\"'=])\.env($|[\s\"'])", re.IGNORECASE),  # .env, pero no .env.example
    re.compile(r"\.xlsx\b", re.IGNORECASE),
    re.compile(r"data[\\/]+excel", re.IGNORECASE),
]


def textos_a_revisar(entrada: dict) -> list[str]:
    datos = entrada.get("tool_input") or {}
    claves = ("file_path", "path", "pattern", "command", "notebook_path", "glob")
    return [str(datos[c]) for c in claves if c in datos and datos[c]]


def main() -> int:
    try:
        entrada = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    for texto in textos_a_revisar(entrada):
        for patron in PROHIBIDO:
            if patron.search(texto):
                print(
                    "Bloqueado por el hook del proyecto: .env y el Excel de Millennium son confidenciales "
                    "(CLAUDE.md, sección Datos). Usa datos sintéticos o pide al usuario que lo haga.",
                    file=sys.stderr,
                )
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
