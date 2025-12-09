# Netgear M4300 Ansible Collection - Examples

This directory contains practical examples demonstrating how to use the Netgear M4300 Ansible collection for common network switch management tasks.

## Available Examples

### 1. Basic Switch Setup (`basic_setup.yml`)
**Purpose**: Initial configuration of a new M4300 switch
**Features**:
- Set device hostname and location
- Configure console terminal settings
- Create management VLAN
- Save configuration to startup config

**Usage**:
```bash
ansible-playbook -i inventory.ini examples/basic_setup.yml
```

### 2. VLAN Management (`vlan_management.yml`)
**Purpose**: Comprehensive VLAN configuration and port assignments
**Features**:
- Create multiple VLANs (Management, Data, Voice, Guest)
- Configure VLAN properties (IGMP snooping, voice VLAN)
- Set up port membership (tagged/untagged)
- Configure trunk ports for multiple VLANs

**Usage**:
```bash
ansible-playbook -i inventory.ini examples/vlan_management.yml
```

### 3. Switch Monitoring (`switch_monitoring.yml`)
**Purpose**: Health monitoring and status reporting
**Features**:
- Gather comprehensive system facts
- Analyze CPU, memory, and temperature
- Check fan and PoE status
- Report LLDP neighbors
- Generate health alerts

**Usage**:
```bash
ansible-playbook -i inventory.ini examples/switch_monitoring.yml
```

## Prerequisites

Before running these examples:

1. **Install the collection**:
   ```bash
   ansible-galaxy collection install netgear-m4300/
   ```

2. **Configure inventory** with your M4300 switch:
   ```ini
   [m4300]
   switch01 ansible_host=192.168.1.10 ansible_connection=httpapi ansible_network_os=netgear.m4300.m4300
   ```

3. **Set credentials** (in inventory, group_vars, or playbook vars):
   ```yaml
   ansible_user: admin
   ansible_password: your_password
   ```

## Module Status

| Module | Status | Description |
|--------|--------|-------------|
| `m4300_auth` | ✅ Tested | Authentication management |
| `m4300_facts` | ✅ Tested | Device information gathering |
| `m4300_config` | ✅ Tested | System configuration |
| `m4300_vlan` | ✅ Tested | VLAN management |
| `m4300_port` | ⚠️ Untested | Port configuration |

## Common Variables

### Switch Connection
```yaml
ansible_connection: httpapi
ansible_network_os: netgear.m4300.m4300
ansible_httpapi_use_ssl: true
ansible_httpapi_validate_certs: false
ansible_user: admin
ansible_password: your_password
```

### Module Parameters
```yaml
# Device naming
device_name: "Core-Switch-01"
device_location: "DataCenter-Rack-5"

# VLAN configuration
vlan_id: 100
name: "Data-VLAN"
igmp_snooping: true

# Port configuration (when available)
port: 1
description: "Access Port 1"
admin_mode: true
speed: auto
```

## Troubleshooting

### Common Issues

1. **Connection timeouts**:
   - Verify switch IP address and HTTPS access
   - Check firewall rules for port 8443

2. **Authentication failures**:
   - Confirm username/password
   - Ensure HTTPS certificate validation is disabled

3. **Module not found**:
   - Install collection: `ansible-galaxy collection install netgear-m4300/`
   - Verify collection path

### Debug Commands

```bash
# Test basic connectivity
curl -k https://switch-ip:8443/api/v1/device_info

# Test with authentication
curl -k -u admin:password https://switch-ip:8443/api/v1/device_info

# Run with verbose output
ansible-playbook -i inventory.ini examples/basic_setup.yml -vvv
```

## Extending Examples

These examples can be customized for your environment:

- Modify VLAN IDs and names
- Adjust port configurations
- Add additional monitoring checks
- Integrate with your configuration management workflow

## Next Steps

After testing these examples:

1. **Test port configuration** (when module is available)
2. **Create custom playbooks** for your specific requirements
3. **Integrate with existing Ansible workflows**
4. **Set up automated monitoring** schedules

For more advanced usage, see the module documentation in the main README.
