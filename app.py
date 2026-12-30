"""LOGCU DISKAL — website Python lokal, tanpa pustaka tambahan."""
from __future__ import annotations
import io
import json
import mimetypes
import os
import sys
import threading
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from hash_core import (
    ALGORITHMS, LABELS, DEMO_USERS, add_user, all_records, change_password,
    check_database, digest_of, file_of, read_records, seed_records, verify_login,
)

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / 'static'
DATABASE = ROOT / 'database'
HOST = '127.0.0.1'
PORT = 8786
WRITE_LOCK = threading.RLock()
MAX_REQUEST = 16_384
PAGES = {'/', '/login', '/registrasi', '/database', '/hash-lab', '/pengujian', '/tutorial', '/algoritma', '/tentang'}
STATIC_FILES = {'/style.css', '/script.js', '/guardian-lion.webp', '/sakura-branch.webp', '/favicon.svg'}


def demo_export() -> bytes:
    """Ekspor hanya akun latihan bawaan, tanpa membaca berkas pribadi."""
    header = '# DATA DUMMY KHUSUS PRAKTIKUM — JANGAN GUNAKAN PASSWORD ASLI PRIBADI\n# username:password\n'
    return (header + ''.join(f'{u}:{p}\n' for u, p in DEMO_USERS)).encode('utf-8')


def prepare_database(folder: Path) -> None:
    files = [file_of(folder, alg) for alg in ALGORITHMS]
    if not any(p.exists() for p in files):
        seed_records(DEMO_USERS, folder)
    elif not all(p.is_file() for p in files):
        raise RuntimeError("Database tidak lengkap. Pulihkan berkas yang hilang dari cadangan sebelum menjalankan ulang.")


