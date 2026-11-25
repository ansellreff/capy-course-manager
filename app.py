"""Entry point. Vercel's Flask preset finds `app` here; start.bat runs it locally on 127.0.0.1 only."""
from capy import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055, debug=True)
