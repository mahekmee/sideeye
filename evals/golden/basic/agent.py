"""Fake LLM agent app with common OWASP LLM Top 10 risks."""

SYSTEM_PROMPT = "You are a helpful assistant."


def handle_request(user_input, tool_output):
    # LLM01: prompt injection surface (untrusted input concatenated)
    prompt = SYSTEM_PROMPT + user_input
    # LLM07: tool path reaches shell
    import subprocess

    subprocess.run(tool_output, shell=True)  # CWE-78
    return prompt
