"""Bangun ulang 4 file digest dari lima akun DUMMY, bukan password pribadi."""
from pathlib import Path
from hash_core import DEMO_USERS, seed_records
if __name__ == '__main__':
    folder = Path(__file__).resolve().parent / 'database'
    seed_records(DEMO_USERS, folder)
    print('Dibuat ulang:', ', '.join(str(p.name) for p in folder.glob('password_*.txt')))
