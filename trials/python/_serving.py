import http.client
import json
import threading


def app(environ, start_response):
    body = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0))
    said = json.dumps({"key": environ.get("HTTP_X_KEY"), "size": len(body)}).encode()
    start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(said)))])
    return [said]


def ask(port, times=200, path="/bonds"):
    line = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    for _ in range(times):
        line.request("POST", path, body=b"n" * 2000, headers={"X-Key": "k", "Content-Type": "application/json"})
        answer = line.getresponse()
        said = answer.read()
        assert answer.status == 200, answer.status
    return said.decode()


def run(serve, given=app, path="/bonds"):
    port, forever = serve(given)
    threading.Thread(target=forever, daemon=True).start()
    return ask(port, path=path)
