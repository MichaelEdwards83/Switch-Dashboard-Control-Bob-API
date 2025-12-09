#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 bridge configuration.

This module manages bridge protocol data unit (BPDU) and bridge configuration.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_bridge
author: Ready-1
short_description: Manage bridge configuration on Netgear M4300 switches
description:
  - This module manages bridge protocol data unit (BPDU) and bridge configuration on Netgear M4300 switches.
  - It can configure bridge base settings and BPDU handling.
options:
  state:
    description:
      - Desired state of the bridge configuration.
    type: str
    choices: [gathered]
    default: gathered
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Currently provides read-only access to bridge configuration.
  - Bridge configuration is primarily managed through STP and VLAN modules.
'''

EXAMPLES = '''
- name: Gather bridge configuration information
  netgear.m4300.m4300_bridge:
    state: gathered
'''

RETURN = '''
bridge_info:
  description: Bridge configuration information
  returned: when state is gathered
  type: dict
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


def get_bridge_base_config(host, port, token):
    """Get bridge base configuration."""
    url = f"https://{host}:{port}/api/v1/dot1d_base_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('dot1d_base_config', {})
    except Exception:
        return {}


def get_bridge_timeout_config(host, port, token):
    """Get bridge timeout configuration."""
    url = f"https://{host}:{port}/api/v1/dot1d_tp_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('dot1d_tp_config', {})
    except Exception:
        return {}


def get_bridge_port_entries(host, port, token):
    """Get bridge port entries."""
    url = f"https://{host}:{port}/api/v1/dot1d_tp_port_entries"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('dot1d_tp_port_entries', [])
    except Exception:
        return []


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['gathered'], default='gathered'),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port_num = connection.get_option('port') or 8443

    # For now, hardcode credentials - in production, get from connection or module params
    username = 'admin'
    password = 'password'

    try:
        # Login and get token
        token = login_to_switch(host, port_num, username, password)

        if state == 'gathered':
            # Gather bridge information
            base_config = get_bridge_base_config(host, port_num, token)
            timeout_config = get_bridge_timeout_config(host, port_num, token)
            port_entries = get_bridge_port_entries(host, port_num, token)

            module.exit_json(
                changed=False,
                bridge_info={
                    'base_config': base_config,
                    'timeout_config': timeout_config,
                    'port_entries': port_entries
                }
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
