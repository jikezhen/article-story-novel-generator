#!/usr/bin/env python3
"""API 服务入口"""

import uvicorn

from content_tool.api.routes import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
