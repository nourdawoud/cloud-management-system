"""Host resource snapshot and transparent rule-based VM advisory."""
from pathlib import Path
import psutil


def snapshot(workspace='vm_data'):
    root = Path(workspace).resolve()
    disk_root = next(p for p in (root,*root.parents) if p.exists())
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(str(disk_root))
    net = psutil.net_io_counters()
    return {'cpu_percent':psutil.cpu_percent(interval=0.2),'logical_cpus':psutil.cpu_count(),
            'ram_percent':mem.percent,'ram_total_mb':mem.total//1048576,'ram_available_mb':mem.available//1048576,
            'disk_percent':disk.percent,'disk_free_gib':round(disk.free/1073741824,2),'disk_path':str(disk_root),
            'network_sent_bytes':net.bytes_sent,'network_received_bytes':net.bytes_recv}


def recommend(cpu, memory, snap, reserve_mb=1024):
    if cpu < 1 or memory < 256 or reserve_mb < 0:
        raise ValueError('Invalid resource request.')
    max_ram = max(0, snap['ram_available_mb'] - reserve_mb)
    max_cpu = snap['logical_cpus']
    reasons = []
    if memory > max_ram: reasons.append('Requested RAM exceeds currently available RAM minus reserve.')
    if max_cpu is not None and cpu > max_cpu: reasons.append('Requested vCPU exceeds host logical CPUs.')
    return {'decision':'Review / reduce request' if reasons else 'Passes snapshot rules',
            'max_ram_mb':max_ram,'logical_cpu_limit':max_cpu,'reasons':reasons,
            'note':'Advisory only: no resource reservation, workload profiling or guarantee of performance.'}
