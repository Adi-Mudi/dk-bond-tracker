"""content_sum.py <apk> ...: one sum of everything inside, without the signature. Two files of the same content have the same one,
so a file that the Developer signed is compared with the one that GitHub built and proved."""

import hashlib
import sys
import zipfile


def content(apk):
    whole = hashlib.sha256()
    with zipfile.ZipFile(apk) as files:
        for name in sorted(one for one in files.namelist() if not one.startswith("META-INF/")):
            whole.update(f"{name} {hashlib.sha256(files.read(name)).hexdigest()}\n".encode())
    return whole.hexdigest()


if __name__ == "__main__":
    for one in sys.argv[1:]:
        print(content(one), "", one)
