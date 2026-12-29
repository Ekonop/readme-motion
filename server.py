"""readme-motion MCP server entry point (stdio).

    python server.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from readme_motion.mcp_server import main

if __name__ == "__main__":
    main()
