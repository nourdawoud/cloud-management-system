import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from cloudsphere import registry as r, docker_ops as d, commands as c, monitoring as m

class NewDockerTests(unittest.TestCase):
    @patch('cloudsphere.docker_ops.run')
    def test_run_local_only(self,run):
        d.run_container('demo:v1','test',1.0,256,8080,80)
        run.assert_called_once_with(['docker','run','-d','--name','test','--cpus','1.0','--memory','256m','-p','127.0.0.1:8080:80','--pull=never','demo:v1'],timeout=120)
    @patch('cloudsphere.docker_ops.run')
    def test_invalid_limits(self,run):
        for args in [('demo','x',0,256,0,80),('demo','x',1,1,0,80),('demo','x',1,256,65536,80)]:
            with self.assertRaises(ValueError): d.run_container(*args)
        run.assert_not_called()
    @patch('cloudsphere.docker_ops.run')
    def test_actions(self,run):
        for fn,expected in [(d.start_container,['docker','start','demo']),(d.restart_container,['docker','restart','demo']),(d.remove_image,['docker','image','rm','demo']),(d.container_logs,['docker','logs','--tail','100','demo'])]:
            fn('demo'); self.assertEqual(run.call_args.args[0],expected)
        self.assertTrue(run.call_args.kwargs['include_stderr'])
        d.container_stats(); self.assertEqual(run.call_args.args[0],['docker','stats','--no-stream'])
    @patch('cloudsphere.commands.subprocess.run')
    def test_utf8_and_logs(self,run):
        run.return_value = subprocess.CompletedProcess([],0,'hello…','stderr')
        self.assertEqual(c.run(['docker','logs'],include_stderr=True),'hello…stderr')
        self.assertEqual(run.call_args.kwargs['encoding'],'utf-8')
        self.assertEqual(c.run(['docker','ps']),'hello…')

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve(); self.folder=self.root/'demo-1';self.folder.mkdir()
        self.rec={'id':'demo-1','name':'demo','cpu':1,'memory':512,'disk_size':'2G','iso':'test.iso','pid':None,'created_at':None}
        r.save(self.folder,self.rec); (self.folder/'disk.qcow2').touch()
    def test_list_stopped(self):
        self.assertEqual(r.list_vms(self.root)[0]['status'],'Stopped')
    def test_ignore_unmanaged_and_traversal(self):
        (self.root/'legacy').mkdir()
        self.assertEqual(len(r.list_vms(self.root)),1)
        with self.assertRaises(ValueError): r.load('../demo-1',self.root)
    def test_delete_stopped(self):
        r.delete_vm('demo-1',self.root); self.assertFalse(self.folder.exists())
    def test_refuse_unexpected_file(self):
        (self.folder/'notes.txt').touch()
        with self.assertRaises(ValueError): r.delete_vm('demo-1',self.root)
        self.assertTrue(self.folder.exists())
    def test_unverified_pid_blocks_delete_and_stop(self):
        self.rec.update(pid=123,created_at=None);r.save(self.folder,self.rec)
        for fn in [r.delete_vm,r.force_stop,r.start_vm]:
            with self.assertRaises(ValueError): fn('demo-1',self.root)
    @patch('cloudsphere.registry.psutil.Process')
    def test_pid_reuse(self,process):
        self.rec.update(pid=123,created_at=100.0)
        process.return_value.create_time.return_value=200.0
        self.assertEqual(r.process_state(self.rec,self.folder)[0],'Stopped')
    @patch('cloudsphere.registry.psutil.Process')
    def test_verified_force_stop(self,process):
        self.rec.update(pid=123,created_at=100.0);r.save(self.folder,self.rec)
        p=process.return_value;p.create_time.return_value=100.0;p.is_running.return_value=True;p.status.return_value='running';p.exe.return_value='qemu-system-x86_64';p.cmdline.return_value=[f'file={self.folder / "disk.qcow2"},format=qcow2']
        r.force_stop('demo-1',self.root);p.terminate.assert_called_once();self.assertIsNone(r.load('demo-1',self.root)[1]['pid'])
    @patch('cloudsphere.vm_ops.launch')
    @patch('cloudsphere.vm_ops.check_host')
    @patch('cloudsphere.registry.run')
    def test_start_disk(self,run,check,launch):
        r.start_vm('demo-1',self.root,boot_iso=False)
        self.assertIsNone(launch.call_args.kwargs['iso'])

class MonitoringTests(unittest.TestCase):
    def test_real_snapshot(self):
        data=m.snapshot();self.assertGreater(data['ram_total_mb'],0);self.assertGreaterEqual(data['disk_free_gib'],0)
    def test_rules(self):
        s={'ram_available_mb':2048,'logical_cpus':4}
        self.assertEqual(m.recommend(1,512,s)['decision'],'Passes snapshot rules')
        self.assertEqual(len(m.recommend(8,2048,s)['reasons']),2)
        self.assertEqual(m.recommend(1,512,s)['max_ram_mb'],1024)
    def test_low_ram(self):
        self.assertEqual(m.recommend(1,512,{'ram_available_mb':100,'logical_cpus':1})['max_ram_mb'],0)
