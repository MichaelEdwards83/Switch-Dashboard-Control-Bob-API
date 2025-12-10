#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 STP (Spanning Tree Protocol) management.

This module manages Spanning Tree Protocol configuration including bridge priority,
port priority, path costs, and STP modes.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_stp
author: Ready-1
short_description: Manage STP (Spanning Tree Protocol) on Netgear M4300 switches
description:
  - This module manages Spanning Tree Protocol configuration on Netgear M4300 switches.
  - It can configure bridge priority, port settings, and STP modes.
options:
  state:
    description:
      - Desired state of the STP configuration.
    type: str
    choices: [present, gathered]
    default: present
  mode:
    description:
      - STP mode (RSTP, MSTP, or disabled).
    type: str
    choices: [rstp, mstp, disabled]
    default: rstp
  bridge_priority:
    description:
      - Bridge priority (0-65535, must be multiple of 4096).
    type: int
    default: 32768
  hello_time:
    description:
      - Hello time in seconds.
    type: int
    default: 2
  max_age:
    description:
      - Maximum age time in seconds.
    type: int
    default: 20
  forward_delay:
    description:
      - Forward delay time in seconds.
    type: int
    default: 15
  ports:
    description:
      - Port-specific STP configuration.
    type: list
    elements: dict
    suboptions:
      port:
        description:
          - Port number.
        type: int
        required: true
      priority:
        description:
          - Port priority (0-255).
        type: int
        default: 128
      path_cost:
        description:
          - Port path cost.
        type: int
        default: 1
      state:
        description:
          - Port STP state.
        type: str
        choices: [enabled, disabled]
        default: enabled
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Bridge priority must be a multiple of 4096.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Configure RSTP with default settings
  netgear.m4300.m4300_stp:
    mode: rstp
    state: present

- name: Set bridge priority and timers
  netgear.m4300.m4300_stp:
    bridge_priority: 4096
    hello_time: 2
    max_age: 20
    forward_delay: 15
    state: present

- name: Configure port-specific STP settings
  netgear.m4300.m4300_stp:
    ports:
      - port: 1
        priority: 64
        path_cost: 4
        state: enabled
      - port: 2
        priority: 128
        path_cost: 19
        state: enabled
    state: present

- name: Gather current STP configuration
  netgear.m4300.m4300_stp:
    state: gathered
'''

RETURN = '''
stp:
  description: STP configuration information
  returned: when state is gathered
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


def get_stp_config(host, port, token):
    """Get STP configuration."""
    url = f"https://{host}:{port}/api/v1/stp"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('stp', {})
    except Exception:
        return {}


def set_stp_config(host, port, token, stp_config):
    """Set STP configuration."""
    url = f"https://{host}:{port}/api/v1/stp"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    # Build STP configuration payload
    payload = {
        'stp': {
            'bridgePriority': stp_config.get('bridge_priority', 32768),
            'helloTime': stp_config.get('hello_time', 2),
            'maxAge': stp_config.get('max_age', 20),
            'forwardDelay': stp_config.get('forward_delay', 15),
            'stpMode': stp_config.get('mode', 'rstp'),
            'ports': []
        }
    }

    # Add port configurations if specified
    if 'ports' in stp_config and stp_config['ports']:
        for port in stp_config['ports']:
            port_config = {
                'port': port['port'],
                'priority': port.get('priority', 128),
                'pathCost': port.get('path_cost', 1),
                'state': port.get('state', 'enabled')
            }
            payload['stp']['ports'].append(port_config)

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set STP config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'gathered'], default='present'),
        mode=dict(type='str', choices=['rstp', 'mstp', 'disabled'], default='rstp'),
        bridge_priority=dict(type='int', default=32768),
        hello_time=dict(type='int', default=2),
        max_age=dict(type='int', default=20),
        forward_delay=dict(type='int', default=15),
        ports=dict(
            type='list',
            elements='dict',
            options=dict(
                port=dict(type='int', required=True),
                priority=dict(type='int', default=128),
                path_cost=dict(type='int', default=1),
                state=dict(type='str', choices=['enabled', 'disabled'], default='enabled')
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']
    mode = module.params['mode']
    bridge_priority = module.params['bridge_priority']
    hello_time = module.params['hello_time']
    max_age = module.params['max_age']
    forward_delay = module.params['forward_delay']
    ports = module.params['ports']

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
            # Gather current STP configuration
            stp_config = get_stp_config(host, port_num, token)
            module.exit_json(
                changed=False,
                stp=stp_config
            )

        elif state == 'present':
            # Apply STP configuration
            stp_config = {
                'mode': mode,
                'bridge_priority': bridge_priority,
                'hello_time': hello_time,
                'max_age': max_age,
                'forward_delay': forward_delay,
                'ports': ports
            }

            if not module.check_mode:
                set_stp_config(host, port_num, token, stp_config)
            commands.append('stp_config')
            changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
