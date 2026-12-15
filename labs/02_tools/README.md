# Module 2 · Tools & Function Calling

> **Goal:** Give your agent "hands" so it can call Python functions, use remote MCP servers, and pause for human approval on risky actions.
> **Time:** ~20 minutes

## Key Idea: The Tool Loop

When you attach `@tool` functions, `agent.run()` automatically loops:
1. Sends your question + tool descriptions to the model.
2. If the model decides to call a tool, Agent Framework runs your Python function and sends the result back.
3. Repeats until the model has enough facts to write the final answer.

## Scripts to Run

### 1. Single Tool (`get_weather`)
```bash
python labs/02_tools/01_single_tool.py
```

### 2. Multiple Tools in One Turn (`get_weather` + `convert_currency`)
```bash
python labs/02_tools/02_multiple_tools.py
```
**What to notice:** One question ("weather in Tokyo and $100 in yen") causes the agent to call **both** tools before answering.

### 3. Tools You Didn't Write: Live MCP Server (Microsoft Learn)
```bash
python labs/02_tools/03_mcp_server.py
```
**What to notice:** `MCPStreamableHTTPTool` discovers remote tools dynamically over HTTPS and cites official documentation URLs.

### 4. Human-in-the-Loop Tool Approval (`approval_mode="always_require"`)
```bash
python labs/02_tools/04_tool_approval.py            # auto-approves the pause
python labs/02_tools/04_tool_approval.py --deny     # rejects the transfer
python labs/02_tools/04_tool_approval.py --ask      # prompts YOU (y/n) in the terminal!
```
> **Reasoning-model fix included:** Strict models like GPT-6 will ask for confirmation *in prose* instead of calling the tool if the docstring says "requires approval." Our instructions tell the model to invoke `transfer_funds` directly because the runtime handles human approval.

## Try It Yourself
1. Add a new currency (e.g., `"CAD": 1.38`) in `02_multiple_tools.py` and ask for `$50` in Canadian dollars.
2. Run `04_tool_approval.py --ask` and type `n` to watch how the agent responds when a human denies a tool call.

---
Next → **[Module 3 · Context Engineering](../03_context_engineering/README.md)**
