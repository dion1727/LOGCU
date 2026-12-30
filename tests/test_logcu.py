import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
from hash_core import (ALGORITHMS, DEMO_USERS, add_user, all_records, change_password,
                       check_database, digest_of, parse_records, seed_records, verify_login)

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)
        seed_records(DEMO_USERS,self.db)

    def test_known_vectors_abc(self):
        expected={
            'md5':'900150983cd24fb0d6963f7d28e17f72',
            'sha1':'a9993e364706816aba3e25717850c26c9cd0d89d',
            'sha256':'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
            'sha512':'ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f'
        }
        for alg,out in expected.items():
            with self.subTest(algorithm=alg):self.assertEqual(digest_of('abc',alg),out)

    def test_5_demo_users_four_files(self):
        for alg in ALGORITHMS:
            with self.subTest(alg=alg):
                text=(self.db/f'password_{alg}.txt').read_text()
                self.assertEqual(len(parse_records(text,alg)),5)
                self.assertNotIn('Sakura#2026',text)
                self.assertIn('sakura:',text)
                self.assertEqual(len(parse_records(text,alg)['sakura']),ALGORITHMS[alg]().digest_size*2)

    def test_20_good_and_wrong(self):
        for alg in ALGORITHMS:
            for user,password in DEMO_USERS:
                self.assertTrue(verify_login(user,password,alg,self.db)['success'])
                self.assertFalse(verify_login(user,'wrong-password',alg,self.db)['success'])

    def test_new_user_and_change_password(self):
        add_user('naya','New#2026',self.db)
        for alg in ALGORITHMS:self.assertTrue(verify_login('naya','New#2026',alg,self.db)['success'])
        change_password('naya','New#2026','Updated@789',self.db)
        for alg in ALGORITHMS:
            self.assertFalse(verify_login('naya','New#2026',alg,self.db)['success'])
            self.assertTrue(verify_login('naya','Updated@789',alg,self.db)['success'])
            self.assertNotIn('Updated@789',(self.db/f'password_{alg}.txt').read_text())
        self.assertTrue(check_database(self.db)['consistent'])

    def test_reject_invalid_data(self):
        bad_cases=['abc','xx:y','xxxy:nonhex','abcd:abc\nabcd:def']
        for case in bad_cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):parse_records(case)
        with self.assertRaises(ValueError):digest_of('abc','sha3')
        with self.assertRaises(ValueError):add_user('bad name','password123',self.db)
        with self.assertRaises(ValueError):add_user('sakura','duplicate-pass',self.db)
        with self.assertRaises(ValueError):change_password('sakura','not-correct','New#2026',self.db)

    def test_reset_restores_samples(self):
        add_user('naya','New#2026',self.db)
        seed_records(DEMO_USERS,self.db)
        self.assertEqual(len(all_records(self.db)['sha256']),5)
        self.assertNotIn('naya',all_records(self.db)['md5'])

