"""Simple HTTP server to serve validation reports"""
import http.server
import socketserver
import os
from pathlib import Path

# Port for the web server
PORT = 8888

# Directory containing validation reports
REPORTS_DIR = Path(__file__).resolve().parents[1] / "data" / "validation-reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

class ReportHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(REPORTS_DIR), **kwargs)
    
    def end_headers(self):
        # Allow CORS
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

if __name__ == "__main__":
    os.chdir(REPORTS_DIR)
    with socketserver.TCPServer(("", PORT), ReportHandler) as httpd:
        print(f"Serving validation reports at http://localhost:{PORT}")
        print(f"Reports directory: {REPORTS_DIR}")
        print("Press Ctrl+C to stop")
        httpd.serve_forever()
