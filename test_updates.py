import hashlib
import io
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import helper as h
import updates as u

HERE=Path(__file__).parent

class UpdateTests(unittest.TestCase):
    def test_upstream_check_is_cached_metadata_only(self):
        calls=[]
        parts=h.ENGINE_VERSION.lstrip('v').split('.')
        future='v'+'.'.join(parts[:-1]+[str(int(parts[-1])+1)])
        def fetch(url,limit):
            calls.append(url)
            return json.dumps({'object':{'sha':h.ENGINE_MERGED_COMMIT}} if '/git/ref/' in url else {'tag_name':future}).encode()
        first=u.upstream_release(h.BASE,self.state,fetcher=fetch,now=100000)
        self.assertTrue(first['newer']);self.assertEqual(first['installed'],h.ENGINE_VERSION)
        second=u.upstream_release(h.BASE,self.state,fetcher=fetch,now=100001)
        self.assertEqual(first,second);self.assertEqual(len(calls),2)
        self.assertFalse((self.state/'pending-update.json').exists())
    def test_upstream_failure_does_not_disrupt_signed_updates(self):
        result=u.upstream_release(h.BASE,self.state,fetcher=lambda *a:b'not json',now=100000)
        self.assertEqual(result['status'],'unavailable')
    def test_upstream_numeric_order_and_invalid_tags(self):
        h.save(self.root/'manifest.json',{'engineVersion':'v1.0.99'})
        for tag,newer in [('v1.0.100',True),('v1.0.4',False),('v1.0.5',False)]:
            result=u.upstream_release(self.root,self.state,force=True,fetcher=lambda url,*a:json.dumps({'object':{'sha':h.ENGINE_MERGED_COMMIT}} if '/git/ref/' in url else {'tag_name':tag}).encode(),now=100000)
            self.assertEqual(result['newer'],newer)
        result=u.upstream_release(h.BASE,self.state,force=True,fetcher=lambda *a:b'{"tag_name":"../../bad"}',now=100000)
        self.assertEqual(result['status'],'unavailable')
    def test_merged_change_is_detected_with_unchanged_release(self):
        head='a'*40
        def fetch(url,limit):
            if '/git/ref/' in url:return json.dumps({'object':{'sha':head}}).encode()
            if '/compare/' in url:return b'{"status":"ahead","ahead_by":3}'
            return json.dumps({'tag_name':h.ENGINE_VERSION}).encode()
        result=u.upstream_release(h.BASE,self.state,force=True,fetcher=fetch,now=100000)
        self.assertFalse(result['newer']);self.assertTrue(result['mergedNewer'])
        self.assertEqual(result['mergedCommit'],head)
        self.assertFalse((self.state/'pending-update.json').exists())
    def test_cached_merged_notice_clears_after_upgrade(self):
        h.save(self.state/'engine-release-check.json',{'checkedAt':100000,'installedMergedCommit':'a'*40,'mergedNewer':True,'latest':h.ENGINE_VERSION})
        result=u.upstream_release(h.BASE,self.state,now=100001,fetcher=lambda *a: self.fail('Cached check fetched'))
        self.assertFalse(result['mergedNewer'])
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.state=self.root/'state';self.state.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def sign(self,data):
        source=self.root/'manifest.json';signature=self.root/'manifest.sig';source.write_bytes(data)
        subprocess.run([str(HERE/'signing/signrelease.exe'),'--key',str(HERE/'signing/release.ed25519'),'--file',str(source),'--out',str(signature)],check=True,capture_output=True)
        return signature.read_bytes()
    def package(self,extra=None):
        files={name:b'fixture' for name in ('GuildSim Helper.exe','GuildSim Launcher.exe','guildsim-engine.exe','addons/GuildSimBeta/GuildSimBeta.toc','ret-engine/retlocal.exe','ret-engine/retbulk.exe')}
        manifest={'version':'0.2.1-beta.1','files':{name:hashlib.sha256(value).hexdigest() for name,value in files.items()}}
        files['manifest.json']=json.dumps(manifest).encode()
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for name,value in files.items():z.writestr('GuildSimBeta-0.2.1-beta.1/'+name,value)
            if extra:z.writestr(extra,b'unsafe')
        content=out.getvalue();data={'schemaVersion':1,'channel':'beta','version':'0.2.1-beta.1','sequence':3,'sha256':hashlib.sha256(content).hexdigest(),'size':len(content),'url':'https://github.com/bryan970/guildsim/releases/download/v0.2.1-beta.1/bundle.zip'}
        raw=json.dumps(data).encode();return content,data,raw,self.sign(raw)
    def test_installed_native_verifier_accepts_signature(self):
        _,_,raw,sig=self.package();u.verify_signature(raw,sig,h.BASE)
    def test_modified_manifest_rejected_before_download(self):
        _,_,raw,sig=self.package()
        with self.assertRaisesRegex(ValueError,'signature'):u.metadata(raw+b' ',sig,h.BASE,self.state)
    def test_invalid_signature_rejected(self):
        _,_,raw,_=self.package()
        with self.assertRaisesRegex(ValueError,'signature'):u.metadata(raw,b'00'*64,h.BASE,self.state)
    def test_valid_release_committed_and_pending_marker_written(self):
        content,data,raw,sig=self.package()
        target=u.stage(data,raw,sig,h.BASE,self.state,lambda url,limit:content,False)
        self.assertEqual(h.read_json(target/'manifest.json')['version'],data['version'])
        self.assertEqual(h.read_json(self.state/'pending-update.json')['sequence'],3)
        self.assertEqual(u.pending_target(h.BASE,self.state),target)
    def test_pending_update_recovers_offline_without_download(self):
        content,data,raw,sig=self.package()
        target=u.stage(data,raw,sig,h.BASE,self.state,lambda *a:content,False)
        with patch('updates.fetch',side_effect=AssertionError('Must reuse the verified staged release')):
            self.assertEqual(u.pending_target(h.BASE,self.state),target)
    def test_pending_marker_needs_signed_proof(self):
        h.save(self.state/'pending-update.json',{'version':'0.2.1-beta.1','sequence':3})
        self.assertIsNone(u.pending_target(h.BASE,self.state))
    def test_tampered_pending_marker_and_signature_are_rejected(self):
        content,data,raw,sig=self.package();u.stage(data,raw,sig,h.BASE,self.state,lambda *a:content,False)
        h.save(self.state/'pending-update.json',{'version':data['version'],'sequence':4})
        with self.assertRaisesRegex(ValueError,'match signed'):u.pending_target(h.BASE,self.state)
        h.save(self.state/'pending-update.json',{'version':data['version'],'sequence':3})
        (self.state/'verified-updates'/(data['version']+'.sig')).write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'signature'):u.pending_target(h.BASE,self.state)
    def test_pending_update_cannot_traverse_or_recover_corrupt_release(self):
        h.save(self.state/'pending-update.json',{'version':'../../bad','sequence':3})
        with self.assertRaisesRegex(ValueError,'version'):u.pending_target(h.BASE,self.state)
        content,data,raw,sig=self.package();target=u.stage(data,raw,sig,h.BASE,self.state,lambda *a:content,False)
        (target/'guildsim-engine.exe').write_bytes(b'corrupt')
        with self.assertRaises(ValueError):u.pending_target(h.BASE,self.state)
    def test_corrupt_download_preserves_current_version(self):
        content,data,raw,sig=self.package();h.save(self.state/'active.json',{'version':h.VERSION})
        with self.assertRaisesRegex(ValueError,'checksum'):u.stage(data,raw,sig,h.BASE,self.state,lambda url,limit:content+b'bad',False)
        self.assertEqual(h.read_json(self.state/'active.json')['version'],h.VERSION)
        self.assertFalse((self.state/'pending-update.json').exists())
    def test_authenticated_archive_still_cannot_traverse(self):
        content,data,raw,sig=self.package('GuildSimBeta-0.2.1-beta.1/../../escape.exe')
        with self.assertRaisesRegex(ValueError,'Unsafe'):u.stage(data,raw,sig,h.BASE,self.state,lambda url,limit:content,False)
        self.assertFalse((self.root/'escape.exe').exists())
    def test_wrong_root_rejected(self):
        content,data,raw,sig=self.package('another-root/file')
        with self.assertRaisesRegex(ValueError,'root'):u.stage(data,raw,sig,h.BASE,self.state,lambda url,limit:content,False)
    def test_rollback_metadata_rejected(self):
        _,_,raw,sig=self.package();h.save(self.state/'update-state.json',{'highestSequence':4})
        with self.assertRaisesRegex(ValueError,'Older release'):u.metadata(raw,sig,h.BASE,self.state)
    def test_wrong_repository_rejected(self):
        _,data,_,_=self.package();data['url']='https://example.org/untrusted.zip';raw=json.dumps(data).encode()
        with self.assertRaisesRegex(ValueError,'repository'):u.metadata(raw,self.sign(raw),h.BASE,self.state)
    def test_link_and_windows_special_paths_rejected(self):
        class Archive:
            def __init__(self,rows):self.rows=rows
            def infolist(self):return self.rows
        for name in ('/absolute','../escape','a\\escape','a:stream','CON.txt','a/trailing.','a/trailing '):
            with self.subTest(path=name),self.assertRaises(ValueError):u.safe_members(Archive([zipfile.ZipInfo(name)]))
        linked=zipfile.ZipInfo('a/link');linked.external_attr=(stat.S_IFLNK|0o777)<<16
        with self.assertRaisesRegex(ValueError,'Linked'):u.safe_members(Archive([linked]))
    def test_case_duplicate_rejected(self):
        archive=type('A',(),{'infolist':lambda self:[zipfile.ZipInfo('A/File'),zipfile.ZipInfo('a/file')]})()
        with self.assertRaisesRegex(ValueError,'Duplicate'):u.safe_members(archive)
    def test_incomplete_release_rejected(self):
        h.save(self.root/'manifest.json',{'version':'0.2.1-beta.1','files':{}})
        with self.assertRaisesRegex(ValueError,'Incomplete'):u.verify_directory(self.root,'0.2.1-beta.1')
    def test_activation_defers_incompatible_addon_while_wow_is_open(self):
        target=self.state/'releases/0.2.1-beta.1';target.mkdir(parents=True)
        with patch('updates.verify_directory'),patch('updates.process_alive',return_value=False),patch('updates.activation_blocker',return_value='Close WoW for changed addon files.'):
            with self.assertRaisesRegex(ValueError,'Close WoW'):u.activate(target,100,'fake',self.state)
        self.assertFalse((self.state/'active.json').exists())

if __name__=='__main__':unittest.main(verbosity=2)
