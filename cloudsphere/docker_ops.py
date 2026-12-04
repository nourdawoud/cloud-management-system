"""Docker image and container operations for a trusted local user."""
import json
import os
import re
import tempfile
from pathlib import Path
from .commands import run


def token(value, label):
    value = value.strip()
    if not value or value.startswith('-') or any(c.isspace() for c in value):
        raise ValueError(f'Enter a valid {label} (no whitespace or leading dash).')
    return value


def create_dockerfile(directory, content, overwrite=False):
    if not directory.strip():
        raise ValueError('Save directory is required.')
    if not content.strip():
        raise ValueError('Dockerfile content is required.')
    folder = Path(directory).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError(f'Directory does not exist: {folder}')
    target = folder / 'Dockerfile'
    data = content.rstrip('\r\n') + '\n'
    if not overwrite:
        created = False
        try:
            with target.open('x', encoding='utf-8') as stream:
                created = True
                stream.write(data)
        except FileExistsError as exc:
            raise ValueError('Dockerfile exists. Enable overwrite only if intentional.') from exc
        except OSError:
            if created:
                target.unlink(missing_ok=True)
            raise
    else:
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=folder,
                                             delete=False) as stream:
                temp = Path(stream.name)
                stream.write(data)
            os.replace(temp, target)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
    return str(target)


def build_image(dockerfile, image):
    if not dockerfile.strip():
        raise ValueError('Dockerfile path is required.')
    path = Path(dockerfile).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'Dockerfile not found: {path}')
    return run(['docker','build','-t',token(image,'image name/tag'),'-f',str(path),str(path.parent)], timeout=900)


def list_images():
    return run(['docker','image','ls'])


def search_local_images(query):
    query = query.strip().casefold()
    if not query:
        raise ValueError('Search name/tag is required.')
    raw = run(['docker','image','ls','--format','{{json .}}'])
    matches = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        name, tag = row.get('Repository',''), row.get('Tag','')
        if any(query in field.casefold() for field in (name, tag, f'{name}:{tag}')):
            matches.append(row)
    return matches


def search_dockerhub(query):
    return run(['docker','search',token(query,'Docker Hub search term')], timeout=60)


def pull_image(image):
    return run(['docker','pull',token(image,'image name/tag')], timeout=900)


def list_containers(all_containers=False):
    return run(['docker','ps'] + (['-a'] if all_containers else []))


def container_token(value):
    value = token(value,'container ID/name')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', value):
        raise ValueError('Invalid container ID/name.')
    return value


def stop_container(value):
    return run(['docker','stop',container_token(value)], timeout=120)


def delete_container(value):
    return run(['docker','rm',container_token(value)], timeout=60)


def run_container(image, name, cpu=1.0, memory=256, host_port=0, container_port=80):
    image = token(image, 'image name/tag')
    name = container_token(name)
    if not 0.1 <= float(cpu) <= 64 or not 16 <= int(memory) <= 262144:
        raise ValueError('Invalid CPU or memory limit.')
    if not 0 <= int(host_port) <= 65535 or not 1 <= int(container_port) <= 65535:
        raise ValueError('Invalid port.')
    args = ['docker','run','-d','--name',name,'--cpus',str(cpu),'--memory',f'{int(memory)}m']
    if host_port:
        args += ['-p',f'127.0.0.1:{int(host_port)}:{int(container_port)}']
    return run(args + ['--pull=never',image], timeout=120)


def start_container(name):
    return run(['docker','start',container_token(name)], timeout=120)


def restart_container(name):
    return run(['docker','restart',container_token(name)], timeout=120)


def container_logs(name):
    return run(['docker','logs','--tail','100',container_token(name)], timeout=30, include_stderr=True)


def container_stats():
    return run(['docker','stats','--no-stream'], timeout=30)


def remove_image(image):
    return run(['docker','image','rm',token(image,'image name/tag')], timeout=60)
