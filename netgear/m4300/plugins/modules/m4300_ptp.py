#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 PTP (Precision Time Protocol) management.

This module manages Precision Time Protocol configuration on Netgear M4300 switches.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_ptp
author: Ready-1
short_description: Manage PTP (Precision Time Protocol) on Netgear M4300 switches
description:
  - This module manages Precision Time Protocol configuration on Netgear M4300 switches.
  - It can configure global PTP settings and port-specific PTP parameters.
options:
  state:
    description:
      - Desired state of the PTP configuration.
    type: str
    choices: [present, gathered]
    default: present
  global_config:
    description:
      - Global PTP configuration settings.
    type: dict
    suboptions:
      admin_mode:
        description:
          - Enable/disable PTP globally.
        type: str
        choices: [enabled, disabled]
        default: disabled
  port_config:
    description:
      - Port-specific PTP configuration.
    type: list
    elements: dict
    suboptions:
      port:
        description:
          - Port number.
        type: int
        required: true
      admin_mode:
        description:
          - Enable/disable PTP on this port.
        type: str
        choices: [enabled, disabled]
        default: disabled
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - PTP configuration requires appropriate hardware support.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Enable PTP globally
  netgear.m4300.m4300_ptp:
    global_config:
      admin_mode: enabled
    state: present

- name: Configure PTP on specific ports
  netgear.m4300.m4300_ptp:
    port_config:
      - port: 1
        admin_mode: enabled
      - port: 2
        admin_mode: enabled
    state: present

- name: Disable PTP globally
  netgear.m4300.m4300_ptp:
    global_config:
      admin_mode: disabled
    state: present

- name: Gather current PTP configuration
  netgear.m4300.m4300_ptp:
    state: gathered
'''

RETURN = '''
ptp_global:
  description: Global PTP configuration
  returned: when state is gathered
  type: dict
ptp_ports:
  description: Port-specific PTP configuration
  returned: when state is gathered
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


def get_ptp_global(host, port, token):
    """Get global PTP configuration."""
    url = f"https://{host}:{port}/api/v1/ptpv2_global"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('ptpv2_global', {})
    except Exception:
        return {}


def get_ptp_ports(host, port, token):
    """Get PTP port configuration."""
    url = f"https://{host}:{port}/api/v1/ptpv2"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'portid': 'All'}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('ptpv2', [])
    except Exception:
        return []


def set_ptp_global(host, port, token, global_config):
    """Set global PTP configuration."""
    url = f"https://{host}:{port}/api/v1/ptpv2_global"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'ptpv2_global': {
            'adminMode': global_config['admin_mode']
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set PTP global config: {str(e)}")


def set_ptp_port(host, port, token, port_config):
    """Set PTP port configuration."""
    url = f"https://{host}:{port}/api/v1/ptpv2"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'ptpv2': {
            'adminMode': port_config['admin_mode']
        }
    }

    params = {'portid': port_config['port']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set PTP port config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'gathered'], default='present'),
        global_config=dict(
            type='dict',
            options=dict(
                admin_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled')
            )
        ),
        port_config=dict(
            type='list',
            elements='dict',
            options=dict(
                port=dict(type='int', required=True),
                admin_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled')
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

    try:
        # Login and get token
        token = login_to_switch(host, port_num, username, password)

        if state == 'gathered':
            # Gather current PTP configuration
            ptp_global = get_ptp_global(host, port_num, token)
            ptp_ports = get_ptp_ports(host, port_num, token)

            module.exit_json(
                changed=False,
                ptp_global=ptp_global,
                ptp_ports=ptp_ports
            )

        elif state == 'present':
            changed = False

            # Apply global PTP configuration
            if global_config:
                if not module.check_mode:
                    set_ptp_global(host, port_num, token, global_config)
                changed = True

            # Apply port-specific PTP configuration
            if port_config:
                for port in port_config:
                    if not module.check_mode:
                        set_ptp_port(host, port_num, token, port)
                    changed = True

            module.exit_json(
                changed=changed,
                message="PTP configuration applied"
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
