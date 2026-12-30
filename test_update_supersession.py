import json,shutil,unittest
from unittest.mock import Mock,patch
import helper as h
import updates as u
import test_updates as updates_fixture
import test_update_workflow as workflow_fixture

class UpdateSupersessionTests(unittest.TestCase):
    def setUp(self):
        self.fixture=updates_fixture.UpdateTests();self.fixture.setUp();self.state=self.fixture.state
    def tearDown(self):self.fixture.tearDown()
    def newer(self):
        content,data,raw,sig=self.fixture.package()
        old=u.stage(data,raw,sig,h.BASE,self.state,lambda *args:content,False)
        new=self.state/'releases/0.2.1-beta.2';shutil.copytree(old,new)
        manifest=h.read_json(new/'manifest.json');manifest['version']=new.name;h.save(new/'manifest.json',manifest)
        data=dict(data,version=new.name,sequence=4,url=data['url'].replace('beta.1','beta.2'));raw=json.dumps(data).encode();sig=self.fixture.sign(raw)
        proofs=self.state/'verified-updates';(proofs/(new.name+'.json')).write_bytes(raw);(proofs/(new.name+'.sig')).write_bytes(sig)
        h.save(self.state/'pending-update.json',{'version':new.name,'sequence':4})
        return old,new
    def test_busy_helper_replaces_an_older_in_memory_queue(self):
        target=self.state/'releases/0.2.1-beta.2';h.save(self.state/'pending-update.json',{'version':target.name,'sequence':4})
        for previous in ('0.2.1-beta.1',target.name):
            with self.subTest(previous=previous):
                f=workflow_fixture.ManualUpdateTests();f.state=self.state;app=f.app_for_poll();app.pending_update=self.state/'releases'/previous
                app.busy=True;app.install_requested=True;app.update_error='previous staging error';app.refresh_update_ui=Mock();app.update_note=Mock()
                with patch('helper.STATE',self.state),patch('updates.finish_launcher_update'),patch('updates.pending_target',return_value=target),patch('updates.update_approved',return_value=False),patch('updates.launch_activation')as launch:h.App.poll(app)
                self.assertEqual(app.pending_update,target);self.assertTrue(app.busy);self.assertIsNone(app.update_error);launch.assert_not_called()
    def test_activation_selects_latest_authenticated_target(self):
        old,new=self.newer();target,data,pending=u.activation_target(old,self.state)
        self.assertEqual(target,new);self.assertEqual(data['sequence'],4);self.assertEqual(pending['version'],new.name)
    def test_activation_rejects_pending_sequence_without_matching_signature(self):
        old,new=self.newer();h.save(self.state/'pending-update.json',{'version':new.name,'sequence':5})
        with self.assertRaisesRegex(ValueError,'signed pending'):u.activation_target(old,self.state)
    def test_activation_rejects_tampered_latest_signature(self):
        old,new=self.newer();(self.state/'verified-updates'/(new.name+'.sig')).write_bytes(b'00'*64)
        with self.assertRaisesRegex(ValueError,'signature'):u.activation_target(old,self.state)
    def test_older_download_keeps_newer_authenticated_staging(self):
        old,new=self.newer();content,data,raw,sig=self.fixture.package()
        target=u.stage(data,raw,sig,h.BASE,self.state,lambda *args:content,False)
        self.assertEqual(target,new);self.assertEqual(h.read_json(self.state/'pending-update.json')['version'],new.name)
    def test_install_preserves_new_pending_marker_and_uses_own_sequence(self):
        old,new=self.newer();h.save(self.state/'pending-update.json',{'version':old.name,'sequence':3})
        h.save(self.state/'update-request.json',{'version':old.name})
        selected=u.activation_target(old,self.state)
        game=self.state/'game';(game/'Interface/AddOns').mkdir(parents=True);(game/'WTF').mkdir()
        def install(*args,**kwargs):
            h.save(self.state/'pending-update.json',{'version':new.name,'sequence':4})
            h.save(self.state/'update-request.json',{'version':new.name})
            return {'reloadRequired':False,'backup':'fixture'}
        with patch('updates.process_alive',return_value=False),patch('updates.activation_blocker',return_value=None),patch('updates.activation_target',return_value=selected),patch('helper.install',side_effect=install),patch('updates.subprocess.Popen'):
            u.activate(old,123,game,self.state)
        self.assertEqual(h.read_json(self.state/'active.json')['sequence'],3)
        self.assertEqual(h.read_json(self.state/'update-state.json')['highestSequence'],3)
        self.assertEqual(h.read_json(self.state/'pending-update.json')['version'],new.name)
        self.assertEqual(h.read_json(self.state/'update-request.json')['version'],new.name)
