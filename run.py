"""Application entry point.

Run with:

    python run.py

or with the Flask CLI:

    flask --app run.py run

The background monitoring service starts automatically when the
application is created (unless MONITORING_ENABLED=false).
"""

from app import create_app

app = create_app()


if __name__ == "__main__":
    # use_reloader=False prevents the Flask reloader from spawning a second
    # process (and therefore a duplicate monitoring thread) when debugging.
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
        use_reloader=False,
    )
