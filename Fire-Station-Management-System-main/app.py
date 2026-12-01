"""Flask application entrypoint for FSMS Dispatcher Console (US1) and Roster Module (US2)."""

from __future__ import annotations

from flask import Flask, render_template

from routes.incidents import incidents_bp
from routes.roster import roster_bp


def create_app() -> Flask:
    """Create and configure the Flask application with US1 and US2 blueprints."""
    application = Flask(__name__)
    application.register_blueprint(incidents_bp)
    application.register_blueprint(roster_bp)

    @application.get("/")
    def index():
        return render_template("dispatch.html")

    @application.get("/dispatch")
    def dispatch_console():
        return render_template("dispatch.html")

    @application.route('/chief/dashboard/roster')
    def fire_chief_roster():
        return render_template('roster.html')

    return application


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
