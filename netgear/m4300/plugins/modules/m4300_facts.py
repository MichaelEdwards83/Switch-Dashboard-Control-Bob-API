#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for gathering facts from Netgear M4300 switches.

This module retrieves device information, status, and configuration facts.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_facts
author: Ready-1
short_description: Gather facts from Netgear M4300 switches
description:
  - This module gathers various facts from Netgear M4300 switches via REST API.
  - Facts include device information, firmware status, LLDP neighbors, and more.
options:
  gather_subset:
    description:
      - Which facts to gather. Use 'all' for all facts, or specify individual fact types.
    type: list
    elements: str
    choices: ['all', 'device_info', 'lldp_neighbors', 'firmware_status']
    default: ['all']
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Facts are returned in the 'ansible_facts' key for use by other modules.
'''

EXAMPLES = '''
- name: Gather all facts from M4300 switch
  netgear.m4300.m4300_facts:
    gather_subset: all

- name: Gather only device info
  netgear.m4300.m4300_facts:
    gather_subset:
      - device_info

- name: Gather device info and LLDP neighbors
  netgear.m4300.m4300_facts:
    gather_subset:
      - device_info
      - lldp_neighbors
'''

RETURN = '''
ansible_facts:
  description: Facts gathered from the M4300 switch
  returned: always
  type: dict
  contains:
    m4300_device_info:
      description: Basic device information
      type: dict
    m4300_lldp_neighbors:
      description: LLDP neighbor information
      type: list
    m4300_firmware_status:
      description: Firmware image status
      type: dict
'''

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.connection import Connection
from ansible.module_utils._text import to_text
import json
import requests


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


def get_device_info(host, port, token):
    """Get device information."""
    url = f"https://{host}:{port}/api/v1/device_info"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('deviceInfo', {})
    except Exception as e:
        return {}


def get_lldp_neighbors(host, port, token):
    """Get LLDP remote device information."""
    url = f"https://{host}:{port}/api/v1/lldp_remote_devices"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('lldp_remote_devices', [])
    except Exception:
        return []


def get_firmware_status(host, port, token):
    """Get firmware status."""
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


def main():
    """Main module execution."""
    argument_spec = dict(
        gather_subset=dict(
            type='list',
            elements='str',
            choices=['all', 'device_info', 'lldp_neighbors', 'firmware_status'],
            default=['all']
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    gather_subset = module.params['gather_subset']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port = connection.get_option('port') or 8443

    # For now, hardcode credentials - in production, get from connection or module params
    username = 'admin'
    password = 'password'

    # Login and get token
    try:
        token = login_to_switch(host, port, username, password)
    except Exception as e:
        module.fail_json(msg=f"Authentication failed: {str(e)}")

    facts = {}

    # Determine what to gather
    if 'all' in gather_subset:
        gather_list = ['device_info', 'lldp_neighbors', 'firmware_status']
    else:
        gather_list = gather_subset

    # Gather facts
    if 'device_info' in gather_list:
        facts['m4300_device_info'] = get_device_info(host, port, token)

    if 'lldp_neighbors' in gather_list:
        facts['m4300_lldp_neighbors'] = get_lldp_neighbors(host, port, token)

    if 'firmware_status' in gather_list:
        facts['m4300_firmware_status'] = get_firmware_status(host, port, token)

    module.exit_json(
        changed=False,
        ansible_facts=facts,
        gathered_facts=facts
    )


if __name__ == '__main__':
    main()
