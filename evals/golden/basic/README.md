# Golden eval repo

Planted vulnerabilities for testing sideeye scanners.

**Rules:**
- Do not fix. Do not deploy.
- Findings are planted on purpose; eval harness measures precision/recall.

**Expected:**
- eval, exec, subprocess shell=True, yaml.load, pickle.loads, hardcoded secret, loose pins, agent prompt injection, agent shell tool.
