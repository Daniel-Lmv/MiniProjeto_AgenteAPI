import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def chamar_mcp(pasta, ferramenta, argumentos=None):

    async def executar():

        params = StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).with_name("mcp_files.py")), str(pasta)],
        )

        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(ferramenta, argumentos or {})
                return "\n".join(c.text for c in result.content if hasattr(c, "text"))

    return asyncio.run(executar())
