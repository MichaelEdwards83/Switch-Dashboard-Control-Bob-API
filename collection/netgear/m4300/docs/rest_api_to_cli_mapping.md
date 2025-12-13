# REST API to CLI Command Mapping

This document maps Netgear M4300 REST API endpoints to their equivalent CLI commands, providing a reference for administrators familiar with CLI who are transitioning to API-based automation.

## Reference Sources

This mapping prioritizes the following reference files (when available):
1. `command_ref.jsonl` - Primary source for syntax and command summaries
2. `M4300_CLI_EN_chunks.jsonl` - Secondary source for detailed command information
3. `M4300_CLI_EN.txt` or `M4300_Switch_CLI_Exercise.md` - Full context documentation

## Authentication

### REST API: POST /login
**Request Body:**
```json
{
  "login": {
    "username": "admin",
    "password": "password"
  }
}
```
**CLI Equivalent:**
```bash
# No direct equivalent - authentication is implicit in CLI session
# CLI login is handled by SSH/telnet session establishment
```

**Notes:** REST API uses bearer token authentication for subsequent requests.

## Device Information

### REST API: GET /device_info
**Response:** Device hardware info, serial number, firmware version, etc.

**CLI Equivalent:**
```bash
show system
show hardware
show version
```

### REST API: GET /device_name
**Response:** Current device hostname/display name

**CLI Equivalent:**
```bash
show hostname
# or
show system | include name
```

### REST API: POST /device_name
**Request Body:**
```json
{
  "deviceName": {
    "name": "Switch01"
  }
}
```

**CLI Equivalent:**
```bash
hostname Switch01
```

### REST API: POST /device_reboot
**Request Body:**
```json
{
  "deviceReboot": {
    "afterSecs": 10
  }
}
```

**CLI Equivalent:**
```bash
reload
# or
reload in 00:00:10
```

## VLAN Management

### REST API: GET /swcfg_vlan?vlanid={id}
**Response:** VLAN configuration details

**CLI Equivalent:**
```bash
show vlan id {id}
```

### REST API: POST /swcfg_vlan?vlanid={id}
**Request Body:**
```json
{
  "switchConfigVlan": {
    "vlanId": 100,
    "name": "DataVLAN",
    "voiceVlanState": false
  }
}
```

**CLI Equivalent:**
```bash
vlan database
vlan 100 name DataVLAN
exit
```

### REST API: DELETE /swcfg_vlan?vlanid={id}
**CLI Equivalent:**
```bash
vlan database
no vlan 100
exit
```

### REST API: GET /swcfg_vlan_membership?vlanid={id}
**Response:** Port membership for VLAN

**CLI Equivalent:**
```bash
show vlan membership vlan {id}
```

### REST API: POST /swcfg_vlan_membership
**Request Body:**
```json
{
  "vlanMembership": {
    "vlanid": 100,
    "portMembers": [
      {"port": 1, "tagged": false},
      {"port": 2, "tagged": true}
    ]
  }
}
```

**CLI Equivalent:**
```bash
vlan database
vlan 100
vlan participation include 1,2
vlan tagging 2
exit
```

## Port Configuration

### REST API: GET /swcfg_port?portid={id}
**Response:** Port configuration (speed, duplex, VLAN, etc.)

**CLI Equivalent:**
```bash
show interfaces configuration ethernet 1/{id}
show interfaces status ethernet 1/{id}
```

### REST API: POST /swcfg_port?portid={id}
**Request Body:**
```json
{
  "switchPortConfig": {
    "ID": 1,
    "description": "Uplink Port",
    "portSpeed": 4,  // 4 = 10G
    "adminMode": true
  }
}
```

**CLI Equivalent:**
```bash
interface ethernet 1/{id}
description Uplink Port
speed 10000
no shutdown
exit
```

## STP (Spanning Tree Protocol)

### REST API: GET /stp
**Response:** STP global configuration

**CLI Equivalent:**
```bash
show spanning-tree
```

### REST API: POST /stp
**Request Body:**
```json
{
  "spanningTree": {
    "status": true,
    "rootBridgePriority": 4096
  }
}
```

**CLI Equivalent:**
```bash
spanning-tree
spanning-tree priority 4096
```

## QoS Configuration

### REST API: GET /costrust?interface=ALL
**Response:** CoS trust mode per interface

**CLI Equivalent:**
```bash
show classofservice trust
```

### REST API: POST /costrust?interface=ALL
**Request Body:**
```json
{
  "costrust": {
    "mode": "ip-dscp"
  }
}
```

**CLI Equivalent:**
```bash
classofservice trust ip-dscp
```

## Configuration Management

### REST API: POST /config_copy?directive=rtos
**Purpose:** Copy running config to startup config

**CLI Equivalent:**
```bash
copy running-config startup-config
```

### REST API: GET /config_file_compare?directive=rtos
**Response:** Differences between running and startup config

**CLI Equivalent:**
```bash
show running-config differences
# or
show archive config differences
```

## Diagnostics

### REST API: POST /ping_test_start
**Request Body:**
```json
{
  "pingTest": {
    "host": "8.8.8.8",
    "count": 5
  }
}
```

**CLI Equivalent:**
```bash
ping 8.8.8.8 count 5
```

### REST API: POST /traceroute_start
**Request Body:**
```json
{
  "tracerouteStart": {
    "host": "www.google.com"
  }
}
```

**CLI Equivalent:**
```bash
traceroute www.google.com
```

## Spec Ambiguities and Notes

### Truncated Paths in OpenAPI YAML
The OpenAPI specification file (`m4300_configagent_2_0_0_59.yaml`) contains some truncated endpoint paths. Cross-reference with CLI documentation for complete command syntax.

### Schema Ambiguities
- `lldp_remote_devices`: LLDP neighbor information - CLI: `show lldp neighbors`
- `device_info.temperatureSensors`: Sensor details - CLI: `show system temperature`
- `swcfg_poe`: PoE configuration - CLI: `show power-over-ethernet`

### Parameter Mapping Issues
Some REST API parameters don't have direct CLI equivalents and may require multiple CLI commands to achieve the same configuration.

## Troubleshooting

### API vs CLI Differences
- REST API uses JSON payloads vs CLI command syntax
- Some advanced features only available via CLI
- CLI provides more granular control in some areas

### Error Mapping
- REST 500 errors often indicate CLI-only features
- Check switch model/firmware compatibility
- Use CLI as fallback for unsupported API features
