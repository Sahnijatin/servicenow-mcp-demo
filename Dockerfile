FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir --no-deps https://github.com/osomai/servicenow-mcp/archive/06250607bdfc814f9bb56551bba16c3a7fb5a8c9.zip
COPY server.py tool_packages.yaml ./
ENV TOOL_PACKAGE_CONFIG_PATH=/app/tool_packages.yaml MCP_TOOL_PACKAGE=get_update
USER nobody
EXPOSE 9005
CMD ["python", "server.py"]
