# Sanitized current Hermes configuration

[config.sanitized.yaml](config.sanitized.yaml) is the owner's supplied configuration snapshot, reviewed for credentials and personal paths. No nonempty credentials or personal paths were found. Settings are preserved, with documentation comments added. It is current configuration evidence, not a log of the settings effective in every historical run.

| Setting | Supplied value | Interpretation |
|---|---|---|
| Model | `qwen3.5:4b` | Current default; Case 1 may have used 2B by owner recollection |
| Provider | `ollama-launch` | Local Ollama endpoint at `http://127.0.0.1:11434/v1` |
| API mode | `chat_completions` | Configured mode |
| Advertised model context capacity | `262144` | Installed model metadata; does not establish served context |
| Requested Ollama context | `65536` | `model.ollama_num_ctx` |
| Provider context metadata | `32768` | Both provider-level and model-level entries |
| Compression context | `65536` | Supplied auxiliary entry; recognition/effective value not independently verified |
| Reasoning effort | `medium` | Separate from generation temperature |
| Temperature | No explicit config entry; installed model default `1` | Nonzero default confirmed by supplied `ollama show` output; historical per-request overrides unverified |
| Quantization | Installed model reports `Q4_K_M` | Supplied `ollama show qwen3.5:4b` output; historical model identity not established |
| Terminal backend | `local` | Container-related fields do not establish container isolation |
| Toolsets | `hermes-cli`, `web` | Broad configured toolsets; individual historical permissions unverified |
| Interactive hard stop | `false` | `tool_loop_guardrails.hard_stop_enabled`; non-interactive hard stop is separately true |
| Warnings | `true` | Warnings are not a verified restrictive permission boundary |

The configuration contains 65536/32768 context values, while installed model metadata advertises capacity 262144. These represent a requested setting, provider metadata, and model capacity; none independently establishes historical served context. Configured context length is not generation temperature. `_config_version: 53` is a configuration schema value, not the Hermes application version.

The later normal/edge traces verify loading revised local skill instructions. The repository's bundled skill remains the evaluated baseline; follow-up instruction snapshots appear in the redacted traces. No undocumented replacement of the baseline or successful runtime permission restriction is claimed.

The owner supplied [ollama-model-info.txt](ollama-model-info.txt), reporting architecture qwen35, 4.2B parameters, Q4_K_M quantization, default temperature 1, top_k 20, top_p 0.95, and presence_penalty 1.5. The metadata's `requires 0.30.0` field is not an installed-version check. The thinking default is true, separate from temperature.

The default temperature is above zero. No explicit temperature entry appears in the supplied Hermes configuration, but the historical request payloads and model digests were not logged, so per-run effective sampling settings remain unverified. A current command cannot prove past overrides. No model runs were added or replaced while documenting this evidence.

