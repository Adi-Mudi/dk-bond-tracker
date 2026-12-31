from flask import Flask, request

app = Flask("trial", static_folder=None)


@app.post("/bonds/<isin>")
def bonds(isin):
    return {"isin": isin, "key": request.headers.get("X-Key"), "size": len(request.get_data())}


def use():
    import _on_tornado
    import _serving

    return _serving.run(_on_tornado.serve, app, "/bonds/INE000X07011")
