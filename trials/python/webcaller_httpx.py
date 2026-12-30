import ssl

import certifi
import httpx


def use():
    import _website

    address = _website.start()
    trusted = ssl.create_default_context(cafile=None, cadata=certifi.contents())
    with httpx.Client(verify=trusted, trust_env=False) as line:
        for _ in range(50):
            answer = line.get(address, timeout=httpx.Timeout(5, connect=2))
    return f"{answer.status_code} {len(answer.content)}"
