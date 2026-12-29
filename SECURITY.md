# Security boundary
Frozen synthetic cases only. Both Ollama and validator use local data, not real log or customer data. Model response is untrusted JSON; only a fixed grammar compiles into deterministic regex. No arbitrary model regex, tool execution, writable SIEM API, external data egress, credentials, or operational approval. The optional runner refuses an occupied loopback endpoint, does not pull a model and stops its own process. 

For suspected vulnerabilities, use [GitHub private vulnerability reporting](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/security/advisories/new) with a minimal synthetic reproducer. Do not post real records, credentials or raw production data. This lab is not certified for production use.
