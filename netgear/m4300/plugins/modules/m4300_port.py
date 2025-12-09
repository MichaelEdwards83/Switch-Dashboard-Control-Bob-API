#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 port/interface management.

This module manages switch port configuration and statistics.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_port
author: Ready-1
short_description: Manage ports on Netgear M4300 switches
description:
  - This module manages port configuration on Netgear M4300 switches.
  - It can configure port settings like speed, duplex, description, and gather statistics.
options:
  port:
    description:
      - Port number to manage (1-based).
    type: int
    required: true
  state:
    description:
      - Desired state of the port configuration.
    type: str
    choices: [present, absent, gathered]
    default: present
  description:
    description:
      - Port description/label.
    type: str
  admin_mode:
    description:
      - Administrative state of the port.
    type: bool
    default: true
  speed:
    description:
      - Port speed setting.
    type: str
    choices: [auto, 10, 100, 1000, 10000]
    default: auto
  duplex:
    description:
      - Duplex mode.
    type: str
    choices: [auto, half, full]
    default: auto
  max_frame_size:
    description:
      - Maximum frame size.
    type: int
    default: 1518
  port_vlan:
    description:
      - Port VLAN ID (PVID).
    type: int
    default: 1
  rate_limit_unicast:
    description:
      - Rate limiting for unicast traffic.
    type: dict
    suboptions:
      enabled:
        description:
          - Enable unicast rate limiting.
        type: bool
        default: false
      threshold:
        description:
          - Rate limit threshold as percentage.
        type: int
        default: 5
  rate_limit_multicast:
    description:
      - Rate limiting for multicast traffic.
    type: dict
    suboptions:
      enabled:
        description:
          - Enable multicast rate limiting.
        type: bool
        default: false
      threshold:
        description:
          - Rate limit threshold as percentage.
        type: int
        default: 5
  rate_limit_broadcast:
    description:
      - Rate limiting for broadcast traffic.
    type: dict
    suboptions:
      enabled:
        description:
          - Enable broadcast rate limiting.
        type: bool
        default: false
      threshold:
        description:
          - Rate limit threshold as percentage.
        type: int
        default: 5
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Use state=gathered to retrieve current port configuration and statistics.
'''

EXAMPLES = '''
- name: Configure port description and settings
  netgear.m4300.m4300_port:
    port: 1
    description: "Uplink Port"
    speed: 1000
    duplex: full
    admin_mode: true

- name: Set port VLAN and rate limiting
  netgear.m4300.m4300_port:
    port: 2
    port_vlan: 100
    rate_limit_broadcast:
      enabled: true
      threshold: 10

- name: Gather port information and statistics
  netgear.m4300.m4300_port:
    port: 1
    state: gathered

- name: Disable a port
  netgear.m4300.m4300_port:
    port: 3
    admin_mode: false
'''

RETURN = '''
port:
  description: Port configuration and statistics
  returned: when state is gathered or on changes
  type: dict
commands:
  description: Commands executed on the device
  returned: on changes
  type: list
