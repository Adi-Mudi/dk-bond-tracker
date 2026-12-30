from flask import Flask, request
from wsgiref.simple_server import WSGIRequestHandler, make_server

app = Flask("trial", static_folder=None)


@app.post("/bonds/<isin>")
def bonds(isin):
    return {"isin": isin, "key": request.headers.get("X-Key"), "size": len(request.get_data())}


class Quiet(WSGIRequestHandler):
    def log_message(self, *_):
        pass


def use():
    import _serving

    server = make_server("127.0.0.1", 0, app, handler_class=Quiet)
    return _serving.run(lambda _: (server.server_port, server.serve_forever), path="/bonds/INE000X07011")