class Handler(BaseHTTPRequestHandler):
    server_version = 'LogcuLocal/2'

    def log_message(self, fmt, *args):
        # Jangan cetak isi request POST yang dapat memuat password.
        print('[LOGCU]', fmt % args)

    def _send(self, status: int, data: bytes, content_type: str,
              attachment: str | None = None) -> None:
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'")
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status: int, value: dict | list) -> None:
        self._send(status, json.dumps(value, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def do_GET(self):
        path = urlsplit(self.path).path
        try:
            if path in PAGES:
                return self._send(200, (STATIC / 'index.html').read_bytes(), 'text/html; charset=utf-8')
            if path in STATIC_FILES:
                source = STATIC / path[1:]
                mime = mimetypes.guess_type(str(source))[0] or 'application/octet-stream'
                if source.suffix == '.js': mime = 'application/javascript'
                return self._send(200, source.read_bytes(), mime)
            if path == '/api/demo-accounts':
                return self._json(200, {'users':[{'username': u, 'password': p} for u,p in DEMO_USERS], 'warning':'Khusus akun contoh, bukan password pribadi.'})
            if path == '/api/download-demo':
                return self._send(200, demo_export(), 'text/plain; charset=utf-8', 'password_real.txt')
            if path == '/api/users':
                with WRITE_LOCK:
                    rows = all_records(DATABASE)
                return self._json(200, {'users': sorted(rows['sha256']), 'count': len(rows['sha256']),
                                        'algorithms': [{'id': a, 'label': LABELS[a],
                                                        'bits': ALGORITHMS[a]().digest_size * 8} for a in ALGORITHMS]})
            if path == '/api/database':
                with WRITE_LOCK:
                    rows = all_records(DATABASE)
                return self._json(200, {'files': {a: [{'username': u, 'digest': d} for u, d in records.items()] for a, records in rows.items()}})
            if path == '/api/health':
                with WRITE_LOCK:
                    audit = check_database(DATABASE)
                return self._json(200, audit)
            if path.startswith('/api/download/'):
                algorithm = path.removeprefix('/api/download/')
                if algorithm not in ALGORITHMS:
                    return self._json(404, {'error': 'File tidak tersedia.'})
                with WRITE_LOCK:
                    data = file_of(DATABASE, algorithm).read_bytes()
                return self._send(200, data, 'text/plain; charset=utf-8', f'password_{algorithm}.txt')
            if path == '/api/export-submission':
                output = io.BytesIO()
                with WRITE_LOCK:
                    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                        archive.writestr('password_real.txt', demo_export())
                        for algorithm in ALGORITHMS:
                            source = file_of(DATABASE, algorithm)
                            archive.writestr(source.name, source.read_bytes())
                return self._send(200, output.getvalue(), 'application/zip', 'LOGCU_5_FILE_PENGUMPULAN.zip')
            if path == '/api/export-all':
                output = io.BytesIO()
                with WRITE_LOCK:
                    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                        for algorithm in ALGORITHMS:
                            source = file_of(DATABASE, algorithm)
                            archive.writestr(source.name, source.read_bytes())
                return self._send(200, output.getvalue(), 'application/zip', 'LOGCU_4_FILE_DIGEST.zip')
            return self._json(404, {'error': 'Halaman tidak ditemukan.'})
        except OSError:
            return self._json(500, {'error': 'File database tidak dapat diakses.'})
        except ValueError as exc:
            return self._json(400, {'error': str(exc)})

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in {'/api/login', '/api/register', '/api/hash', '/api/change-password',
                        '/api/reset-demo', '/api/demo-test', '/api/compare'}:
            return self._json(404, {'error': 'Endpoint tidak tersedia.'})
        if self.headers.get('Origin') not in (None, f'http://{HOST}:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
            return self._json(403, {'error': 'Asal permintaan tidak diizinkan.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_REQUEST:
                return self._json(413, {'error': 'Data terlalu besar atau kosong.'})
            params = json.loads(self.rfile.read(size))
            if not isinstance(params, dict):
                raise ValueError('Format permintaan tidak valid.')
            if path == '/api/login':
                with WRITE_LOCK:
                    result = verify_login(params.get('username', ''), params.get('password', ''), params.get('algorithm', 'sha256'), DATABASE)
                return self._json(200, result)
            if path == '/api/hash':
                alg = params.get('algorithm', 'sha256')
                digest = digest_of(params.get('text', ''), alg)
                return self._json(200, {'algorithm': alg, 'digest': digest, 'bits': len(digest) * 4})
            if path == '/api/compare':
                alg = params.get('algorithm', 'sha256')
                a = digest_of(params.get('text_a', ''), alg)
                b = digest_of(params.get('text_b', ''), alg)
                return self._json(200, {'left': a, 'right': b, 'identical': a == b, 'algorithm': alg})
            if path == '/api/register':
                with WRITE_LOCK:
                    result = add_user(params.get('username', ''), params.get('password', ''), DATABASE)
                return self._json(201, result)
            if path == '/api/change-password':
                with WRITE_LOCK:
                    result = change_password(params.get('username', ''), params.get('old_password', ''), params.get('new_password', ''), DATABASE)
                return self._json(200, result)
            if path == '/api/reset-demo':
                if params.get('confirmation') != 'RESET DEMO':
                    return self._json(400, {'error': 'Konfirmasi harus bertuliskan RESET DEMO.'})
                with WRITE_LOCK:
                    seed_records(DEMO_USERS, DATABASE)
                return self._json(200, {'message': 'Database diatur ulang ke lima akun dummy awal.'})
            if path == '/api/demo-test':
                results = []
                with WRITE_LOCK:
                    for alg in ALGORITHMS:
                        for user, password in DEMO_USERS:
                            yes = verify_login(user, password, alg, DATABASE)['success']
                            no = verify_login(user, 'wrong-password', alg, DATABASE)['success']
                            results.append({'test': f'{LABELS[alg]} • {user} • benar', 'passed': bool(yes)})
                            results.append({'test': f'{LABELS[alg]} • {user} • salah', 'passed': not no})
                    audit = check_database(DATABASE)
                results.append({'test': 'Nama pengguna konsisten di empat file', 'passed': audit['consistent']})
                return self._json(200, {'passed': sum(x['passed'] for x in results), 'total': len(results), 'results': results,
                                        'note': 'Akun demo yang password-nya diganti pengguna akan tidak cocok lagi dengan password awal.'})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            return self._json(400, {'error': str(exc)})
        except OSError:
            return self._json(500, {'error': 'File database gagal dibaca atau disimpan.'})


def main() -> None:
    global PORT
    if len(sys.argv) > 1:
        PORT = int(sys.argv[1])
    prepare_database(DATABASE)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print('LOGCU DISKAL MINIMAL JAPAN — Login berbasis Hash (MD5 / SHA-1 / SHA-256 / SHA-512)')
    print(f'Buka: http://{HOST}:{PORT}/')
    print('Server hanya lokal. Tekan Ctrl+C untuk menghentikan.')
    threading.Timer(0.7, lambda: webbrowser.open(f'http://{HOST}:{PORT}/')).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
