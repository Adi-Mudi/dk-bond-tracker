#!/usr/bin/env python3
"""Versioned restore check — F-VER-02. Usage:
  python3 restore_check.py <backup.db> <target.db>
Exit 0 if integrity + table count + optional row checks pass.
"""
import sqlite3, sys, shutil, os

def main(backup, target):
    if not os.path.exists(backup):
        print('missing backup', backup); return 1
    shutil.copy(backup, target)
    c = sqlite3.connect(target)
    integ = c.execute('PRAGMA integrity_check').fetchone()[0]
    tables = c.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    fk = c.execute('PRAGMA foreign_key_check').fetchall()
    c.close()
    print(f'integrity={integ} tables={tables} fk_violations={len(fk)}')
    if integ != 'ok' or tables < 8 or fk:
        return 1
    print('RESTORE_CHECK PASS')
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
