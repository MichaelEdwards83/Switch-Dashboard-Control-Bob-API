#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 Forwarding Database (FDB) management.

This module manages the forwarding database (FDB) entries and statistics.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_fdb
author: Ready-1
short_description: Manage Forwarding Database (FDB) on Netgear M4300 switches
description:
  - This module manages the forwarding database (FDB) entries and statistics on Netgear M4300 switches.
  - It can display FDB statistics, show learned MAC addresses, and clear dynamic entries.
options:
  state:
    description:
      - Desired state of the FDB operation.
    type: str
    choices: [gathered, cleared]
    default: gathered
  mac_address:
    description:
      - Specific MAC address to remove (optional, for clearing specific entries).
    type: str
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Use state=gathered to retrieve FDB statistics and entries.
  - Use state=cleared to reset FDB statistics or remove specific MAC entries.
'''

EXAMPLES = '''
- name: Get FDB statistics
  netgear.m4300.m4300_fdb:
    state: gathered

- name: Clear FDB statistics
  netgear.m4300.m4300_fdb:
    state: cleared

- name: Remove specific MAC address from FDB
  netgear.m4300.m4300_fdb:
    state: cleared
    mac_address: aa:bb:cc:dd:ee:ff
'''

RETURN = '''
fdb_stats:
  description: FDB statistics
  returned: when state is gathered
  type: dict
fdb_entries:
  description: FDB entries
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


def get_fdb_stats(host, port, token):
    """Get FDB statistics."""
    url = f"https://{host}:{port}/api/v1/fdb_stats"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('fdb_stats', {})
    except Exception:
        return {}


def get_fdb_entries(host, port, token):
    """Get FDB entries."""
    url = f"https://{host}:{port}/api/v1/fdbs"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('fdb_stats', [])
    except Exception:
        return []


def clear_fdb_stats(host, port, token):
    """Clear FDB statistics."""
    url = f"https://{host}:{port}/api/v1/fdb_stats"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'fdb_stats': {
            'greatestTableEntriesReset': True
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to clear FDB stats: {str(e)}")


def remove_fdb_entry(host, port, token, mac_address):
    """Remove specific FDB entry."""
    url = f"https://{host}:{port}/api/v1/fdbs"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'mac': mac_address}

    try:
        response = requests.delete(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to remove FDB entry: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['gathered', 'cleared'], default='gathered'),
        mac_address=dict(type='str'),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']
    mac_address = module.params['mac_address']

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
            # Gather FDB information
            fdb_stats = get_fdb_stats(host, port_num, token)
            fdb_entries = get_fdb_entries(host, port_num, token)

            module.exit_json(
                changed=False,
                fdb_stats=fdb_stats,
                fdb_entries=fdb_entries
            )

        elif state == 'cleared':
            if mac_address:
                # Remove specific MAC entry
                result = remove_fdb_entry(host, port_num, token, mac_address)
                module.exit_json(
                    changed=True,
                    result=result,
                    message=f"Removed MAC address {mac_address} from FDB"
                )
            else:
                # Clear FDB statistics
                result = clear_fdb_stats(host, port_num, token)
                module.exit_json(
                    changed=True,
                    result=result,
                    message="Cleared FDB statistics"
                )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
