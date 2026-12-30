import falcon
from wsgiref.simple_server import WSGIRequestHandler, make_server


class Bonds:
    def on_post(self, request, response, isin):
        response.media = {"isin": isin, "key": request.get_header("X-Key"), "size": len(request.bounded_stream.read())}


app = falcon.App()
app.add_route("/bonds/{isin}", Bonds())


class Quiet(WSGIRequestHandler):
    def log_message(self, *_):
        pass


def use():
    import _serving

    server = make_server("127.0.0.1", 0, app, handler_class=Quiet)
    return _serving.run(lambda _: (server.server_port, server.serve_forever), path="/bonds/INE000X07011")
