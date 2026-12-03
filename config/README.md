# Sanitized current Hermes configuration

[config.sanitized.yaml](config.sanitized.yaml) is the owner's supplied configuration snapshot, reviewed for credentials and personal paths. No nonempty credentials or personal paths were found. Settings are preserved, with documentation comments added. It is current configuration evidence, not a log of the settings effective in every historical run.

| Setting | Supplied value | Interpretation |
|---|---|---|
| Model | `qwen3.5:4b` | Current default; Case 1 may have used 2B by owner recollection |
| Provider | `ollama-launch` | Local Ollama endpoint at `http://127.0.0.1:11434/v1` |
| API mode | `chat_completions` | Configured mode |
| Requested Ollama context | `65536` | `model.ollama_num_ctx` |
| Provider context metadata | `32768` | Both provider-level and model-level entries |
| Compression context | `65536` | Supplied auxiliary entry; recognition/effective value not independently verified |
| Reasoning effort | `medium` | Separate from generation temperature |
| Temperature | No explicit entry | Effective default and historical nonzero temperature unverified |
| Quantization | No entry | Obtain installed model metadata; do not infer from tag alone |
| Terminal backend | `local` | Container-related fields do not establish container isolation |
| Toolsets | `hermes-cli`, `web` | Broad configured toolsets; individual historical permissions unverified |
| Interactive hard stop | `false` | `tool_loop_guardrails.hard_stop_enabled`; non-interactive hard stop is separately true |
| Warnings | `true` | Warnings are not a verified restrictive permission boundary |

The 65536/32768 context discrepancy remains unresolved. Configured context length is not generation temperature. `_config_version: 53` is a configuration schema value, not the Hermes application version.

The later normal/edge traces verify loading revised local skill instructions. The repository's bundled skill remains the evaluated baseline; follow-up instruction snapshots appear in the redacted traces. No undocumented replacement of the baseline or successful runtime permission restriction is claimed.

For remaining current model metadata, run `ollama show qwen3.5:4b` locally and record its parameter count and quantization. A current command cannot prove the settings used in past runs. No new model runs were performed while reviewing this snapshot.

