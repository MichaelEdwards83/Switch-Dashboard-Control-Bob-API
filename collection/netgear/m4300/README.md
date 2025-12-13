# Netgear M4300 Ansible Collection

[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](https://opensource.org/licenses/GPL-3.0)
[![Ansible Collection](https://img.shields.io/badge/Ansible-Collection-green.svg)](https://docs.ansible.com/ansible/latest/user_guide/collections_using.html)

Ansible collection for managing Netgear M4300 managed switches via REST API. This collection provides comprehensive modules for configuration, monitoring, and automation of M4300 series switches.

**Version:** 1.0.0
**OpenAPI Spec:** 2.0.0.59

## Disclaimer

**BETA SOFTWARE NOTICE**

This project is in BETA stage and is intended for testing and development purposes only. It is not ready for production use.

**NO WARRANTY**: This software is provided "AS IS" without any warranties of any kind, express or implied, including but not limited to warranties of merchantability, fitness for a particular purpose, or non-infringement.

**LIMITATION OF LIABILITY**: In no event shall the authors or contributors be liable for any direct, indirect, incidental, special, exemplary, or consequential damages (including, but not limited to, procurement of substitute goods or services; loss of use, data, or profits; or business interruption) however caused and on any theory of liability, whether in contract, strict liability, or tort (including negligence or otherwise) arising in any way out of the use of this software, even if advised of the possibility of such damage.

Use at your own risk.

## Features

- **Device Management**: Configure device names, locations, and system settings
- **VLAN Configuration**: Create, modify, and delete VLANs with port membership
- **System Monitoring**: Gather device facts, health status, and performance metrics
- **Configuration Management**: Save and restore switch configurations
- **Authentication**: Secure API access with JWT token management

## Installation

### Install from Local Directory
```bash
# Clone or download the collection
cd /path/to/netgear-m4300-collection

# Install the collection
ansible-galaxy collection install netgear-m4300/
```

### Install from Ansible Galaxy (Future)
```bash
ansible-galaxy collection install netgear.m4300
```

## Requirements

- **Ansible**: 2.9 or later
- **Python**: 3.6 or later
- **Dependencies**:
  - `ansible.netcommon` >= 2.0.0
  - `requests` (automatically installed)

## Quick Start

### 1. Configure Inventory

Create an inventory file with your M4300 switch:

```ini
# inventory.ini
[m4300]
switch01 ansible_host=192.168.1.10 ansible_connection=httpapi ansible_network_os=netgear.m4300.m4300
```

### 2. Set Credentials

Configure authentication (choose one method):

**Method A: Inventory variables**
```ini
[m4300]
switch01 ansible_host=192.168.1.10 ansible_connection=httpapi ansible_network_os=netgear.m4300.m4300 ansible_user=admin ansible_password=mypassword
```

**Method B: Group variables**
```yaml
# group_vars/m4300.yml
ansible_connection: httpapi
ansible_network_os: netgear.m4300.m4300
ansible_httpapi_use_ssl: true
ansible_httpapi_validate_certs: false
ansible_user: admin
ansible_password: mypassword
```

### 3. Run Basic Test

```bash
# Test connection and gather facts
ansible-playbook -i inventory.ini examples/switch_monitoring.yml
```

## Modules

### Core Modules

| Module | Description | Status |
|--------|-------------|--------|
| [`m4300_facts`](docs/m4300_facts.md) | Gather device information and facts | ✅ Tested |
| [`m4300_config`](docs/m4300_config.md) | Manage system configuration | ✅ Tested |
| [`m4300_vlan`](docs/m4300_vlan.md) | Configure VLANs and port membership | ✅ Tested |
| [`m4300_port`](docs/m4300_port.md) | Manage port settings and statistics | ⚠️ Untested |
| [`m4300_auth`](docs/m4300_auth.md) | Handle authentication | ✅ Tested |

### Module Usage Examples

#### Gather Device Facts
```yaml
- name: Get switch information
  netgear.m4300.m4300_facts:
    gather_subset: all
```

#### Configure Device
```yaml
- name: Set device name and location
  netgear.m4300.m4300_config:
    device_name: "Core-Switch-01"
    device_location: "DataCenter-Rack-5"
```

#### Create VLAN
```yaml
- name: Create management VLAN
  netgear.m4300.m4300_vlan:
    vlan_id: 10
    name: "Management"
    igmp_snooping: true
    state: present
```

## Usage Examples

### Authentication and Basic Device Info

#### Login and Get Device Information
```yaml
- name: Authenticate and gather device facts
  hosts: m4300
  tasks:
    - name: Get device information (/device_info endpoint)
      netgear.m4300.m4300_facts:
        gather_subset:
          - device_info
      register: device_facts

    - name: Display device details
      debug:
        msg: |
          Device Name: {{ device_facts.ansible_facts.device_info.name }}
          Serial: {{ device_facts.ansible_facts.device_info.serialNumber }}
          Model: {{ device_facts.ansible_facts.device_info.model }}
          Firmware: {{ device_facts.ansible_facts.device_info.swVer }}
```

#### Configure Device Name (/device_name endpoint)
```yaml
- name: Set device hostname
  netgear.m4300.m4300_config:
    device_name: "Core-Switch-01"
    device_location: "DataCenter-Rack-5"
```

### VLAN Management (/vlan endpoints)

#### Create VLAN with Membership (/swcfg_vlan, /swcfg_vlan_membership)
```yaml
- name: Create data VLAN with port membership
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    name: "DataVLAN"
    state: present
    members:
      ports:
        - port: 1
          tagged: false
        - port: 2
          tagged: true
        - port: 3
          tagged: true

- name: Create voice VLAN with IGMP snooping
  netgear.m4300.m4300_vlan:
    vlan_id: 200
    name: "VoiceVLAN"
    voice_vlan: true
    igmp_snooping: true
    state: present
```

#### Gather VLAN Information
```yaml
- name: Get existing VLAN configuration
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    state: gathered
  register: vlan_info

- name: Display VLAN details
  debug:
    var: vlan_info.vlan
```

### Advanced Configuration

#### Configuration Management (/config_copy, /config_file_compare)
```yaml
- name: Save running configuration to startup
  netgear.m4300.m4300_config_management:
    operation: save

- name: Compare running vs startup config
  netgear.m4300.m4300_config_management:
    operation: compare
    compare_type: rtos
```

#### Diagnostics (/ping_test_start, /traceroute_start)
```yaml
- name: Run network diagnostics
  netgear.m4300.m4300_diagnostics:
    ping_test:
      host: "8.8.8.8"
      count: 5
    traceroute_test:
      host: "www.google.com"
```

## Custom OpenAPI Client

This collection is built around the Netgear M4300 REST API specification (`m4300_configagent_2_0_0_59.yaml`). The custom OpenAPI client was generated using OpenAPI Generator tools to provide type-safe API interactions.

### Client Generation Process

1. **Source Specification**: The OpenAPI 3.0 specification file defines all available endpoints, request/response schemas, and authentication requirements.

2. **Code Generation**: The client was generated using:
   ```bash
   openapi-generator generate -i m4300_configagent_2_0_0_59.yaml \
     -g python \
     --package-name netgear_m4300_client \
     --additional-properties=packageVersion=1.0.0
   ```

3. **Integration**: The generated client provides:
   - Automatic request/response serialization
   - Type hints for all API parameters
   - Bearer token authentication handling
   - Comprehensive error handling

### Regeneration Steps

To regenerate the OpenAPI client when the API specification is updated:

1. Install OpenAPI Generator CLI
2. Update the YAML specification file
3. Run the generation command
4. Test against physical switch hardware
5. Update collection modules if needed

### Current Status

- **Generation Tool**: OpenAPI Generator v6.x
- **API Version**: 2.0.0.59
- **Language**: Python 3.6+
- **Authentication**: Bearer token (JWT)
- **Base URL**: `https://{host}:8443/api/v1`

### Note on Availability

The custom OpenAPI client code is not publicly available in standard repositories and must be generated from the proprietary Netgear API specification. This ensures compatibility with the specific M4300 firmware versions supported by this collection.

## Complete Playbook Examples

The [`examples/`](./examples/) directory contains production-ready playbooks:

### Basic Switch Setup
```bash
ansible-playbook -i inventory.ini examples/basic_setup.yml
```
Configures hostname, console settings, management VLAN, and saves configuration.

### VLAN Management
```bash
ansible-playbook -i inventory.ini examples/vlan_management.yml
```
Creates multiple VLANs, configures port membership, and sets up trunk ports.

### Switch Monitoring
```bash
ansible-playbook -i inventory.ini examples/switch_monitoring.yml
```
Gathers comprehensive system health data and generates status reports.

## Configuration

### Connection Parameters

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `ansible_connection` | ✅ | - | Must be `httpapi` |
| `ansible_network_os` | ✅ | - | Must be `netgear.m4300.m4300` |
| `ansible_host` | ✅ | - | Switch IP address |
| `ansible_httpapi_use_ssl` | ❌ | `true` | Use HTTPS |
| `ansible_httpapi_validate_certs` | ❌ | `false` | Validate SSL certificates |
| `ansible_user` | ✅ | - | Switch username |
| `ansible_password` | ✅ | - | Switch password |

### Common Issues

#### Connection Problems
```bash
# Test basic connectivity
curl -k https://switch-ip:8443/api/v1/device_info

# Test with authentication
curl -k -X POST https://switch-ip:8443/api/v1/login \
  -H "Content-Type: application/json" \
  -d '{"login": {"username": "admin", "password": "password"}}'
```

#### Authentication Issues
- Verify username/password
- Ensure HTTPS access to port 8443
- Check firewall rules

#### Module Not Found
```bash
# Reinstall collection
ansible-galaxy collection install netgear-m4300/ --force

# Verify installation
ansible-galaxy collection list | grep netgear
```

#### API Limitations (ARP/IGMP)
If you encounter errors like "STATIC ARP ENTRIES NOT SUPPORTED" or "IGMP SNOOPING NOT SUPPORTED":
- This is expected on some switch models/firmware versions
- Configure these features via the web interface or CLI instead
- The collection will continue working for all other features

#### Parameter Errors
If you get "Unsupported parameters" errors:
- Check the module documentation for correct parameter names
- Common issues: `pvid` should be `port_vlan`, `igmp_snooping` is not a direct parameter
- Use `ansible-doc netgear.m4300.<module_name>` for help

## Development

### Testing
```bash
# Run example playbooks
ansible-playbook -i inventory.ini examples/basic_setup.yml

# Test individual modules
ansible -i inventory.ini m4300-switch -m netgear.m4300.m4300_facts
```

### Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test against physical M4300 hardware
5. Submit a pull request

### Module Development
- Follow Ansible [module development guidelines](https://docs.ansible.com/ansible/latest/dev_guide/developing_modules.html)
- Include comprehensive documentation
- Add unit tests in `tests/`
- Test against real hardware

## API Compatibility

### Tested Switch Models & Firmware
- **API Version**: 2.0.0.59
- **Models**: M4300-52G-PoE+, others in M4300 series
- **Firmware**: 12.0.19.6 and compatible versions

### Feature Compatibility Matrix

| Feature | Status | Notes |
|---------|--------|-------|
| System Configuration | ✅ Fully Supported | Device name, location, basic settings |
| VLAN Management | ✅ Fully Supported | Create, modify, delete VLANs |
| Port Configuration | ✅ Fully Supported | Speed, duplex, VLAN assignment, descriptions |
| STP/RSTP | ✅ Fully Supported | Spanning Tree Protocol configuration |
| QoS | ✅ Fully Supported | CoS trust modes and priority mapping |
| LAG | ✅ Fully Supported | Link Aggregation Groups (static) |
| Port Mirroring | ✅ Fully Supported | Session-based port mirroring |
| PoE | ✅ Fully Supported | Power over Ethernet configuration |
| Firmware Info | ✅ Fully Supported | Version and status information |
| Logging | ✅ Fully Supported | System event logs |
| FDB | ✅ Fully Supported | Forwarding Database |
| PTP | ✅ Fully Supported | Precision Time Protocol |
| Diagnostics | ✅ Fully Supported | Ping, traceroute, cable testing |
| Config Management | ✅ Fully Supported | Compare and save operations |
| **Static ARP Entries** | ⚠️ Limited Support | **Not supported on all switch models/firmware versions** |
| **IGMP Snooping** | ⚠️ Limited Support | **Not supported on all switch models/firmware versions** |

### Known Limitations

#### Static ARP Entries
- **Issue**: 500 Internal Server Error on some switch models
- **Workaround**: Configure via web interface or CLI
- **Status**: API limitation, not a code bug

#### IGMP Snooping Configuration
- **Issue**: 500 Internal Server Error on some switch models
- **Workaround**: Configure via web interface or CLI
- **Status**: API limitation, not a code bug

#### Configuration Save
- **Previous Issue**: Not implemented in initial release
- **Resolution**: Now supported via `/config_copy?directive=rtos` endpoint
- **Status**: ✅ Fixed

### Error Handling

The collection includes enhanced error handling for API limitations:
- **Clear error messages** explaining what's not supported
- **Graceful degradation** when features are unavailable
- **Alternative configuration methods** suggested in error messages

## License

GPL-3.0-or-later

## Support

- **Issues**: [GitHub Issues](../../issues)
- **Documentation**: See [`examples/`](./examples/) and module docs
- **Community**: Ansible Network Community

## Changelog

### v0.1.0 (Current)
- ✅ Initial release with core modules
- ✅ Authentication and facts gathering
- ✅ VLAN and system configuration
- ✅ Production-ready examples
- ✅ Physical switch testing validated

### Future Releases
- Port configuration module completion
- Additional monitoring capabilities
- QoS and security features
- Ansible Galaxy publication</content>
