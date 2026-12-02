# Actual configuration evidence still needed

No actual Hermes configuration was supplied with the exports. Do not submit a
sample configuration as proof of the runtime settings. Add a sanitized copy of
the actual configuration used, removing API keys, tokens and passwords.

The troubleshooting conversation recorded model.ollama_num_ctx=65536 and
auxiliary.compression.context_length=65536 being set. These are context-window
settings, not generation temperature or proof of every run's effective settings.

Verify the model tag, parameter count, quantization, generation temperature,
Hermes version, Ollama version and approval/tool configuration. The exports
contain no model or temperature metadata. Do not infer the required nonzero
temperature from the fact that responses varied.
