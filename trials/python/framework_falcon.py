import falcon


class Bonds:
    def on_post(self, request, response, isin):
        response.media = {"isin": isin, "key": request.get_header("X-Key"), "size": len(request.bounded_stream.read())}


app = falcon.App()
app.add_route("/bonds/{isin}", Bonds())


def use():
    import _on_tornado
    import _serving

    return _serving.run(_on_tornado.serve, app, "/bonds/INE000X07011")
