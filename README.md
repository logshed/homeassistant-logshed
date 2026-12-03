# LogShed Home Assistant Integration

[![Validate](https://github.com/logshed/homeassistant-logshed/actions/workflows/validate.yml/badge.svg)](https://github.com/logshed/homeassistant-logshed/actions/workflows/validate.yml)
[![Test](https://github.com/logshed/homeassistant-logshed/actions/workflows/test.yml/badge.svg)](https://github.com/logshed/homeassistant-logshed/actions/workflows/test.yml)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz/)
[![Version](https://img.shields.io/github/v/release/logshed/homeassistant-logshed)](https://github.com/logshed/homeassistant-logshed/releases)

The official Home Assistant integration for **LogShed**, listed in the Home Assistant Marketplace and the [Home Assistant Community Store (HACS)](https://hacs.xyz/) (requires LogShed server v1.3.0+).

Connects your Home Assistant instance with your self-hosted [LogShed](https://github.com/logshed/logshed) server to deliver real-time ingestion telemetry, error tracking with top offending services, storage stats, automated maintenance window controls, diagnostic buttons, and smart home alert triggers.

---

## Features

- **Real-time & Historical Telemetry:** Native Long-Term Statistics (LTS) for ingestion throughput (`logs/s`), rolling error statistics (1h, 24h, and 24h per severity from emergency to warning), storage metrics, and log counts.
- **Incident & Problem Sensors:** Binary problem sensors reflecting LogShed alert rules (ideal for flashing desk lamps red or sending high-priority alerts).
- **Automated Maintenance Integration:** Native switches and service actions (`logshed.enable_maintenance`, `logshed.disable_maintenance`) for backup hooks (Home Assistant Backups, Proxmox VE backups, restic, Borg) to silence alerts during scheduled backup routines.
- **Diagnostic Controls:** Optional (deprecated, disabled by default for new installs) database compaction (`VACUUM`) and retention pruning buttons.
- **Update Notifications:** An update entity shows when a newer stable LogShed release is available.
- **Sources and Server Health:** Which configured source has been silent longest and since when, when the newest backup was made, and whether LogShed is running, upgrading its database or waiting in recovery (LogShed 1.4.0 or later for sources, backups and upgrades).
- **Diagnostics:** Download config entry diagnostics (API token and source addresses redacted) from the integration page for troubleshooting.

---

## Installation

### Method 1: Marketplace or HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=logshed&repository=homeassistant-logshed&category=integration)

The button opens LogShed in the Marketplace on Home Assistant 2026.11 and later, and in HACS on older versions. To find it yourself instead:

**Home Assistant 2026.11 and later (Marketplace):**

1. In Home Assistant, go to **Settings > Marketplace**.
2. Search for **LogShed** and open it.
3. Select **Install**.
4. Restart Home Assistant.

**Home Assistant 2026.10 and older (HACS):**

1. Ensure [HACS](https://hacs.xyz/) is installed in your Home Assistant instance.
2. In Home Assistant, open **HACS** and search for **LogShed**.
3. Open it and click **Download**.
4. Restart Home Assistant.

### Method 2: Manual Installation

1. Download the latest release from the [Releases](https://github.com/logshed/homeassistant-logshed/releases) page.
2. Copy the `custom_components/logshed/` folder into your Home Assistant `<config>/custom_components/` directory.
3. Restart Home Assistant.

---

## Requirements

- Home Assistant **2024.12.0** or later.
- LogShed server **1.3.0** or later. Longest Silent Source, Last Backup, and the upgrading and recovery states of Server Status need LogShed **1.4.0**; Quiet Sources needs LogShed **1.5.0** with a Quiet Source alert rule.

---

## Configuration

1. In Home Assistant, go to **Settings > Devices & Services**.
2. Click **Add Integration** and search for **LogShed**.
3. Enter your LogShed connection details:
   - **Host URL:** The base URL of your LogShed server (e.g. `http://192.168.1.100:8080`).
   - **API Token:** A LogShed API Bearer token starting with `ls_live_...`.
     - *Recommended:* In LogShed, go to **Settings > API & MCP Access**, click **Generate Token** and choose the **Home Assistant** preset (`system:read`, `maintenance:write`, `system:write`), or **Home Assistant (sensors only)** (`system:read`) if you do not need the maintenance switch or database buttons. Avoid Full Access (`*`): it also lets the token read your logs and grants actions added in later LogShed versions. See the [API Token Scopes Guide](https://github.com/logshed/logshed/blob/main/docs/API_SCOPES.md).
   - **Verify SSL Certificate:** Uncheck if using a self-signed HTTPS certificate in your home lab.
   - **Default Maintenance Duration (minutes):** Duration in minutes (5 to 720, default: 60) used when turning Quick Maintenance on.
4. Click **Submit**. All entities will be automatically created under a single device named after the LogShed server.

### Token Scopes

`system:read` is required. The other scopes add controls. The integration reads the token's scopes each time it loads, so after you change them in LogShed (**Edit** in the token list keeps the same token), reload the integration under **Settings > Devices & Services > LogShed > Reload**. Until then, a switch or button whose scope was removed stays in place and fails with an insufficient scope error when used. Removing `system:read` makes Home Assistant ask you to re-authenticate.

| Scope | Adds |
| :--- | :--- |
| `system:read` | All sensors, binary sensors and the update entity (required). |
| `maintenance:write` | The Quick Maintenance switch and the `logshed.enable_maintenance` and `logshed.disable_maintenance` actions. Without it the switch is not created and the actions fail with a clear error. |
| `system:write` | The deprecated Prune Database and Vacuum Database buttons (disabled by default for new installs). Without it they are not created. |

### Entity IDs

The device takes the LogShed **server name** (Settings in LogShed, default `LogShed`), and entity IDs follow it. With the default name the IDs are `sensor.logshed_*`, as used throughout this README; a server named `Homelab Logs` gives `sensor.homelab_logs_*`.

### Changing the Address

If LogShed moves to a new address, open the LogShed integration card, choose **Reconfigure** and enter the new host URL (the API token stays the same). Adding the same LogShed instance again also updates the address of the existing entry. Reconfigure and reauthentication refuse a server that is a different LogShed instance.

### Options

Click **Configure** on the LogShed integration card to adjust runtime options:
- **Metrics Polling Interval:** 10 to 300 seconds (default: 30s).
- **Default Maintenance Duration:** 5 to 720 minutes (default: 60m).

---

## Entities

### Sensors

The rolling counts are gauges (`measurement`) that rise and fall as logs age out of the window, so Home Assistant keeps their minimum, maximum and mean in long-term statistics.

| Entity ID | Name | Unit | Class | Description |
| :--- | :--- | :--- | :--- | :--- |
| `sensor.logshed_ingestion_rate` | Ingestion Rate | `logs/s` | `measurement` | Real-time log ingestion rate. |
| `sensor.logshed_error_or_worse_logs_24h` | Error or Worse Logs 24h | `logs` | `measurement` | Rolling 24-hour count of emergency, alert, critical and error (severity 0 to 3) logs combined. Includes `top_error_apps` and `top_error_hosts` attributes. |
| `sensor.logshed_error_or_worse_logs_1h` | Error or Worse Logs 1h | `logs` | `measurement` | Rolling 1-hour count of severity 0 to 3 logs combined. Includes `top_error_apps` and `top_error_hosts` attributes. |
| `sensor.logshed_emergency_logs_24h` | Emergency Logs 24h | `logs` | `measurement` | Rolling 24-hour count of emergency (severity 0) logs. |
| `sensor.logshed_alert_logs_24h` | Alert Logs 24h | `logs` | `measurement` | Rolling 24-hour count of alert (severity 1) logs. Not related to LogShed alert rules. |
| `sensor.logshed_critical_logs_24h` | Critical Logs 24h | `logs` | `measurement` | Rolling 24-hour count of critical (severity 2) logs. |
| `sensor.logshed_error_logs_24h` | Error Logs 24h | `logs` | `measurement` | Rolling 24-hour count of error (severity 3) logs only. |
| `sensor.logshed_warning_logs_24h` | Warning Logs 24h | `logs` | `measurement` | Rolling 24-hour count of warning (severity 4) logs. |
| `sensor.logshed_total_logs` | Total Logs | `logs` | `measurement` | Current count of stored logs in the database. |
| `sensor.logshed_maintenance_remaining`| Maintenance Remaining| `min` | `duration` | Time remaining in the current active maintenance window. Reported in seconds and shown in whole minutes by default; change the unit in the entity settings. |
| `sensor.logshed_longest_silent_source` | Longest Silent Source | | | The name of the configured source (a host alias or an enabled Docker host in LogShed's Settings > Sources) that has been silent longest, so its history shows which source was quietest when. A source with no log since LogShed 1.4.0 started has been silent longest of all. A host alias on a Docker host's address is left out of the ranking (LogShed counts that machine's container logs for the Docker host), but stays in `sources`. Attributes: `last_seen` (when that source last sent a log, or `null` if it has sent none), `silent_since_start` (`true` when it has sent none), `source_count` and `sources` (every source with its `name`, `kind` (`alias` for a host alias, `docker` for a Docker host), `address` and `last_seen`, the longest silent first, those with no log first of all). `sources` is not kept in the recorder. Unknown when no source is configured. Needs LogShed 1.4.0; it appears on the first poll after LogShed is upgraded. |
| `sensor.logshed_quiet_sources` | Quiet Sources | | | How many sources LogShed's Quiet Source alert rules report quiet now: sources that sent no logs for a rule's window and none since. Unlike Longest Silent Source, it uses each rule's own window, hosts and apps, and leaves out sources LogShed does not watch or was not yet able to judge (just started, a maintenance window, a source quiet since before its rule). Attributes: `names` (each quiet source as LogShed's notices name it: `nas`, `nas / plex` for an app on a host, or `plex` for an app from any host) and `sources` (each with `name`, `kind` (`alias`, `docker`, `address` or `app`), `app`, `last_seen` and `rules`, the rules reporting it; the longest silent first). `sources` is not kept in the recorder. Needs LogShed 1.5.0; it appears on the first poll after a Quiet Source rule is enabled, and reads unknown while no such rule is enabled. |

### Diagnostic Sensors

Server health sensors are in the **Diagnostic** card on the device page, so the **Sensors** card keeps the log activity sensors together. They work in automations and keep long-term statistics like any other sensor, but the auto-generated default dashboard leaves them out.

| Entity ID | Name | Unit | Class | Description |
| :--- | :--- | :--- | :--- | :--- |
| `sensor.logshed_database_size` | Database Size | `MB` | `data_size` | SQLite database file size. Reported in bytes and shown in MB by default; change the unit in the entity settings. |
| `sensor.logshed_disk_free` | Disk Free | `GB` | `data_size` | Free space on the LogShed storage mount. Reported in bytes and shown in GB by default. |
| `sensor.logshed_disk_used_percent` | Disk Used Percent | `%` | `measurement` | Storage mount disk usage percentage. |
| `sensor.logshed_queue_depth` | Queue Depth | `messages` | `measurement` | Pending messages in the in-memory ring buffer. |
| `sensor.logshed_dropped_logs` | Dropped Logs | `logs` | `total_increasing` | Logs dropped due to ring buffer overflow. |
| `sensor.logshed_filtered_logs` | Filtered Logs | `logs` | `total_increasing` | Logs discarded by active drop rules or maintenance filters. |
| `sensor.logshed_last_backup` | Last Backup | | `timestamp` | When LogShed made its newest database backup (before an upgrade, or from its web UI), with the archive's size in bytes as the `size_bytes` attribute. Unknown when there is no backup. Needs LogShed 1.4.0. |
| `sensor.logshed_server_status` | Server Status | | `enum` | `running`, `upgrading` (LogShed is upgrading its database after an update, with `stage`, `done`, `total`, `from_schema` and `target_schema` attributes), `recovery` (an upgrade stopped: open LogShed's web UI to retry it; the same attributes and `failed_at`), `error` (LogShed answers but its metrics fail, or it refuses the API token) or `unreachable`. Never unavailable. Upgrades and recovery show with LogShed 1.4.0 or later. |
| `sensor.logshed_udp_lost` | UDP Lost | `datagrams` | `total_increasing` | UDP syslog datagrams the kernel discarded because LogShed's receive buffer was full. Counts from when LogShed started and goes back to 0 when it restarts. With `network_mode: host` it covers every UDP socket on the host. Unknown when LogShed cannot read the counter (not Linux, or before the syslog listener starts). If it keeps rising, see [Sending Logs](https://github.com/logshed/logshed/blob/main/docs/SENDING_LOGS.md) on choosing UDP or TCP syslog. |

### Binary Sensors

| Entity ID | Name | Device Class | Description |
| :--- | :--- | :--- | :--- |
| `binary_sensor.logshed_alert_state` | Alert State | `problem` | **`on`** when any alert rule triggered in the sliding 15-minute window. Daily digests, on-demand AI analyses and maintenance windows do not turn it on. |
| `binary_sensor.logshed_maintenance_active` | Maintenance Active | None | **`on`** when any maintenance is active: on-demand sessions from any source (Home Assistant, the LogShed web UI, MCP clients) and scheduled windows. |
| `binary_sensor.logshed_connectivity` | Connectivity | `connectivity` | **`on`** when Home Assistant reaches LogShed, including while LogShed upgrades its database or waits in recovery; **`off`** when polling fails otherwise (it never becomes unavailable). Diagnostic entity. While LogShed upgrades, the other entities are unavailable: LogShed has no figures until it finishes. |

### Switches & Buttons

| Entity ID | Type | Description |
| :--- | :--- | :--- |
| `switch.logshed_quick_maintenance` | Switch | Quick Maintenance: starts a maintenance window with the default duration from the integration options. It is **`on`** only while that window runs; turning it off ends only that window. Windows started by `logshed.enable_maintenance`, the LogShed web UI, MCP clients or a schedule never turn it on and are never ended by it (`binary_sensor.logshed_maintenance_active` shows those). It turns off by itself when its window ends, and remembers its window across Home Assistant restarts. Needs `maintenance:write`. |
| `button.logshed_prune_database` | Button | *(Deprecated, disabled by default)* Manually triggers database retention pruning and compaction. Needs `system:write`. LogShed runs retention cleanup automatically every night. |
| `button.logshed_vacuum_database` | Button | *(Deprecated, disabled by default)* Manually executes a database `VACUUM` on `logs.db`. Needs `system:write`. LogShed 1.5.0 compacts sealed day files automatically after large partial deletes and compacts `logs.db` once when the pre-1.4.0 legacy table empties. |

Prune and vacuum run inside the request on the LogShed server, and a vacuum of a large database can take minutes. Home Assistant waits up to 10 minutes; if LogShed has not answered by then, the error says the operation may still be running on the server.

### Update

| Entity ID | Description |
| :--- | :--- |
| `update.logshed_update` | Shows the installed LogShed version and the latest stable release, with a link to its release notes. **`on`** when a newer stable release is available, using LogShed's own version comparison (a pre-release install is not reported as outdated by an older stable release). Checked once an hour, matching LogShed's cached update check. Unknown when update checks are turned off in LogShed or the last check could not reach the registry. It only reports updates: update LogShed by pulling the new container image. Diagnostic entity; LogShed servers without the version endpoint get no update entity. |

---

## Service Actions

Both actions take an optional `config_entry_id` (the **LogShed Instance** picker) to target one LogShed instance. Without it they apply to every loaded instance. They need the `maintenance:write` scope.

### `logshed.enable_maintenance`

Starts an on-demand maintenance session to silence alert rules. It returns the session it started on each instance, so an automation can later end exactly that session:

```yaml
action: logshed.enable_maintenance
data:
  duration_minutes: 60
  reason: "Nightly backup routine"
  target_app: "postgres"
response_variable: maintenance
```

`target_app` and `target_host` limit the session to that app, host or both. With LogShed 1.4.0 or later, the target's logs then count towards no alert rule and every other alert is still sent; without a target, every alert notification is held back. Existing automations that still pass `log_handling` keep working and start `silence_alerts` sessions.

Response:

```yaml
sessions:
  - config_entry_id: 01JABC...
    session_id: 3f2b9c1e-...
    until: "2026-10-20T04:00:00+00:00"
```

### `logshed.disable_maintenance`

Ends maintenance sessions. Pass a `session_id` returned by `logshed.enable_maintenance` to end only that session.

> [!WARNING]
> Without a `session_id`, every active on-demand session on the targeted instances is ended, including sessions started from the LogShed web UI, MCP clients or other automations. Scheduled windows are never ended.

```yaml
action: logshed.disable_maintenance
data:
  session_id: "{{ maintenance.sessions[0].session_id }}"
```

---

## Lovelace Card Examples

### ApexCharts Card: Ingestion Throughput

```yaml
type: custom:apexcharts-card
header:
  show: true
  title: LogShed Ingestion Throughput
  show_states: true
  colorize_states: true
graph_span: 12h
series:
  - entity: sensor.logshed_ingestion_rate
    name: Ingestion Rate
    type: line
    color: '#3b82f6'
    stroke_width: 2
    curve: smooth
    group_by:
      func: avg
      duration: 5m
```

### Native History Graph: Error Counts

```yaml
type: history-graph
title: LogShed System Health
hours_to_show: 24
entities:
  - entity: sensor.logshed_error_or_worse_logs_24h
    name: Rolling 24h Errors
  - entity: sensor.logshed_error_or_worse_logs_1h
    name: Recent 1h Errors
  - entity: sensor.logshed_queue_depth
    name: Buffer Queue Depth
```

---

## Automation Recipes

### A Source Goes Quiet

Turn a light amber while any source LogShed watches with a Quiet Source rule (LogShed 1.5.0) has gone quiet. LogShed sends its own notice too; this puts it in the room:

```yaml
alias: "LogShed: Quiet Source Light"
description: "Amber hallway light while LogShed reports a quiet source"
trigger:
  - platform: numeric_state
    entity_id: sensor.logshed_quiet_sources
    above: 0
action:
  - action: light.turn_on
    target:
      entity_id: light.hallway
    data:
      color_name: orange
  - action: notify.persistent_notification
    data:
      title: "LogShed: sources quiet"
      message: "{{ state_attr('sensor.logshed_quiet_sources', 'names') | join(', ') }}"
```

With LogShed 1.4, get a notification when a configured source has sent nothing for an hour, or nothing at all since LogShed 1.4.0 started:

```yaml
alias: "LogShed: Source Gone Quiet"
description: "Notify when a LogShed source has been silent for an hour"
trigger:
  - platform: template
    value_template: >-
      {% set seen = state_attr('sensor.logshed_longest_silent_source', 'last_seen') %}
      {{ state_attr('sensor.logshed_longest_silent_source', 'silent_since_start') == true
         or (seen is not none and now() - as_datetime(seen) > timedelta(hours=1)) }}
action:
  - action: notify.persistent_notification
    data:
      title: "LogShed source silent"
      message: >-
        {% set seen = state_attr('sensor.logshed_longest_silent_source', 'last_seen') %}
        {{ states('sensor.logshed_longest_silent_source') }} has sent no log
        {{ 'since ' ~ seen if seen else 'since LogShed 1.4.0 started' }}.
```

### Incident Warning Light

Pulse an office light red when a LogShed incident alert triggers:

```yaml
alias: "LogShed: Incident Warning Light"
description: "Turn desk lamp red when a LogShed alert triggers"
trigger:
  - platform: state
    entity_id: binary_sensor.logshed_alert_state
    to: "on"
action:
  - action: light.turn_on
    target:
      entity_id: light.office_desk_lamp
    data:
      rgb_color: [255, 0, 0]
      brightness: 255
  - action: notify.persistent_notification
    data:
      title: "LogShed Alert Firing"
      message: >-
        Rule '{{ state_attr('binary_sensor.logshed_alert_state', 'last_rule_name') }}'
        triggered at {{ state_attr('binary_sensor.logshed_alert_state', 'last_triggered_at') }}.
```

### Automated Backup Maintenance Window

Silence alerts while running scheduled backups. The automation ends only the session it started, so maintenance started by someone else keeps running. If the backup script fails, the session still ends on its own after `duration_minutes`.

```yaml
alias: "Home Lab: Nightly Backup Maintenance Window"
description: "Manage LogShed maintenance window during nightly backup job"
trigger:
  - platform: time
    at: "03:00:00"
action:
  - action: logshed.enable_maintenance
    data:
      duration_minutes: 60
      reason: "Nightly Proxmox and Home Assistant snapshot backup"
    response_variable: maintenance
  - action: script.run_nightly_backups
  - repeat:
      for_each: "{{ maintenance.sessions }}"
      sequence:
        - action: logshed.disable_maintenance
          data:
            config_entry_id: "{{ repeat.item.config_entry_id }}"
            session_id: "{{ repeat.item.session_id }}"
```

---

## Support the Project

LogShed and this integration are free and maintained in spare time. If they are useful to you, you can support them through [GitHub Sponsors](https://github.com/sponsors/BenHornerTech) or [Buy Me a Coffee](https://buymeacoffee.com/benhornertech).

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
