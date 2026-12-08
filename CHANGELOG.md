# Changelog

All notable changes to the LogShed Home Assistant integration will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-09

### Added
- Quiet Sources sensor: how many sources LogShed's Quiet Source alert rules report quiet now (sent no logs for a rule's window), with their names and each one's last-seen time and rules as attributes. It appears once LogShed reports it (1.5.0 with a Quiet Source rule enabled), without reloading the integration, and is separate from Longest Silent Source.
- Diagnostics leave out the quiet sources, whose names can be addresses.

### Changed
- Removed the **Default Maintenance Log Handling** option and the `log_handling` field from the `logshed.enable_maintenance` action UI, matching LogShed 1.5.0's deprecation of `drop_errors`. Existing automations that still pass `log_handling` and config entries with a stored `drop_errors` option keep working and start `silence_alerts` windows.
- Deprecated the **Prune Database** and **Vacuum Database** buttons and disabled them by default for new installations (existing installations keep them enabled). LogShed 1.5.0 runs nightly retention cleanup and compacts sealed day files automatically after large partial deletes.

## [1.1.0] - 2026-11-30

### Added
- Longest Silent Source sensor: the name of the configured source (host alias or enabled Docker host) that has been silent longest, so its history is a timeline of names. A source with no log since LogShed 1.4.0 started counts as silent longest; a host alias on a Docker host's address is left out of the ranking, since the Docker host stands for that machine. Attributes: when that source last sent a log (`last_seen`), whether it has sent none (`silent_since_start`), the number of sources and every source's last-seen time. Needs LogShed 1.4.0.
- Last Backup sensor (`timestamp`, diagnostic): when LogShed made its newest database backup, with its size in bytes as an attribute. Needs LogShed 1.4.0.
- Server Status sensor (diagnostic): `running`, `upgrading` (with the upgrade stage and progress), `recovery`, `error` or `unreachable`, and never unavailable. LogShed 1.4.0 reports its database upgrades and recovery mode.
- Diagnostics leave out the source addresses.
- The sensors that need LogShed 1.4.0 appear on the first poll after LogShed is upgraded, without reloading the integration.

### Changed
- Connectivity stays on while LogShed upgrades its database or waits in recovery, since LogShed still answers; the log says "LogShed is upgrading its database" instead of a connection error.
- The `logshed.enable_maintenance` action and the README say what `target_app` and `target_host` do with LogShed 1.4.0: a session with a target holds back only that target's alerts.

### Removed
- Duplicate brand images (`icon.png` and `logo.png` at the repository root and in `custom_components/logshed/`). Home Assistant uses only `custom_components/logshed/brand/`.

### Fixed
- A reverse proxy's 502, 503 or 504 while LogShed restarts is logged as "Cannot connect to LogShed: LogShed returned 502 (it may be restarting)" instead of "Unexpected error communicating with LogShed", and setting up an entry at that moment reports that LogShed cannot be reached. Other LogShed errors are logged as "LogShed error: ...", and a fault in the integration itself is logged with its traceback.

## [1.0.0] - 2026-11-09

### Added
- Initial release of the official LogShed Home Assistant custom integration. Requires Home Assistant 2024.12.0 or later and LogShed 1.3.0 or later.
- Dedicated UI config flow with Bearer token authentication (`ls_live_...`), token scope verification, and SSL verification options. Adding an instance that is already configured updates its host URL and SSL setting.
- Reconfigure flow to change the host URL and SSL verification of an entry; it refuses a server that is a different LogShed instance.
- Dynamic options flow to configure metrics polling interval (10 to 300s), default maintenance duration (5 to 720 min), and default maintenance log handling mode (`silence_alerts` or `drop_errors`).
- Reauthentication flow handling expired or rotated API tokens with automatic reload; a token for a different LogShed instance is refused.
- Scope-aware entities: token scopes are read from `/api/v1/auth/verify` each time the entry loads. The Quick Maintenance switch needs `maintenance:write` and the prune and vacuum buttons need `system:write`; without the scope they are not created, and the maintenance actions fail with a clear error.
- `LogShedDataUpdateCoordinator` polling `/api/v1/system/metrics` with automatic error propagation and offline state handling.
- The device is named after the LogShed server name, and default entity IDs follow it (`sensor.logshed_*` with the default name `LogShed`).
- 17 sensor entities for real-time and Long-Term Statistics (LTS):
  - Ingestion Rate (`logs/s`)
  - Rolling 24-hour and 1-hour Error or Worse Logs (severities 0 to 3 combined) with top offending applications (`top_error_apps`) and hosts (`top_error_hosts`)
  - Rolling 24-hour log counts per severity: Emergency, Alert, Critical, Error and Warning
  - Total Stored Logs
  - Database Size and Disk Free, reported in bytes and shown in MB and GB by default (`data_size`, so the unit can be changed)
  - Disk Used Percent (`%`)
  - In-memory Queue Depth
  - Dropped Logs & Filtered Logs
  - UDP Lost (`datagrams`): UDP syslog datagrams the kernel discarded because LogShed's receive buffer was full, unknown when LogShed cannot read the counter
  - Maintenance Remaining, reported in seconds and shown in whole minutes by default (`duration`, so the unit can be changed)
- The rolling log counts (Error or Worse Logs and the per-severity counts) use the `measurement` state class, since they rise and fall as logs leave the window.
- Server health sensors (Database Size, Disk Free, Disk Used Percent, Queue Depth, Dropped Logs, Filtered Logs and UDP Lost) are diagnostic entities, so the device page keeps the log activity sensors together.
- 3 binary sensors:
  - Alert State (sliding 15-minute problem state class)
  - Maintenance Active (any maintenance, including other sources and scheduled windows, with session attributes: `until`, `active_sessions_count`, `log_handling`)
  - Connectivity status (diagnostic; reports off, not unavailable, when LogShed cannot be reached)
- Quick Maintenance switch (`switch.logshed_quick_maintenance`) that starts a maintenance window with the default options: it is on only while that window runs and turning it off ends only that window. Windows from `logshed.enable_maintenance`, the web UI, MCP clients or schedules never turn it on. The window is kept across Home Assistant restarts.
- Diagnostic buttons for manual maintenance:
  - Prune Database (with 409 conflict and 429 rate limit cooldown handling)
  - Vacuum Database (also reports insufficient disk space)
  - Both wait up to 10 minutes for LogShed and, on timeout, say the operation may still be running on the server.
- Home Assistant service actions, registered once for the integration and targeted with an optional `config_entry_id` (all loaded instances when omitted):
  - `logshed.enable_maintenance`: Start targeted maintenance windows with custom duration, reason, target app/host filters, and log handling modes. Returns the started sessions (`config_entry_id`, `session_id`, `until`) for use with `response_variable`.
  - `logshed.disable_maintenance`: End the session given by `session_id`, or every active on-demand session when omitted.
- API errors are reported precisely: `404` as not found, `422` validation messages joined into one message, and other `4xx` responses with their status code instead of a network error.
- Update entity (`update.logshed_update`) showing the installed LogShed version and the latest stable release from `/api/v1/system/version`, with a link to the release notes. It is checked once an hour, follows LogShed's own version comparison, shows unknown when LogShed's update check is off or failed, and is not created for a server without the endpoint.
- Config entry diagnostics with the API token redacted.
- Local brand proxy assets (`brand/icon.png`, `brand/logo.png`) complying with Home Assistant 2026.3+ specifications.
- Full English translations (`strings.json`, `translations/en.json`).
- Unit and integration test suite with 100% pass rate.