'''

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.connection import Connection
from ansible.module_utils._text import to_text
import json
import requests
import time


def login_to_switch(host, port, username, password):
    """Login to M4300 switch and return token."""
    login_url = f"https://{host}:{port}/api/v1/login"
    login_data = {
        'login': {
            'username': username,
            'password': password
        }
    }

    try:
        response = requests.post(login_url, json=login_data, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data['login']['token']
    except Exception as e:
        raise Exception(f"Login failed: {str(e)}")


def get_port_config(host, port, token, port_id):
    """Get port configuration."""
    url = f"https://{host}:{port}/api/v1/swcfg_port"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'portid': port_id}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('switchPortConfig', {})
    except Exception:
        return {}


def get_port_stats(host, port, token, port_id):
    """Get port statistics."""
    url = f"https://{host}:{port}/api/v1/sw_portstats"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'portid': port_id}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('switchStatsPort', {})
    except Exception:
        return {}


def set_port_config(host, port, token, port_config):
    """Set port configuration."""
    # Map speed values
    speed_map = {
        'auto': 0,
        '10': 4,
        '100': 2,
        '1000': 3,
        '10000': 4
    }

    # Map duplex values
    duplex_map = {
        'auto': 2,
        'half': 0,
        'full': 1
    }

    url = f"https://{host}:{port}/api/v1/swcfg_port"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'switchPortConfig': {
            'ID': port_config['port'],
            'description': port_config['description'],
            'portType': 1,  # GENERAL
            'adminMode': port_config['admin_mode'],
            'portSpeed': speed_map.get(port_config['speed'], 0),
            'duplexMode': duplex_map.get(port_config['duplex'], 2),
            'linkStatus': 1,  # Read-only, set to down initially
            'linkTrap': True,
            'maxFrameSize': port_config['max_frame_size'],
            'isPoE': True,  # Assume PoE capable
            'txRate': 0,  # No shaping for now
            'rtlimitUcast': {
                'status': port_config['rate_limit_unicast']['enabled'],
                'threshold': port_config['rate_limit_unicast']['threshold']
            },
            'rtlimitMcast': {
                'status': port_config['rate_limit_multicast']['enabled'],
                'threshold': port_config['rate_limit_multicast']['threshold']
            },
            'rtlimitBcast': {
                'status': port_config['rate_limit_broadcast']['enabled'],
                'threshold': port_config['rate_limit_broadcast']['threshold']
            },
            'portVlanId': port_config['port_vlan'],
            'defVlanPrio': 0,
            'scheduleName': ''
        }
    }

    params = {'portid': port_config['port']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set port config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        port=dict(type='int', required=True),
        state=dict(type='str', choices=['present', 'absent', 'gathered'], default='present'),
        description=dict(type='str', default=''),
        admin_mode=dict(type='bool', default=True),
        speed=dict(type='str', choices=['auto', '10', '100', '1000', '10000'], default='auto'),
        duplex=dict(type='str', choices=['auto', 'half', 'full'], default='auto'),
        max_frame_size=dict(type='int', default=1518),
        port_vlan=dict(type='int', default=1),
        rate_limit_unicast=dict(
            type='dict',
            default={'enabled': False, 'threshold': 5},
            options=dict(
                enabled=dict(type='bool', default=False),
                threshold=dict(type='int', default=5)
            )
        ),
        rate_limit_multicast=dict(
            type='dict',
            default={'enabled': False, 'threshold': 5},
            options=dict(
                enabled=dict(type='bool', default=False),
                threshold=dict(type='int', default=5)
            )
        ),
        rate_limit_broadcast=dict(
            type='dict',
            default={'enabled': False, 'threshold': 5},
            options=dict(
                enabled=dict(type='bool', default=False),
                threshold=dict(type='int', default=5)
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    port = module.params['port']
    state = module.params['state']
    description = module.params['description']
    admin_mode = module.params['admin_mode']
    speed = module.params['speed']
    duplex = module.params['duplex']
    max_frame_size = module.params['max_frame_size']
    port_vlan = module.params['port_vlan']
    rate_limit_unicast = module.params['rate_limit_unicast']
    rate_limit_multicast = module.params['rate_limit_multicast']
    rate_limit_broadcast = module.params['rate_limit_broadcast']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port_num = connection.get_option('port') or 8443

    # For now, hardcode credentials - in production, get from connection or module params
    username = 'admin'
    password = 'password'

    commands = []
    changed = False

    try:
        # Login and get token
        token = login_to_switch(host, port_num, username, password)

        if state == 'gathered':
            # Gather current port config and stats
            config = get_port_config(host, port_num, token, port)
            stats = get_port_stats(host, port_num, token, port)
            module.exit_json(
                changed=False,
                port={'config': config, 'stats': stats}
            )

        elif state == 'present':
            # Ensure port has desired configuration
            current_config = get_port_config(host, port_num, token, port)

            port_config = {
                'port': port,
                'description': description,
                'admin_mode': admin_mode,
                'speed': speed,
                'duplex': duplex,
                'max_frame_size': max_frame_size,
                'port_vlan': port_vlan,
                'rate_limit_unicast': rate_limit_unicast,
                'rate_limit_multicast': rate_limit_multicast,
                'rate_limit_broadcast': rate_limit_broadcast
            }

            # Check if configuration needs to be updated
            needs_update = False
            if not current_config:
                needs_update = True
            else:
                # Compare key fields
                if (current_config.get('description') != port_config['description'] or
                    current_config.get('adminMode') != port_config['admin_mode'] or
                    current_config.get('portVlanId') != port_config['port_vlan']):
                    needs_update = True

            if needs_update:
                if not module.check_mode:
                    set_port_config(host, port_num, token, port_config)
                commands.append('port_config')
                changed = True

        # Note: absent state doesn't make sense for ports as they can't be deleted

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
