"""Minimal Flask shell for FSMS Dispatcher Console (US1) and Roster Module (US2)."""

from flask import Flask, render_template
from routes.roster import roster_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(roster_bp)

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
