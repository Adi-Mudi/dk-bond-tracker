import asyncio
from concurrent.futures import ThreadPoolExecutor

from tornado.httpserver import HTTPServer
from tornado.netutil import bind_sockets
from tornado.wsgi import WSGIContainer


def serve(app):
    sockets = bind_sockets(0, address="127.0.0.1")

    async def main():
        HTTPServer(WSGIContainer(app, executor=ThreadPoolExecutor(4))).add_sockets(sockets)
        await asyncio.Event().wait()

    return sockets[0].getsockname()[1], lambda: asyncio.run(main())


def use():
    import _serving

    return _serving.run(serve)
