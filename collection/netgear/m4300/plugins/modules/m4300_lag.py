#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 Link Aggregation Group (LAG) management.

This module manages Link Aggregation Groups (LAGs) for port bundling and redundancy.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_lag
author: Ready-1
short_description: Manage Link Aggregation Groups (LAGs) on Netgear M4300 switches
description:
  - This module manages Link Aggregation Groups (LAGs) on Netgear M4300 switches.
  - It can create, configure, and manage port bundling for increased bandwidth and redundancy.
options:
  lag_group:
    description:
      - LAG group ID to manage (1-128).
    type: int
    required: true
  state:
    description:
      - Desired state of the LAG.
    type: str
    choices: [present, absent, gathered]
    default: present
  name:
    description:
      - Descriptive name for the LAG.
    type: str
    default: ""
  admin_mode:
    description:
      - Administrative state of the LAG.
    type: bool
    default: false
  type:
    description:
      - LAG type (static or dynamic).
    type: str
    choices: [static, dynamic]
    default: static
  members:
    description:
      - List of physical ports to include in the LAG.
    type: list
    elements: int
    default: []
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - LAG group ID 0 is reserved for creating new LAGs.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Create a static LAG with ports 1 and 2
  netgear.m4300.m4300_lag:
    lag_group: 1
    name: "Uplink-LAG"
    admin_mode: true
    type: static
    members: [1, 2]
    state: present

- name: Create a dynamic LAG with ports 3 and 4
  netgear.m4300.m4300_lag:
    lag_group: 2
    name: "Server-LAG"
    admin_mode: true
    type: dynamic
    members: [3, 4]
    state: present

- name: Disable a LAG
  netgear.m4300.m4300_lag:
    lag_group: 1
    admin_mode: false
    state: present

- name: Remove a LAG
  netgear.m4300.m4300_lag:
    lag_group: 1
    state: absent

- name: Gather LAG configuration
  netgear.m4300.m4300_lag:
    lag_group: 1
    state: gathered
'''

RETURN = '''
lag:
  description: LAG configuration information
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


def get_lag_config(host, port, token, lag_group):
    """Get LAG configuration."""
    url = f"https://{host}:{port}/api/v1/sw_lag_cfg"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'lag_group': lag_group}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('switchConfigLagGroup', {})
    except Exception:
        return {}


def set_lag_config(host, port, token, lag_config):
    """Set LAG configuration."""
    url = f"https://{host}:{port}/api/v1/sw_lag_cfg"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'switchConfigLagGroup': {
            'lag_group': lag_config['lag_group'],
            'name': lag_config['name'],
            'groupId': lag_config['lag_group'],
            'adminMode': lag_config['admin_mode'],
            'type': 0 if lag_config['type'] == 'static' else 1,  # 0=static, 1=dynamic
            'members': lag_config['members']
        }
    }

    params = {'lag_group': lag_config['lag_group']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set LAG config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        lag_group=dict(type='int', required=True),
        state=dict(type='str', choices=['present', 'absent', 'gathered'], default='present'),
        name=dict(type='str', default=''),
        admin_mode=dict(type='bool', default=False),
        type=dict(type='str', choices=['static', 'dynamic'], default='static'),
        members=dict(type='list', elements='int', default=[]),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    lag_group = module.params['lag_group']
    state = module.params['state']
    name = module.params['name']
    admin_mode = module.params['admin_mode']
    lag_type = module.params['type']
    members = module.params['members']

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
            # Gather current LAG configuration
            lag_config = get_lag_config(host, port_num, token, lag_group)
            module.exit_json(
                changed=False,
                lag=lag_config
            )

        elif state == 'present':
            # Apply LAG configuration
            lag_config = {
                'lag_group': lag_group,
                'name': name,
                'admin_mode': admin_mode,
                'type': lag_type,
                'members': members
            }

            if not module.check_mode:
                set_lag_config(host, port_num, token, lag_config)
            commands.append(f'lag_config_{lag_group}')
            changed = True

        elif state == 'absent':
            # Remove LAG (set admin_mode to false and clear members)
            lag_config = {
                'lag_group': lag_group,
                'name': '',
                'admin_mode': False,
                'type': 'static',
                'members': []
            }

            if not module.check_mode:
                set_lag_config(host, port_num, token, lag_config)
            commands.append(f'lag_remove_{lag_group}')
            changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
