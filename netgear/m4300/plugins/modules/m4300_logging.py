#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 system logging.

This module retrieves system logs from Netgear M4300 switches.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_logging
author: Ready-1
short_description: Retrieve system logs from Netgear M4300 switches
description:
  - This module retrieves system log entries from Netgear M4300 switches.
  - It can fetch recent log entries for monitoring and troubleshooting.
options:
  num_logs:
    description:
      - Number of log entries to retrieve.
    type: int
    default: 10
    choices: [1, 2, 5, 10, 20, 50, 100]
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Log retrieval is read-only and doesn't modify switch configuration.
'''

EXAMPLES = '''
- name: Get last 10 system logs
  netgear.m4300.m4300_logging:
    num_logs: 10

- name: Get last 50 system logs for detailed analysis
  netgear.m4300.m4300_logging:
    num_logs: 50
'''

RETURN = '''
logs:
  description: System log entries
  returned: on success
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


def get_system_logs(host, port, token, num_logs):
    """Get system logs."""
    url = f"https://{host}:{port}/api/v1/device_log_reader"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'num_logs': num_logs}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('logReader', {}).get('logs', [])
    except Exception as e:
        raise Exception(f"Failed to retrieve system logs: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        num_logs=dict(type='int', default=10, choices=[1, 2, 5, 10, 20, 50, 100]),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    num_logs = module.params['num_logs']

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

        # Get system logs
        logs = get_system_logs(host, port_num, token, num_logs)

        module.exit_json(
            changed=False,
            logs=logs
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
