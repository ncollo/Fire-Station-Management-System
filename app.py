"""Minimal Flask shell for Audry's US1 Dispatcher Console.

The incident API is intentionally not implemented here. It remains owned by the
US1 backend developer and is consumed by the browser at /api/incidents.
"""

from flask import Flask, render_template


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("dispatch.html")

    @app.get("/dispatch")
    def dispatch_console():
        return render_template("dispatch.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
