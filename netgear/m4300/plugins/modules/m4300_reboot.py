#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 device reboot.

This module handles device reboot operations (LAST MODULE - BLOCKING OPERATION).
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_reboot
author: Ready-1
short_description: Reboot Netgear M4300 switches (BLOCKING OPERATION)
description:
  - This module reboots Netgear M4300 switches.
  - ⚠️  WARNING: This is a BLOCKING OPERATION that will disconnect the switch.
  - The switch will be unavailable for several minutes during reboot.
  - Use with caution and ensure no critical operations are in progress.
options:
  delay:
    description:
      - Delay before reboot in seconds.
    type: int
    default: 2
    choices: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
  confirm:
    description:
      - Confirmation required for reboot operation.
    type: bool
    default: false
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - ⚠️  REBOOT IS A BLOCKING OPERATION - Switch will be unavailable for 2-5 minutes.
  - Only use when absolutely necessary and no critical traffic is flowing.
  - Switch will disconnect immediately after reboot command is issued.
  - Use confirm=true to acknowledge the blocking nature of this operation.
'''

EXAMPLES = '''
- name: Reboot switch with default delay (requires confirmation)
  netgear.m4300.m4300_reboot:
    confirm: true

- name: Reboot switch with 10 second delay
  netgear.m4300.m4300_reboot:
    delay: 10
    confirm: true
'''

RETURN = '''
message:
  description: Reboot operation result
  returned: on success
  type: str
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


def reboot_device(host, port, token, delay):
    """Reboot the device."""
    url = f"https://{host}:{port}/api/v1/device_reboot"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'deviceReboot': {
            'afterSecs': delay
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to initiate reboot: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        delay=dict(type='int', default=2, choices=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]),
        confirm=dict(type='bool', default=False),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    delay = module.params['delay']
    confirm = module.params['confirm']

    # Require explicit confirmation for reboot operation
    if not confirm:
        module.fail_json(msg="Reboot operation requires confirm=true. This is a BLOCKING operation that will disconnect the switch.")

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

        if module.check_mode:
            module.exit_json(
                changed=True,
                message=f"Would reboot device in {delay} seconds (check mode)"
            )

        # Initiate reboot
        result = reboot_device(host, port_num, token, delay)

        module.exit_json(
            changed=True,
            message=f"Device reboot initiated. Switch will reboot in {delay} seconds and be unavailable for 2-5 minutes.",
            result=result
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
