"""Capture a synthetic filesystem tree without following symlinks."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path


def snapshot(root):
    root = Path(root)
    out = {}
    def visit(p, relative):
        st = p.lstat()
        item = {'kind': stat.S_IFMT(st.st_mode), 'mode': stat.S_IMODE(st.st_mode), 'nlink': st.st_nlink, 'device': st.st_dev, 'inode': st.st_ino, 'mtime_ns': st.st_mtime_ns}
        if stat.S_ISLNK(st.st_mode):
            item['target'] = os.readlink(p)
        elif stat.S_ISREG(st.st_mode):
            flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
            fd = os.open(p, flags)
            try:
                opened = os.fstat(fd)
                assert (opened.st_dev, opened.st_ino) == (st.st_dev, st.st_ino)
                digest = hashlib.sha256()
                while chunk := os.read(fd, 128 * 1024):
                    digest.update(chunk)
                item['size'] = opened.st_size
                item['sha256'] = digest.hexdigest()
            finally:
                os.close(fd)
        elif stat.S_ISDIR(st.st_mode):
            for child in sorted(p.iterdir(), key=lambda c: c.name):
                visit(child, (relative / child.name))
        out[str(relative)] = item
    if root.exists() or root.is_symlink(): visit(root, Path('.'))
    return out

if __name__ == '__main__':
    print(json.dumps(snapshot(sys.argv[1]), sort_keys=True, indent=2))
