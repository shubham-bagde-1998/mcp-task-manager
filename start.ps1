Start-Process powershell -ArgumentList "-NoExit", "-Command", "uv run python .\src\mcp_server\server.py"
Start-Sleep -Seconds 5
uv run streamlit run .\src\mcp_server\app.py