#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 PoE (Power over Ethernet) management.

This module manages Power over Ethernet settings including port power limits,
global PoE configuration, and power management.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_poe
author: Ready-1
short_description: Manage PoE (Power over Ethernet) on Netgear M4300 switches
description:
  - This module manages Power over Ethernet settings on Netgear M4300 switches.
  - It can configure port power limits, global PoE settings, and power management.
options:
  state:
    description:
      - Desired state of the PoE configuration.
    type: str
    choices: [present, gathered]
    default: present
  global_config:
    description:
      - Global PoE configuration settings.
    type: dict
    suboptions:
      main_operation_status:
        description:
          - Main PoE operation status.
        type: str
        choices: [enabled, disabled]
        default: enabled
      usage_threshold:
        description:
          - PoE usage threshold percentage (1-99).
        type: int
        default: 95
      power_management_mode:
        description:
          - Power management mode.
        type: str
        choices: [dynamic, static]
        default: static
      power_detection_mode:
        description:
          - Power detection mode (0-7).
        type: int
        default: 3
      traps:
        description:
          - Enable/disable PoE traps.
        type: str
        choices: [enabled, disabled]
        default: enabled
  port_config:
    description:
      - Port-specific PoE configuration.
    type: list
    elements: dict
    suboptions:
      port:
        description:
          - Port number.
        type: int
        required: true
      enable:
        description:
          - Enable PoE on this port.
        type: bool
        default: true
      power_limit_mode:
        description:
          - Power limit mode for the port.
        type: int
        choices: [0, 1, 2, 3, 4]
        default: 1
      classification:
        description:
          - PoE power classification (0-4).
        type: int
        choices: [0, 1, 2, 3, 4]
        default: 1
      power_limit:
        description:
          - Power limit in milliwatts (0-30000).
        type: int
        default: 30000
      reset:
        description:
          - Reset/power cycle the PoE port.
        type: bool
        default: false
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Port power limits are in milliwatts.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Configure global PoE settings
  netgear.m4300.m4300_poe:
    global_config:
      main_operation_status: enabled
      usage_threshold: 90
      power_management_mode: static
      power_detection_mode: 3
      traps: enabled
    state: present

- name: Configure PoE for specific ports
  netgear.m4300.m4300_poe:
    port_config:
      - port: 1
        enable: true
        power_limit: 15400
        classification: 2
      - port: 2
        enable: true
        power_limit: 30000
        classification: 3
    state: present

- name: Disable PoE on a port
  netgear.m4300.m4300_poe:
    port_config:
      - port: 3
        enable: false
    state: present

- name: Reset PoE power on a port
  netgear.m4300.m4300_poe:
    port_config:
      - port: 4
        reset: true
    state: present

- name: Gather current PoE configuration
  netgear.m4300.m4300_poe:
    state: gathered
'''

RETURN = '''
poe:
  description: PoE configuration information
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


def get_poe_port_config(host, port, token, port_id):
    """Get PoE port configuration."""
    url = f"https://{host}:{port}/api/v1/swcfg_poe"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'portid': port_id}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('poePortConfig', {})
    except Exception:
        return {}


def get_poe_global_config(host, port, token):
    """Get global PoE configuration."""
    url = f"https://{host}:{port}/api/v1/poe_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('poe_config', {})
    except Exception:
        return {}


def set_poe_port_config(host, port, token, port_config):
    """Set PoE port configuration."""
    url = f"https://{host}:{port}/api/v1/swcfg_poe"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'poePortConfig': {
            'enable': port_config['enable'],
            'powerLimitMode': port_config['power_limit_mode'],
            'classification': port_config['classification'],
            'powerLimit': port_config['power_limit'],
            'reset': port_config.get('reset', False)
        }
    }

    params = {'portid': port_config['port']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set PoE port config: {str(e)}")


def set_poe_global_config(host, port, token, global_config):
    """Set global PoE configuration."""
    url = f"https://{host}:{port}/api/v1/poe_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'poe_config': {
            'pseMainOperationStatus': global_config['main_operation_status'],
            'usageThreshold': global_config['usage_threshold'],
            'powerManagmentMode': global_config['power_management_mode'],
            'powerDetectionMode': global_config['power_detection_mode'],
            'traps': global_config['traps']
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set PoE global config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'gathered'], default='present'),
        global_config=dict(
            type='dict',
            options=dict(
                main_operation_status=dict(type='str', choices=['enabled', 'disabled'], default='enabled'),
                usage_threshold=dict(type='int', default=95),
                power_management_mode=dict(type='str', choices=['dynamic', 'static'], default='static'),
                power_detection_mode=dict(type='int', default=3),
                traps=dict(type='str', choices=['enabled', 'disabled'], default='enabled')
            )
        ),
        port_config=dict(
            type='list',
            elements='dict',
            options=dict(
                port=dict(type='int', required=True),
                enable=dict(type='bool', default=True),
                power_limit_mode=dict(type='int', choices=[0, 1, 2, 3, 4], default=1),
                classification=dict(type='int', choices=[0, 1, 2, 3, 4], default=1),
                power_limit=dict(type='int', default=30000),
                reset=dict(type='bool', default=False)
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']
    global_config = module.params['global_config']
    port_config = module.params['port_config']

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
            # Gather current PoE configuration
            global_poe = get_poe_global_config(host, port_num, token)
            module.exit_json(
                changed=False,
                poe={'global_config': global_poe}
            )

        elif state == 'present':
            # Apply PoE configuration
            if global_config:
                if not module.check_mode:
                    set_poe_global_config(host, port_num, token, global_config)
                commands.append('poe_global_config')
                changed = True

            if port_config:
                for port in port_config:
                    if not module.check_mode:
                        set_poe_port_config(host, port_num, token, port)
                    commands.append(f'poe_port_config_{port["port"]}')
                    changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
