import json,subprocess,unittest
from pathlib import Path
import helper as h
import ret_runtime as r
class RetOnlyTests(unittest.TestCase):
    def test_reviewed_cache_identity_rejects_changed_setup_contexts(self):
        import hashlib,tempfile,sys
        sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
        import run
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);engine=root/'retbulk.exe';engine.write_bytes(b'new engine')
            old=b'reviewed prior identity';key=hashlib.sha256(old).hexdigest()
            (root/'cache-identities').mkdir();(root/'cache-identities'/(key+'.bin')).write_bytes(old)
            (root/'provenance.json').write_text(json.dumps({'nativeCacheCompatibility':{'retbulk.exe':{'identitySha256':key,'executableSha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'requiresUnspecifiedAreas':True,'excludedItemIds':[278915]}}}))
            self.assertEqual(run.native_bytes(engine),old)
            for relative,value in [('scenario.json',{'encounter':{'areaTypes':[2]}}),('config.json',{'fight_profiles':[{'encounter':{'areaTypes':[2]}}]}),('output/result.json',{'request':{'encounter':{'areaTypes':['AreaTypeMountainous']}}}),('scenario.json',{'target_gear':{'items':[{'id':278915}]}}),('config.json',{'trinket_pool_ids':['278915']})]:
                target=root/relative;target.parent.mkdir(exist_ok=True);target.write_text(json.dumps(value))
                self.assertEqual(run.native_bytes(engine),b'new engine')
                target.write_text('{}')
                self.assertEqual(run.native_bytes(engine),old)
            capture=root/'capture.lua';capture.write_text('items={{id=278915}}')
            (root/'config.json').write_text(json.dumps({'saved_variables':str(capture)}))
            self.assertEqual(run.native_bytes(engine),b'new engine')
            capture.write_text('items={{id=12640}}')
            self.assertEqual(run.native_bytes(engine),old)
            (root/'scenario.json').write_text('{')
            self.assertEqual(run.native_bytes(engine),b'new engine')
    def test_public_profiles_and_native_capabilities_are_paladin_only(self):
        self.assertEqual(set(h.PROFILES),{'ret'})
        self.assertEqual(set(h.read_json(h.BASE/'profiles.json')['profiles']),{'ret'})
        result=subprocess.run([str(h.BASE/'guildsim-engine.exe'),'--capabilities'],capture_output=True,text=True,check=True)
        self.assertEqual(set(json.loads(result.stdout)),{'Paladin'})
        self.assertEqual(set(h.read_json(h.BASE/'defaults.json')),{'ret'})
    def test_other_classes_cannot_select_or_run_a_profile(self):
        for klass,profile in [('priest','disc-raid'),('warrior','prot-warrior')]:
            with self.assertRaisesRegex(ValueError,'Paladin'):h.profile_for({'class':klass})
            with self.assertRaisesRegex(ValueError,'unsupported profile'):h.native({'profile':profile,'character':{'class':klass}})
    def test_addon_does_not_load_other_class_screens(self):
        toc=(h.BASE/'addons/GuildSimBeta/GuildSimBeta.toc').read_text()
        self.assertNotIn('GuildSim.lua',toc);self.assertNotIn('TankSettings.lua',toc)
        self.assertFalse((h.BASE/'addons/GuildSimBeta/GuildSim.lua').exists())
    def test_ret_bootstrap_uses_full_catalog_without_a_second_scheduled_run(self):
        import test_ret_runtime
        case=test_ret_runtime.RuntimeTests();case.setUp()
        try:
            work=r.bootstrap(case.entry,case.settings,h.BASE,case.state)
            config=h.read_json(work/'config.json')
            self.assertEqual(config['refresh_scope'],'all')
            self.assertFalse(config['auto_full_catalog'])
        finally:case.tearDown()

    def test_reviewed_item_revision_keeps_current_cache_but_invalidates_future_changes(self):
        import hashlib,tempfile,sys
        sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
        import run
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);engine=root/'retbulk.exe';engine.write_bytes(b'current executable')
            prior=b'reviewed executable with fixed item';key=hashlib.sha256(prior).hexdigest()
            (root/'cache-identities').mkdir();(root/'cache-identities'/(key+'.bin')).write_bytes(prior)
            review={'identitySha256':key,'executableSha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'excludedItemIds':[278915],'identityItemModelRevisions':{'278915':'fixed-v1'}}
            metadata={'itemModelRevisions':{'278915':'fixed-v1'},'nativeCacheCompatibility':{'retbulk.exe':review}}
            provenance=root/'provenance.json';provenance.write_text(json.dumps(metadata))
            for relative,value in [('config.json',{'trinket_pool_ids':[278915]}),('scenario.json',{'target_gear':{'items':[{'id':278915}]}}),('output/result.json',{'export':{'gear':{'items':[{'id':278915}]}}})]:
                with self.subTest(source=relative):
                    target=root/relative;target.parent.mkdir(exist_ok=True);target.write_text(json.dumps(value))
                    self.assertEqual(run.native_bytes(engine),prior);target.write_text('{}')
            capture=root/'capture.lua';capture.write_text('items={{id=278915}}')
            (root/'config.json').write_text(json.dumps({'saved_variables':str(capture)}))
            self.assertEqual(run.native_bytes(engine),prior)
            for current,known in [({'278915':'fixed-v2'},{'278915':'fixed-v1'}),({'278915':'fixed-v1'},{'278915':'other'}),({}, {'278915':'fixed-v1'}),({'278915':'fixed-v1'},{}),({'278915':''},{'278915':''})]:
                with self.subTest(current=current,known=known):
                    metadata['itemModelRevisions']=current;review['identityItemModelRevisions']=known
                    provenance.write_text(json.dumps(metadata));self.assertEqual(run.native_bytes(engine),b'current executable')

    def test_revision_review_does_not_bypass_hash_area_or_context_guards(self):
        import hashlib,tempfile,sys
        sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
        import run
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);engine=root/'retlocal.exe';engine.write_bytes(b'current executable')
            prior=b'reviewed executable with fixed item';key=hashlib.sha256(prior).hexdigest()
            cache=root/'cache-identities';cache.mkdir();identity=cache/(key+'.bin');identity.write_bytes(prior)
            review={'identitySha256':key,'executableSha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'excludedItemIds':[278915],'identityItemModelRevisions':{'278915':'fixed-v1'},'requiresUnspecifiedAreas':True}
            (root/'provenance.json').write_text(json.dumps({'itemModelRevisions':{'278915':'fixed-v1'},'nativeCacheCompatibility':{'retlocal.exe':review}}))
            config=root/'config.json';config.write_text(json.dumps({'catalog_reference_trinkets':[{'id':278915}]}))
            self.assertEqual(run.native_bytes(engine),prior)
            scenario=root/'scenario.json';scenario.write_text(json.dumps({'encounter':{'areaTypes':[2]}}))
            self.assertEqual(run.native_bytes(engine),b'current executable');scenario.write_text('{}')
            config.write_text('{');self.assertEqual(run.native_bytes(engine),b'current executable');config.write_text('{}')
            engine.write_bytes(b'unreviewed executable');self.assertEqual(run.native_bytes(engine),b'unreviewed executable')
            engine.write_bytes(b'current executable');identity.write_bytes(b'corrupt identity');self.assertEqual(run.native_bytes(engine),b'current executable')
