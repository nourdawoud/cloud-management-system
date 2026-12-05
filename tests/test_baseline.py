import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from cloudsphere import docker_ops as d, vm_ops as v, commands as c

class DockerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def test_create_dockerfile(self):
        p = Path(d.create_dockerfile(str(self.folder), 'FROM alpine'))
        self.assertEqual(p.read_text(), 'FROM alpine\n')

    def test_no_unconfirmed_overwrite(self):
        p = self.folder/'Dockerfile'; p.write_text('old')
        with self.assertRaises(ValueError): d.create_dockerfile(str(self.folder), 'new')
        self.assertEqual(p.read_text(), 'old')

    def test_explicit_overwrite(self):
        p = self.folder/'Dockerfile'; p.write_text('old')
        d.create_dockerfile(str(self.folder), 'new', True)
        self.assertEqual(p.read_text(), 'new\n')

    def test_empty_path_or_content(self):
        for path, content in [('', 'FROM alpine'), (str(self.folder), ' ')]:
            with self.subTest(path=path), self.assertRaises(ValueError): d.create_dockerfile(path, content)

    @patch('cloudsphere.docker_ops.run')
    def test_build_relative_path(self, run):
        import os
        old = Path.cwd()
        try:
            os.chdir(self.folder)
            Path('Dockerfile').write_text('FROM alpine')
            d.build_image('Dockerfile','demo:1')
            run.assert_called_once_with(['docker','build','-t','demo:1','-f',str(self.folder.resolve()/'Dockerfile'),str(self.folder.resolve())],timeout=900)
        finally: os.chdir(old)

    @patch('cloudsphere.docker_ops.run')
    def test_list_images(self, run):
        d.list_images(); run.assert_called_once_with(['docker','image','ls'])

    @patch('cloudsphere.docker_ops.run')
    def test_search_name_tag(self, run):
        rows = [{'Repository':'nginx','Tag':'latest','ID':'abc'}, {'Repository':'alpine','Tag':'3','ID':'nginx:latest'}]
        run.return_value = '\n'.join(map(json.dumps, rows))
        self.assertEqual(d.search_local_images('nginx:latest'), [rows[0]])
        self.assertEqual(d.search_local_images('LATEST'), [rows[0]])
        self.assertEqual(d.search_local_images('notfound'), [])

    @patch('cloudsphere.docker_ops.run')
    def test_dockerhub_search(self, run):
        d.search_dockerhub('alpine'); run.assert_called_once_with(['docker','search','alpine'],timeout=60)

    @patch('cloudsphere.docker_ops.run')
    def test_pull(self, run):
        d.pull_image('alpine:3.22'); run.assert_called_once_with(['docker','pull','alpine:3.22'],timeout=900)

    @patch('cloudsphere.docker_ops.run')
    def test_running_containers(self, run):
        d.list_containers(); run.assert_called_once_with(['docker','ps'])

    @patch('cloudsphere.docker_ops.run')
    def test_all_containers(self, run):
        d.list_containers(True); run.assert_called_once_with(['docker','ps','-a'])

    @patch('cloudsphere.docker_ops.run')
    def test_stop(self, run):
        d.stop_container('demo'); run.assert_called_once_with(['docker','stop','demo'],timeout=120)

    @patch('cloudsphere.docker_ops.run')
    def test_delete(self, run):
        d.delete_container('demo'); run.assert_called_once_with(['docker','rm','demo'],timeout=60)

    @patch('cloudsphere.docker_ops.run')
    def test_invalid_tokens_never_execute(self, run):
        for fn in [d.stop_container,d.delete_container,d.pull_image,d.search_dockerhub]:
            for s in ['', '--help', 'two words']:
                with self.subTest(fn=fn,s=s), self.assertRaises(ValueError): fn(s)
        run.assert_not_called()

class VMTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.iso = self.folder/'test image.iso'; self.iso.touch()
        self.host_patch = patch('cloudsphere.vm_ops.check_host'); self.host_patch.start(); self.addCleanup(self.host_patch.stop)

    def test_valid_inputs(self):
        self.assertEqual(v.validate(2,2048,'10G',str(self.iso),'demo')[:3], (2,2048,'10G'))

    def test_invalid_disk(self):
        for disk in ['abcG','0G','-10G','10G extra','2.5G']:
            with self.subTest(disk=disk), self.assertRaises(ValueError): v.validate(2,2048,disk,str(self.iso),'demo')

    def test_invalid_cpu_ram_iso_name(self):
        for args in [(0,2048,'10G',str(self.iso),'demo'),(2,1,'10G',str(self.iso),'demo'),(2,2048,'10G','missing.iso','demo'),(2,2048,'10G',str(self.iso),'../bad')]:
            with self.subTest(args=args), self.assertRaises(ValueError): v.validate(*args)

    def test_config_comments_and_blank_lines(self):
        cfg = v.parse_config(f'# Demo\n\nname=demo\ncpu=2\nmemory=2048\ndisk_size=10G\niso={self.iso}\n')
        self.assertEqual(cfg['cpu'],'2'); self.assertEqual(cfg['iso'],str(self.iso))

    def test_config_rejects_bad_entries(self):
        for cfg in ['cpu=2','cpu=2\ncpu=4','bad entry','unknown=2']:
            with self.subTest(cfg=cfg), self.assertRaises(ValueError): v.parse_config(cfg)

    @patch('cloudsphere.vm_ops.subprocess.Popen')
    @patch('cloudsphere.vm_ops.run')
    def test_interactive_unique_disks_and_nonblocking_launch(self, run, popen):
        proc = popen.return_value; proc.pid = 42; proc.wait.side_effect = subprocess.TimeoutExpired('qemu',1)
        a = v.create_vm(2,2048,'10G',str(self.iso),'demo',self.folder/'vms')
        b = v.create_vm(2,2048,'10G',str(self.iso),'demo',self.folder/'vms')
        self.assertNotEqual(a['disk'],b['disk']); self.assertEqual(a['pid'],42)
        args = popen.call_args.args[0]
        self.assertIn(str(self.iso.resolve()),args); self.assertNotIn('-nographic',args)
        self.assertNotIn('shell',popen.call_args.kwargs)
        self.assertEqual(run.call_args.args[0][-1],'10G')

    @patch('cloudsphere.vm_ops.subprocess.Popen')
    @patch('cloudsphere.vm_ops.run')
    def test_config_launch(self, run, popen):
        proc = popen.return_value; proc.pid = 43; proc.wait.side_effect = subprocess.TimeoutExpired('qemu',1)
        cfg = v.parse_config(f'name=cfg\ncpu=1\nmemory=512\ndisk_size=5G\niso={self.iso}')
        result = v.create_vm(**cfg,workspace=self.folder/'vms')
        self.assertEqual(result['name'],'cfg'); self.assertEqual(result['pid'],43)

    @patch('cloudsphere.vm_ops.subprocess.Popen')
    @patch('cloudsphere.vm_ops.run')
    def test_early_vm_failure(self, run, popen):
        popen.return_value.pid = 424242
        popen.return_value.wait.return_value = 1
        with self.assertRaisesRegex(c.ToolError,'exited early'): v.create_vm(2,2048,'10G',str(self.iso),'demo',self.folder/'vms')

class HostTests(unittest.TestCase):
    @patch('cloudsphere.vm_ops.psutil.virtual_memory')
    @patch('cloudsphere.vm_ops.psutil.cpu_count', return_value=4)
    def test_host_resource_guard(self, cpu, memory):
        memory.return_value.available = 4096 * 1024 * 1024
        v.check_host(2,2048)
        with self.assertRaisesRegex(ValueError,'CPU'): v.check_host(8,2048)
        with self.assertRaisesRegex(ValueError,'RAM'): v.check_host(2,4096)

class CommandTests(unittest.TestCase):
    @patch('cloudsphere.commands.subprocess.run')
    def test_success_and_no_shell(self, runner):
        runner.return_value = subprocess.CompletedProcess([],0,'OK','')
        self.assertEqual(c.run(['docker','ps']),'OK')
        self.assertFalse(runner.call_args.kwargs.get('shell',False))

    @patch('cloudsphere.commands.subprocess.run')
    def test_stderr(self, runner):
        runner.return_value = subprocess.CompletedProcess([],1,'','daemon not running')
        with self.assertRaisesRegex(c.ToolError,'daemon not running'): c.run(['docker','ps'])

    @patch('cloudsphere.commands.subprocess.run')
    def test_missing_executable(self, runner):
        runner.side_effect = FileNotFoundError()
        with self.assertRaisesRegex(c.ToolError,'not found'): c.run(['docker','ps'])

    @patch('cloudsphere.commands.subprocess.run')
    def test_timeout(self, runner):
        runner.side_effect = subprocess.TimeoutExpired('docker',1)
        with self.assertRaisesRegex(c.ToolError,'timed out'): c.run(['docker','ps'],timeout=1)

    @patch('cloudsphere.commands.run')
    def test_health_independent(self, run):
        run.side_effect = ['CLI version',c.ToolError('daemon stopped'),'QEMU version','img version']
        result = c.health(); self.assertTrue(result['Docker CLI'][0]); self.assertFalse(result['Docker engine'][0]); self.assertTrue(result['QEMU'][0])

if __name__ == '__main__': unittest.main()
