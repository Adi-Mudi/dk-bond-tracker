from waitress.server import create_server


def serve(app):
    server = create_server(app, host="127.0.0.1", port=0, threads=4, ident=None)
    return server.effective_port, server.run


def use():
    import _serving

    return _serving.run(serve)