class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.original=app.DATABASE
        app.DATABASE=Path(cls.tmp.name);seed_records(DEMO_USERS,app.DATABASE)
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.port=cls.server.server_address[1]
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3)
        app.DATABASE=cls.original;cls.tmp.cleanup()
    def request(self,path,payload=None):
        url=f'http://127.0.0.1:{self.port}{path}'
        if payload is None:req=urllib.request.Request(url)
        else:req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=5) as r:
                return r.status,r.read(),dict(r.headers)
        except urllib.error.HTTPError as exc:
            return exc.code,exc.read(),dict(exc.headers)

    def test_each_page_and_assets(self):
        for path in sorted(app.PAGES | app.STATIC_FILES):
            with self.subTest(path=path):
                status,body,_=self.request(path)
                self.assertEqual(status,200)
                self.assertGreater(len(body),10)

    def test_login_correct_wrong_unknown(self):
        for alg in ALGORITHMS:
            status,body,_=self.request('/api/login',{'username':'sakura','password':'Sakura#2026','algorithm':alg})
            self.assertEqual(status,200);self.assertTrue(json.loads(body)['success'])
            status,body,_=self.request('/api/login',{'username':'sakura','password':'incorrect','algorithm':alg})
            self.assertFalse(json.loads(body)['success'])
            status,body,_=self.request('/api/login',{'username':'nobody','password':'incorrect','algorithm':alg})
            self.assertFalse(json.loads(body)['success'])

    def test_hash_compare(self):
        code,data,_=self.request('/api/hash',{'text':'abc','algorithm':'sha256'})
        self.assertEqual(code,200);self.assertEqual(json.loads(data)['digest'],digest_of('abc','sha256'))
        _,body,_=self.request('/api/compare',{'text_a':'abc','text_b':'abd','algorithm':'sha256'})
        self.assertFalse(json.loads(body)['identical'])
        _,body,_=self.request('/api/compare',{'text_a':'abc','text_b':'abc','algorithm':'sha256'})
        self.assertTrue(json.loads(body)['identical'])

    def test_download_txt_and_zip_only_digests(self):
        code,data,headers=self.request('/api/download/sha256')
        self.assertEqual(code,200);self.assertIn('attachment',headers['Content-Disposition'])
        self.assertNotIn(b'Sakura#2026',data)
        code,data,_=self.request('/api/export-all')
        self.assertEqual(code,200)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(set(archive.namelist()),{f'password_{a}.txt' for a in ALGORITHMS})
            for name in archive.namelist():self.assertNotIn(b'Sakura#2026',archive.read(name))

    def test_demo_run_41_passes(self):
        code,body,_=self.request('/api/demo-test',{})
        result=json.loads(body)
        self.assertEqual(code,200);self.assertEqual(result['passed'],41)
        self.assertEqual(result['total'],41)

    def test_register_and_health(self):
        code,body,_=self.request('/api/register',{'username':'newdemo','password':'Super#222'})
        self.assertEqual(code,201)
        for alg in ALGORITHMS:
            _,body,_=self.request('/api/login',{'username':'newdemo','password':'Super#222','algorithm':alg})
            self.assertTrue(json.loads(body)['success'])
        _,body,_=self.request('/api/health')
        self.assertTrue(json.loads(body)['consistent'])

    def test_change_password_api(self):
        code,body,_=self.request('/api/change-password',{'username':'sakura','old_password':'Sakura#2026','new_password':'Sakura#2027'})
        self.assertEqual(code,200)
        for algorithm in ALGORITHMS:
            _,body,_=self.request('/api/login',{'username':'sakura','password':'Sakura#2027','algorithm':algorithm})
            self.assertTrue(json.loads(body)['success'])
        code,body,_=self.request('/api/change-password',{'username':'sakura','old_password':'Sakura#2027','new_password':'Sakura#2026'})
        self.assertEqual(code,200)

    def test_reset_requires_confirmation(self):
        code,_,_=self.request('/api/reset-demo',{'confirmation':'no'})
        self.assertEqual(code,400)
        code,_,_=self.request('/api/reset-demo',{'confirmation':'RESET DEMO'})
        self.assertEqual(code,200)
        _,body,_=self.request('/api/users')
        self.assertEqual(json.loads(body)['count'],5)

    def test_bad_inputs(self):
        code,_,_=self.request('/api/hash',{'text':'abc','algorithm':'rot13'})
        self.assertEqual(code,400)
        code,_,_=self.request('/api/hash',{'text':'x'*20000,'algorithm':'md5'})
        self.assertEqual(code,413)


    def test_five_submission_files_and_dummy_endpoint(self):
        code, data, headers = self.request('/api/export-submission')
        self.assertEqual(code, 200)
        self.assertIn('application/zip', headers['Content-Type'])
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(set(archive.namelist()), {'password_real.txt'} | {f'password_{a}.txt' for a in ALGORITHMS})
            self.assertIn(b'sakura:Sakura#2026', archive.read('password_real.txt'))
            for a in ALGORITHMS:
                self.assertNotIn(b'Sakura#2026', archive.read(f'password_{a}.txt'))
        code, raw, _ = self.request('/api/download-demo')
        self.assertEqual(code, 200)
        self.assertIn(b'sakura:Sakura#2026', raw)
        code, data, _ = self.request('/api/demo-accounts')
        self.assertEqual(code, 200)
        self.assertEqual(len(json.loads(data)['users']), 5)

    def test_navigation_includes_nine_pages_and_active_dot_code(self):
        source = (ROOT / 'static/index.html').read_text(encoding='utf-8')
        js = (ROOT / 'static/script.js').read_text(encoding='utf-8')
        css = (ROOT / 'static/style.css').read_text(encoding='utf-8')
        self.assertEqual(source.count('class="page page-inner"') + source.count('class="page page-home"'), 9)
        self.assertEqual(source.count('<a data-link href="/algoritma" aria-label="Algoritma"'), 1)
        self.assertIn("$('rail-current').textContent=", js)
        self.assertIn(".rail-pages a.active span{background:var(--red)", css)
        self.assertIn('body:has(.page-inner.is-active) .rail{display:flex!important}', css)

if __name__=='__main__':unittest.main()
