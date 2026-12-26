"""MCPB entry point: serves the bundled package over stdio."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from oscmcp.server import server

# mcpb/verify_pack.py loads this file under another name to check its imports
if __name__ == "__main__":
    server.run(transport="stdio")
