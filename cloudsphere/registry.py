"""Manage only VMs created by this release. Never act on an unverified PID."""
import json
import math
import shutil
from pathlib import Path
import psutil
from .commands import ToolError, run

ROOT = Path('vm_data')


def save(folder, record):
    target = folder / 'vm.json'
    tmp = folder / 'vm.json.tmp'
    tmp.write_text(json.dumps(record, indent=2), encoding='utf-8')
    tmp.replace(target)


def identity(pid):
    try:
        return psutil.Process(pid).create_time()
    except (psutil.Error, OSError):
        return None


def load(vm_id, workspace=ROOT):
    root = Path(workspace).resolve()
    if not isinstance(vm_id, str) or Path(vm_id).name != vm_id or vm_id in ('', '.', '..'):
        raise ValueError('Invalid VM ID.')
    folder = root / vm_id
    if folder.is_symlink() or folder.resolve().parent != root:
        raise ValueError('Invalid VM directory.')
    record = json.loads((folder / 'vm.json').read_text(encoding='utf-8'))
    if record.get('id') != vm_id:
        raise ValueError('Invalid VM metadata.')
    return folder, record


def process_state(record, folder):
    pid = record.get('pid')
    if pid is None:
        return 'Stopped', None
    stamp = record.get('created_at')
    if not isinstance(pid, int) or pid <= 0 or not isinstance(stamp, (int, float)) or not math.isfinite(stamp):
        return 'Unverified', None
    try:
        proc = psutil.Process(pid)
        if abs(proc.create_time() - stamp) > 0.01 or not proc.is_running() or proc.status() == psutil.STATUS_ZOMBIE:
            return 'Stopped', None
        args = proc.cmdline()
        exe = Path(proc.exe()).name.lower()
        disk_arg = f'file={folder / "disk.qcow2"},format=qcow2'
        if exe not in ('qemu-system-x86_64', 'qemu-system-x86_64.exe') or disk_arg not in args:
            return 'Unverified', None
        return 'Running', proc
    except (psutil.NoSuchProcess, psutil.ZombieProcess):
        return 'Stopped', None
    except (psutil.Error, OSError):
        return 'Unverified', None


def list_vms(workspace=ROOT):
    root = Path(workspace).resolve()
    rows = []
    for p in sorted(root.glob('*/vm.json')):
        try:
            folder, rec = load(p.parent.name, root)
            state, proc = process_state(rec, folder)
            rows.append({'id':rec['id'],'name':rec['name'],'cpu':rec['cpu'],'memory_mb':rec['memory'],'disk':rec['disk_size'],'status':state,'pid':proc.pid if proc else None})
        except (ValueError, OSError, KeyError, TypeError):
            rows.append({'id':p.parent.name,'status':'Invalid metadata'})
    return rows


def start_vm(vm_id, workspace=ROOT, boot_iso=True):
    from .vm_ops import check_host, validate, launch
    folder, record = load(vm_id, workspace)
    if process_state(record, folder)[0] != 'Stopped':
        raise ValueError('VM must be stopped and verified before launch.')
    cpu, memory = record['cpu'], record['memory']
    iso = record['iso'] if boot_iso else None
    if boot_iso:
        validate(cpu,memory,record['disk_size'],iso,record['name'])
    check_host(cpu,memory)
    disk = folder / 'disk.qcow2'
    if not disk.is_file() or disk.is_symlink():
        raise ValueError('VM disk missing or invalid.')
    if ',' in str(folder):
        raise ValueError('VM path must not contain a comma.')
    run(['qemu-system-x86_64','--version'])
    return launch(folder, record, iso=iso)


def force_stop(vm_id, workspace=ROOT):
    folder, record = load(vm_id, workspace)
    state, proc = process_state(record, folder)
    if state != 'Running':
        raise ValueError('No verified running QEMU process.')
    try:
        proc.terminate()
        proc.wait(timeout=15)
    except psutil.TimeoutExpired as exc:
        raise ToolError('QEMU did not stop; check guest window. No automatic kill performed.') from exc
    except psutil.NoSuchProcess:
        pass
    record.update(pid=None,created_at=None)
    save(folder,record)
    return f'Stopped {vm_id} (forced termination).'


def delete_vm(vm_id, workspace=ROOT):
    folder, record = load(vm_id,workspace)
    if process_state(record,folder)[0] != 'Stopped':
        raise ValueError('Stop VM and verify identity before deletion.')
    # Refuse unexpected files; no recursive deletion of arbitrary user data.
    allowed = {'vm.json','disk.qcow2','qemu.log','vm.json.tmp'}
    if any(p.name not in allowed or p.is_symlink() or not p.is_file() for p in folder.iterdir()):
        raise ValueError('Unexpected files in VM directory; inspect manually.')
    shutil.rmtree(folder)
    return f'Deleted {vm_id} and its virtual disk.'
