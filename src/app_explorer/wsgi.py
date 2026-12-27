"""Starts the app by itself, and gives it to Gunicorn."""

from .app import app

def main():
    """Runs the server of Flask, for development."""
    app.run()

if __name__ == '__main__':
    main()
