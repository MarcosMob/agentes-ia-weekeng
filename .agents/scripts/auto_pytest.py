"""Hook PostToolUse do Antigravity para executar pytest automaticamente."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys


def _resolve_python(repo_root: Path) -> str:
    """Retorna o Python da .venv do projeto se existir, senão o interpretador atual."""
    candidates = (
        repo_root / ".venv" / "bin" / "python",
        repo_root / ".venv" / "Scripts" / "python.exe",
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def main() -> int:
    """Executa pytest na raiz do repositório, envia saída ao stderr e JSON ao stdout."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    python_exe = _resolve_python(repo_root)

    # Lê o payload JSON de stdin para respeitar o contrato PostToolUse.
    try:
        raw_stdin = sys.stdin.read().strip()
        payload = json.loads(raw_stdin) if raw_stdin else {}
    except json.JSONDecodeError:
        payload = {}

    tool_name = ""
    if isinstance(payload, dict):
        tool_call = payload.get("toolCall")
        if isinstance(tool_call, dict) and isinstance(tool_call.get("name"), str):
            tool_name = tool_call["name"]

    result = subprocess.run(
        [python_exe, "-m", "pytest", "-q"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )

    combined_output = "\n".join(
        part.strip() for part in (result.stdout, result.stderr) if part.strip()
    )
    if combined_output:
        sys.stderr.write(combined_output + "\n")
        sys.stderr.flush()

    summary_lines = [line for line in combined_output.splitlines() if line.strip()]
    short_summary = summary_lines[-1] if summary_lines else f"exit code {result.returncode}"
    prefix = f"[auto-pytest após {tool_name}]" if tool_name else "[auto-pytest]"

    if result.returncode == 0:
        message = f"Edição concluída. {prefix} PASSOU: {short_summary}"
    else:
        tail = "\n".join(summary_lines[-12:])
        message = (
            f"Edição concluída. {prefix} FALHOU (exit {result.returncode}):\n{tail}"
        )

    sys.stdout.write(json.dumps({"overwriteResult": message}, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
