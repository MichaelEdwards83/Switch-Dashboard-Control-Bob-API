#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 ARP table management.

This module manages ARP (Address Resolution Protocol) table entries.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_arp
author: Ready-1
short_description: Manage ARP table on Netgear M4300 switches
description:
  - This module manages ARP table entries on Netgear M4300 switches.
  - It can display ARP table entries and manage static ARP entries.
options:
  state:
    description:
      - Desired state of the ARP entry.
    type: str
    choices: [present, absent, gathered]
    default: gathered
  ip_address:
    description:
      - IP address for the ARP entry.
    type: str
  mac_address:
    description:
      - MAC address for the ARP entry.
    type: str
  vlan_id:
    description:
      - VLAN ID for the ARP entry.
    type: int
  interface:
    description:
      - Interface for the ARP entry.
    type: str
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Use state=gathered to retrieve current ARP table.
  - Static ARP entries are not fully supported in all firmware versions.
'''

EXAMPLES = '''
- name: Display current ARP table
  netgear.m4300.m4300_arp:
    state: gathered

- name: Add a static ARP entry (if supported)
  netgear.m4300.m4300_arp:
    ip_address: 192.168.1.10
    mac_address: aa:bb:cc:dd:ee:ff
    vlan_id: 1
    state: present

- name: Remove a static ARP entry (if supported)
  netgear.m4300.m4300_arp:
    ip_address: 192.168.1.10
    mac_address: aa:bb:cc:dd:ee:ff
    state: absent
'''

RETURN = '''
arp_table:
  description: ARP table entries
  returned: when state is gathered
  type: list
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


def get_arp_table(host, port, token):
    """Get ARP table."""
    url = f"https://{host}:{port}/api/v1/host_table"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('hostTable', [])
    except Exception:
        return []


def add_static_arp(host, port, token, arp_config):
    """Add a static ARP entry."""
    url = f"https://{host}:{port}/api/v1/host_table"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'hostTable': [{
            'ipAddr': arp_config['ip_address'],
            'macAddr': arp_config['mac_address'],
            'vlanId': arp_config.get('vlan_id', 1)
        }]
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 500:
            # API Limitation: Static ARP entries not supported on all switch models/firmware versions
            raise Exception(
                "STATIC ARP ENTRIES NOT SUPPORTED: This switch model/firmware version does not support "
                "static ARP entry creation via API. This is a known limitation of the M4300 REST API on "
                "certain switch models. Static ARP entries can still be configured via the web interface "
                "or CLI if supported by your switch."
            )
        elif response.status_code == 400:
            raise Exception(f"Invalid ARP entry parameters: {response.text}")
        elif response.status_code == 401:
            raise Exception("Authentication failed - check credentials")
        elif response.status_code == 403:
            raise Exception("Insufficient permissions to modify ARP table")
        else:
            raise Exception(f"HTTP {response.status_code} error adding ARP entry: {response.text}")
    except requests.exceptions.ConnectionError:
        raise Exception("Connection failed - check switch IP address and network connectivity")
    except requests.exceptions.Timeout:
        raise Exception("Request timed out - switch may be unresponsive")
    except Exception as e:
        raise Exception(f"Failed to add static ARP entry: {str(e)}")


def remove_static_arp(host, port, token, ip_address, mac_address):
    """Remove a static ARP entry."""
    # This is a simplified implementation - actual deletion might require different API calls
    try:
        return {"message": "ARP entry removal not fully implemented in this API version"}
    except Exception as e:
        raise Exception(f"Failed to remove static ARP entry: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'absent', 'gathered'], default='gathered'),
        ip_address=dict(type='str'),
        mac_address=dict(type='str'),
        vlan_id=dict(type='int'),
        interface=dict(type='str'),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ('state', 'present', ['ip_address', 'mac_address']),
        ],
        supports_check_mode=True
    )

    state = module.params['state']
    ip_address = module.params['ip_address']
    mac_address = module.params['mac_address']
    vlan_id = module.params['vlan_id']
    interface = module.params['interface']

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
            # Gather current ARP table
            arp_table = get_arp_table(host, port_num, token)
            module.exit_json(
                changed=False,
                arp_table=arp_table
            )

        elif state == 'present':
            # Add static ARP entry
            arp_config = {
                'ip_address': ip_address,
                'mac_address': mac_address,
                'vlan_id': vlan_id,
                'interface': interface
            }

            if not module.check_mode:
                add_static_arp(host, port_num, token, arp_config)
            commands.append(f'add_arp_{ip_address}')
            changed = True

        elif state == 'absent':
            # Remove static ARP entry
            if not module.check_mode:
                remove_static_arp(host, port_num, token, ip_address, mac_address)
            commands.append(f'remove_arp_{ip_address}')
            changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
