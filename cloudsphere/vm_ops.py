"""Create isolated QEMU disks and launch graphical VMs asynchronously."""
import re
import subprocess
import uuid
import shutil
import psutil
from pathlib import Path
from .commands import run, ToolError
from . import registry


def validate(cpu, memory, disk_size, iso, name):
    try:
        cpu = int(str(cpu))
        memory = int(str(memory))
    except (ValueError, TypeError) as exc:
        raise ValueError('CPU and memory must be integers.') from exc
    if not 1 <= cpu <= 64 or not 256 <= memory <= 262144:
        raise ValueError('CPU must be 1–64; memory must be 256–262144 MB.')
    size = re.fullmatch(r'([1-9][0-9]{0,3})G', str(disk_size).strip().upper())
    if not size:
        raise ValueError('Disk size must be a positive whole number in GB, e.g. 10G.')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}', name):
        raise ValueError('VM name: 1–40 letters, digits, underscores or hyphens.')
    if not iso.strip():
        raise ValueError('Provide a local OS installation ISO for a bootable new VM.')
    image = Path(iso).expanduser().resolve()
    if not image.is_file() or image.suffix.lower() != '.iso':
        raise ValueError(f'ISO file not found or invalid extension: {image}')
    # -drive uses comma-delimited options; disallow comma in ISO/workspace paths.
    if ',' in str(image):
        raise ValueError('QEMU ISO path must not contain a comma.')
    return cpu, memory, f'{size.group(1)}G', image, name


def parse_config(content):
    config = {}
    allowed = {'cpu','memory','disk_size','iso','name'}
    for n, raw in enumerate(content.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, value = line.partition('=')
        key = key.strip()
        if not sep or key not in allowed or key in config or not value.strip():
            raise ValueError(f'Invalid or duplicate configuration entry at line {n}.')
        config[key] = value.strip()
    if missing := allowed - config.keys():
        raise ValueError('Missing config fields: ' + ', '.join(sorted(missing)))
    return config


def check_host(cpu, memory):
    logical = psutil.cpu_count(logical=True)
    if logical is not None and cpu > logical:
        raise ValueError(f'Request exceeds host logical CPU count ({logical}).')
    available_mb = psutil.virtual_memory().available // (1024 * 1024)
    if memory + 512 > available_mb:
        raise ValueError(f'Insufficient available RAM ({available_mb} MB); reserve at least 512 MB for the host.')


def create_vm(cpu, memory, disk_size, iso, name, workspace='vm_data'):
    cpu, memory, disk_size, iso, name = validate(cpu, memory, disk_size, iso, name)
    check_host(cpu, memory)
    root = Path(workspace).resolve()
    if ',' in str(root):
        raise ValueError('QEMU workspace must not contain a comma.')
    # QCOW2 grows dynamically: guard initial free space, not a capacity reservation.
    ancestor = next(p for p in (root, *root.parents) if p.exists())
    if shutil.disk_usage(ancestor).free < 256 * 1024 * 1024:
        raise ValueError('At least 256 MB free disk space required to start; QCOW2 grows as used.')
    # Check both executables before creating anything.
    run(['qemu-img','--version'])
    run(['qemu-system-x86_64','--version'])
    folder = root / f'{name}-{uuid.uuid4().hex[:10]}'
    folder.mkdir(parents=True, exist_ok=False)
    disk = folder / 'disk.qcow2'
    run(['qemu-img','create','-f','qcow2',str(disk),disk_size], timeout=120)
    record = {'id':folder.name,'name':name,'cpu':cpu,'memory':memory,'disk_size':disk_size,'iso':str(iso),'pid':None,'created_at':None}
    registry.save(folder, record)
    return launch(folder,record,iso=str(iso))


def launch(folder, record, iso=None):
    disk = folder / 'disk.qcow2'
    log = folder / 'qemu.log'
    args = ['qemu-system-x86_64','-name',record['name'],'-m',str(record['memory']),'-smp',str(record['cpu']),
            '-drive',f'file={disk},format=qcow2','-nic','user']
    if iso:
        args += ['-cdrom',str(iso),'-boot','order=d']
    else:
        args += ['-boot','order=c']
    # Fail closed if interrupted during launch; never assume an unknown process is stopped.
    record.update(pid=-1, created_at=None)
    registry.save(folder,record)
    try:
        with log.open('a', encoding='utf-8') as output:
            process = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
        # Save identity before waiting. Missing identity deliberately blocks lifecycle mutations.
        record.update(pid=process.pid, created_at=registry.identity(process.pid))
        registry.save(folder,record)
        try:
            code = process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            return {'name':record['name'],'id':record['id'],'pid':process.pid,'disk':str(disk),'log':str(log)}
        record.update(pid=None,created_at=None)
        registry.save(folder,record)
        raise ToolError(f'QEMU exited early (code {code}). Check {log}. Disk retained at {disk}.')
    except OSError as exc:
        raise ToolError(f'Cannot complete QEMU launch: {exc}. Check process and disk at {disk}.') from exc
