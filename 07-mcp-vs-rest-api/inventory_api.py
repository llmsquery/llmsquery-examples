"""A tiny REST API built with the standard library only: GET /products/<sku>."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PRODUCTS = {
    "KB-101": {"sku": "KB-101", "name": "Mechanical keyboard", "price_usd": 89.0, "stock": 14},
    "MS-202": {"sku": "MS-202", "name": "Wireless mouse", "price_usd": 29.5, "stock": 0},
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts = self.path.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "products" and parts[1] in PRODUCTS:
            status, body = 200, PRODUCTS[parts[1]]
        else:
            status, body = 404, {"error": "not found"}
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
