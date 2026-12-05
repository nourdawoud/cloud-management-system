"""Run local tools without invoking a shell."""
import shutil
import subprocess

class ToolError(RuntimeError):
    pass

def run(args, timeout=30, include_stderr=False):
    try:
        result = subprocess.run(args, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', check=False, timeout=timeout)
    except FileNotFoundError as exc:
        raise ToolError(f'{args[0]} not found. Install it and check PATH.') from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f'{args[0]} timed out after {timeout}s. Verify its actual state before retrying.') from exc
    except OSError as exc:
        raise ToolError(f'Cannot execute {args[0]}: {exc}') from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ToolError(f'{args[0]} exited with code {result.returncode}: {detail or "No diagnostic output"}')
    return result.stdout + (result.stderr or "" if include_stderr else "")

def health():
    result = {}
    for exe, args in [('Docker CLI', ['docker','--version']),
                      ('Docker engine', ['docker','info','--format','{{.ServerVersion}}']),
                      ('QEMU', ['qemu-system-x86_64','--version']),
                      ('QEMU disk utility', ['qemu-img','--version'])]:
        try:
            result[exe] = (True, run(args, timeout=15).strip())
        except ToolError as e:
            result[exe] = (False, str(e))
    return result
