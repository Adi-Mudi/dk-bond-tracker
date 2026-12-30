import requests


def use():
    import _website

    address = _website.start()
    with requests.Session() as line:
        line.trust_env = False
        for _ in range(50):
            answer = line.get(address, timeout=(2, 5))
    return f"{answer.status_code} {len(answer.content)}"
