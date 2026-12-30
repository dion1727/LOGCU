"""Inti latihan LOGCU DISKAL: penyimpanan digest, bukan password asli.

Semua algoritma di sini untuk DEMONSTRASI DOSEN. MD5, SHA-1 dan SHA-2
langsung tanpa salt bukan penyimpanan kata sandi yang aman untuk produksi.
"""
from __future__ import annotations
import hashlib
import hmac
import os
import re
import tempfile
from pathlib import Path

ALGORITHMS = {
    'md5': hashlib.md5,
    'sha1': hashlib.sha1,
    'sha256': hashlib.sha256,
    'sha512': hashlib.sha512,
}
LABELS = {'md5': 'MD5', 'sha1': 'SHA-1', 'sha256': 'SHA-256', 'sha512': 'SHA-512'}
USERNAME_RE = re.compile(r'^[a-zA-Z0-9_.-]{3,32}$')
DEMO_USERS = [
    ('sakura', 'Sakura#2026'),
    ('akira', 'Akira@123'),
    ('yuki', 'Yuki!456'),
    ('ren', 'Ren$7890'),
    ('haru', 'Haru#2048'),
]


def digest_of(password: str, algorithm: str) -> str:
    if algorithm not in ALGORITHMS:
        raise ValueError('Algoritma tidak dikenal. Pilih MD5, SHA-1, SHA-256 atau SHA-512.')
    if not isinstance(password, str) or not 1 <= len(password) <= 1024:
        raise ValueError('Isi password atau teks sepanjang 1 sampai 1024 karakter.')
    return ALGORITHMS[algorithm](password.encode('utf-8')).hexdigest()


def parse_records(data: str, algorithm: str | None = None) -> dict[str, str]:
    records: dict[str, str] = {}
    for number, line in enumerate(data.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if ':' not in line:
            raise ValueError(f'Baris {number} tidak memiliki tanda titik dua (:).')
        user, value = line.split(':', 1)
        if not USERNAME_RE.fullmatch(user) or not re.fullmatch('[a-f0-9]+', value):
            raise ValueError(f'Format username/digest tidak valid pada baris {number}.')
        if algorithm and len(value) != ALGORITHMS[algorithm]().digest_size * 2:
            raise ValueError(f'Panjang digest pada baris {number} salah untuk {LABELS[algorithm]}.')
        if user in records:
            raise ValueError(f'Username ganda pada baris {number}.')
        records[user] = value
    return records


def file_of(folder: Path, algorithm: str) -> Path:
    if algorithm not in ALGORITHMS:
        raise ValueError('Algoritma tidak valid.')
    return folder / f'password_{algorithm}.txt'


def read_records(folder: Path, algorithm: str) -> dict[str, str]:
    return parse_records(file_of(folder, algorithm).read_text(encoding='utf-8'), algorithm)


def all_records(folder: Path) -> dict[str, dict[str, str]]:
    return {algorithm: read_records(folder, algorithm) for algorithm in ALGORITHMS}


def verify_login(username: str, password: str, algorithm: str, folder: Path) -> dict:
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise ValueError('Username harus 3–32 karakter, hanya huruf, angka, titik, _ atau -.')
    calculated = digest_of(password, algorithm)
    saved = read_records(folder, algorithm).get(username)
    matched = hmac.compare_digest(calculated, saved if saved is not None else '0' * len(calculated))
    valid = saved is not None and matched
    return {
        'success': valid, 'username': username, 'algorithm': algorithm,
        'calculated': calculated, 'stored': saved,
        'message': 'Digest cocok. Login demo berhasil.' if valid else 'Digest tidak cocok atau username belum terdaftar.',
    }


def _rewrite_records(folder: Path, snapshots: dict[str, dict[str, str]]) -> None:
    """Menulis setiap file dengan os.replace, sehingga satu file tidak setengah tertulis."""
    folder.mkdir(parents=True, exist_ok=True)
    staged: list[tuple[Path, Path]] = []
    try:
        for algorithm, records in snapshots.items():
            target = file_of(folder, algorithm)
            content = ''.join(f'{name}:{value}\n' for name, value in records.items())
            fd, name = tempfile.mkstemp(dir=str(folder), prefix=f'.{algorithm}-', suffix='.tmp')
            tmp = Path(name)
            staged.append((tmp, target))
            with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as out:
                out.write(content)
        for tmp, target in staged:
            os.replace(tmp, target)
    finally:
        for tmp, _ in staged:
            tmp.unlink(missing_ok=True)


def add_user(username: str, password: str, folder: Path) -> dict:
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise ValueError('Username harus 3–32 karakter; huruf, angka, titik, _ atau -.')
    if not isinstance(password, str) or not 6 <= len(password) <= 1024:
        raise ValueError('Password baru harus 6–1024 karakter.')
    snapshots = all_records(folder)
    for rows in snapshots.values():
        if username in rows:
            raise ValueError('Username sudah terdaftar. Gunakan nama lain.')
    for algorithm, rows in snapshots.items():
        rows[username] = digest_of(password, algorithm)
    _rewrite_records(folder, snapshots)
    return {'username': username, 'message': 'Akun dibuat. Keempat file hanya menyimpan username:digest.'}


def change_password(username: str, old_password: str, new_password: str, folder: Path) -> dict:
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise ValueError('Username tidak valid.')
    if not isinstance(new_password, str) or not 6 <= len(new_password) <= 1024:
        raise ValueError('Password baru harus 6–1024 karakter.')
    snapshots = all_records(folder)
    # Memeriksa semua file untuk mendeteksi database yang tidak konsisten.
    for algorithm, rows in snapshots.items():
        expected = digest_of(old_password, algorithm)
        if not hmac.compare_digest(rows.get(username, '0' * len(expected)), expected):
            raise ValueError('Password lama tidak cocok atau data akun tidak konsisten.')
    for algorithm, rows in snapshots.items():
        rows[username] = digest_of(new_password, algorithm)
    _rewrite_records(folder, snapshots)
    return {'message': 'Password diganti. Semua digest berhasil diperbarui.'}


def seed_records(users: list[tuple[str, str]], folder: Path) -> None:
    snapshots = {alg: {user: digest_of(password, alg) for user, password in users} for alg in ALGORITHMS}
    _rewrite_records(folder, snapshots)


def check_database(folder: Path) -> dict:
    rows = all_records(folder)
    keys = [set(item) for item in rows.values()]
    consistent = all(s == keys[0] for s in keys[1:])
    return {'consistent': consistent, 'counts': {alg: len(v) for alg, v in rows.items()}, 'total_users': len(keys[0])}
