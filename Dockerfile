FROM python:3.13-slim

WORKDIR /app

# Install uv (Python package manager)
RUN pip install --no-cache-dir uv

# Copy dependency files first for better layer caching
COPY pyproject.toml uv.lock README.md ./

# Create a local venv and install locked dependencies
RUN uv venv && uv sync --frozen

# Copy the application code
COPY server.py ./

# MCP stdio servers don't need a port exposed, but leaving this out is fine.
# EXPOSE 8000

# Run the MCP server (stdio)
CMD ["uv", "run", "server.py"]

