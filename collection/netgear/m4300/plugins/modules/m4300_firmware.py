#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 firmware management.

This module manages firmware images and updates on Netgear M4300 switches.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_firmware
author: Ready-1
short_description: Manage firmware on Netgear M4300 switches
description:
  - This module manages firmware images and updates on Netgear M4300 switches.
  - It can display current firmware status and switch between images.
options:
  state:
    description:
      - Desired state of the firmware operation.
    type: str
    choices: [gathered, present]
    default: gathered
  active_image:
    description:
      - Which firmware image to set as active (1 or 2).
    type: int
    choices: [1, 2]
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Firmware switching requires appropriate permissions and may require reboot.
  - Use state=gathered to retrieve current firmware information.
'''

EXAMPLES = '''
- name: Get current firmware status
  netgear.m4300.m4300_firmware:
    state: gathered

- name: Switch to firmware image 2
  netgear.m4300.m4300_firmware:
    active_image: 2
    state: present
'''

RETURN = '''
firmware_info:
  description: Firmware information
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


def get_firmware_status(host, port, token):
    """Get firmware status information."""
    url = f"https://{host}:{port}/api/v1/dual_image_status"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('dualImageStatus', {})
    except Exception:
        return {}


def get_active_image(host, port, token):
    """Get active firmware image."""
    url = f"https://{host}:{port}/api/v1/active_image"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('active_image', {})
    except Exception:
        return {}


def set_active_image(host, port, token, image_number):
    """Set active firmware image."""
    url = f"https://{host}:{port}/api/v1/active_image"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'active_image': {
            'label': f'image{image_number}'
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set active image: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['gathered', 'present'], default='gathered'),
        active_image=dict(type='int', choices=[1, 2]),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ('state', 'present', ['active_image']),
        ],
        supports_check_mode=True
    )

    state = module.params['state']
    active_image = module.params['active_image']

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
            # Gather firmware information
            firmware_status = get_firmware_status(host, port_num, token)
            active_img = get_active_image(host, port_num, token)

            module.exit_json(
                changed=False,
                firmware_info={
                    'dual_image_status': firmware_status,
                    'active_image': active_img
                }
            )

        elif state == 'present':
            # Set active firmware image
            if not module.check_mode:
                result = set_active_image(host, port_num, token, active_image)
                module.exit_json(
                    changed=True,
                    result=result,
                    message=f"Active firmware image set to {active_image}"
                )
            else:
                module.exit_json(
                    changed=True,
                    message=f"Would set active firmware image to {active_image}"
                )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
