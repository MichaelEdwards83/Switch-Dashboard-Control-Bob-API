#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 advanced configuration management.

This module provides advanced configuration management operations.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_config_management
author: Ready-1
short_description: Advanced configuration management for Netgear M4300 switches
description:
  - This module provides advanced configuration management operations on Netgear M4300 switches.
  - It can compare configurations and manage configuration files.
options:
  operation:
    description:
      - Configuration operation to perform.
    type: str
    choices: [compare, save]
    required: true
  compare_type:
    description:
      - Type of configuration comparison (when operation is compare).
    type: str
    choices: [rtos, stob]
    default: rtos
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Configuration comparison shows differences between running and startup configs.
  - Use compare_type rtos to compare running-config vs startup-config.
  - Use compare_type stob to compare startup-config vs backup-config.
'''

EXAMPLES = '''
- name: Compare running config vs startup config
  netgear.m4300.m4300_config_management:
    operation: compare
    compare_type: rtos

- name: Compare startup config vs backup config
  netgear.m4300.m4300_config_management:
    operation: compare
    compare_type: stob

- name: Save running configuration to startup configuration
  netgear.m4300.m4300_config_management:
    operation: save
'''

RETURN = '''
result:
  description: Configuration operation results
  returned: on success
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


def compare_configs(host, port, token, compare_type):
    """Compare configurations."""
    url = f"https://{host}:{port}/api/v1/config_file_compare"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'directive': compare_type}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('config_file_compare', {})
    except Exception as e:
        raise Exception(f"Failed to compare configs: {str(e)}")


def save_config(host, port, token):
    """Save running configuration to startup configuration."""
    url = f"https://{host}:{port}/api/v1/config_copy"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'directive': 'rtos'}

    try:
        response = requests.post(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to save configuration: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        operation=dict(type='str', choices=['compare', 'save'], required=True),
        compare_type=dict(type='str', choices=['rtos', 'stob'], default='rtos'),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    operation = module.params['operation']
    compare_type = module.params['compare_type']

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

        if operation == 'compare':
            # Compare configurations
            result = compare_configs(host, port_num, token, compare_type)

            module.exit_json(
                changed=False,
                result=result,
                message=f"Configuration comparison completed ({compare_type})"
            )

        elif operation == 'save':
            # Save running configuration to startup configuration
            result = save_config(host, port_num, token)

            module.exit_json(
                changed=True,
                result=result,
                message="Configuration saved successfully"
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
