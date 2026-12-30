import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import zram_status as z
class Cases(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.r=Path(t.name)
        (self.r/'sys/block').mkdir(parents=True)
        self.write('proc/swaps','Filename Type Size Used Priority\n')
        self.write('proc/meminfo','MemTotal: 960000 kB\nMemAvailable: 220000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n')
        self.write('proc/vmstat','oom_kill 0\n')
        self.write('proc/device-tree/model','Synthetic fixture\0')
        self.write('proc/device-tree/compatible','fixture,board\0fixture,soc\0')
        self.write('proc/sys/kernel/osrelease','5.10-fixture')
    def write(self,p,text):
        f=self.r/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
    def dev(self,n='zram0',size=0,algorithm='[lzo-rle] lz4'):
        self.write('sys/block/'+n+'/disksize',str(size));self.write('sys/block/'+n+'/comp_algorithm',algorithm)
        self.write('sys/block/'+n+'/mm_stat','4096 1024 8192 0 0 0 0')
    def invoke(self,*args):
        f=io.StringIO();rc=z.main(list(args),self.r,f);return rc,f.getvalue()
    def data(self):return json.loads(self.invoke('plan','--json')[1])
    def state(self):return self.data()['plan']
    def test_default_read_only(self):
        rc,s=self.invoke();self.assertEqual(rc,0);self.assertIn('SOMENTE LEITURA',s);self.assertIn('Nenhuma alteracao.',s)
        self.assertEqual(self.state(),'no_device')
    def test_active_target_observed(self):
        self.dev(size=z.TARGET_BYTES)
        self.write('proc/swaps','Filename Type Size Used Priority\n/dev/zram0 partition 393212 20 100\n')
        d=self.data();self.assertEqual(d['plan'],'target_observed');self.assertEqual(d['zram'][0]['ram_used_bytes'],8192)
        self.assertEqual(d['zram'][0]['swap_used_kib'],20)
    def test_idle_review_required(self):
        self.dev();self.assertEqual(self.state(),'review_required')
    def test_other_swap_preserved_and_path_hidden(self):
        self.dev();self.write('proc/swaps','Filename Type Size Used Priority\n/private/example.swap file 100 10 -2\n')
        d=self.data();self.assertEqual(d['plan'],'preserve_existing');self.assertEqual(d['other_active_swap_count'],1)
        self.assertNotIn('/private',json.dumps(d))
    def test_active_nonmatching_zram(self):
        self.dev(size=128*1024**2,algorithm='lzo-rle [lz4]')
        self.write('proc/swaps','Filename Type Size Used Priority\n/dev/zram0 partition 100 0 1\n')
        self.assertEqual(self.state(),'preserve_existing')
    def test_initialized_not_active_preserved(self):
        self.dev(size=1024);self.assertEqual(self.state(),'preserve_existing')
    def test_unknown_swap_policy(self):
        (self.r/'proc/swaps').unlink();self.dev();self.assertEqual(self.state(),'unknown')
        self.assertIsNone(self.data()['zram'][0]['active_swap'])
    def test_bad_swap_row_unknown(self):
        self.write('proc/swaps','Filename Type Size Used Priority\nbad\n');self.assertEqual(self.state(),'unknown')
    def test_race_unmatched_active_zram(self):
        self.dev();self.write('proc/swaps','Filename Type Size Used Priority\n/dev/zram3 partition 100 1 100\n')
        self.assertEqual(self.state(),'unknown')
        self.assertEqual(self.data()['unmatched_zram_swap_count'],1)
    def test_unsupported_algorithm(self):
        self.dev(algorithm='[lz4]');self.assertEqual(self.state(),'algorithm_unconfirmed')
    def test_device_stats_and_oom_unknown(self):
        self.dev();self.write('sys/block/zram0/mm_stat','malformed')
        self.write('proc/vmstat','oom_kill broken\n');d=self.data()
        self.assertIsNone(d['oom_kill_since_boot']);self.assertIsNone(d['zram'][0]['ram_used_bytes'])
        self.write('proc/vmstat','oom_kill 3\n');self.assertEqual(self.data()['oom_kill_since_boot'],3)
    def test_model_compatible_and_english(self):
        d=self.data();self.assertEqual(d['device_compatible'],['fixture,board','fixture,soc'])
        self.assertEqual(d['kernel_release'],'5.10-fixture')
        rc,s=self.invoke('plan','--lang','en');self.assertEqual(rc,0);self.assertIn('READ ONLY',s)
    def test_apply_undo_never_open_files(self):
        with patch.object(z,'snapshot',side_effect=AssertionError('do not read')):
            for cmd in ('apply','undo'):
                rc,s=self.invoke(cmd,'--json');self.assertEqual(rc,2);self.assertTrue(json.loads(s)['blocked'])
    def test_all_fixture_bytes_unchanged(self):
        self.dev();before={p.relative_to(self.r):p.read_bytes() for p in self.r.rglob('*') if p.is_file()}
        for cmd in ('status','plan','apply','undo'):self.invoke(cmd)
        after={p.relative_to(self.r):p.read_bytes() for p in self.r.rglob('*') if p.is_file()}
        self.assertEqual(before,after)
if __name__=='__main__':unittest.main()
