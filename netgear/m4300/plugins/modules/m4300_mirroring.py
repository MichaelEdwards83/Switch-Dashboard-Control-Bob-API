#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 port mirroring (SPAN) management.

This module manages port mirroring sessions for traffic analysis and monitoring.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_mirroring
author: Ready-1
short_description: Manage port mirroring (SPAN) on Netgear M4300 switches
description:
  - This module manages port mirroring (SPAN) sessions on Netgear M4300 switches.
  - It can configure traffic mirroring for network analysis and monitoring.
options:
  session_num:
    description:
      - Port mirroring session number (1-4).
    type: int
    required: true
  state:
    description:
      - Desired state of the mirroring session.
    type: str
    choices: [present, absent, gathered]
    default: present
  session_mode:
    description:
      - Enable/disable the mirroring session.
    type: bool
    default: false
  dest_port:
    description:
      - Destination port for mirrored traffic (0 = no destination).
    type: int
    default: 0
  source_ports:
    description:
      - Source ports and their mirroring directions.
    type: list
    elements: dict
    suboptions:
      port:
        description:
          - Source port number.
        type: int
        required: true
      direction:
        description:
          - Mirroring direction for this port.
        type: str
        choices: [ingress, egress, bidirectional]
        default: bidirectional
    default: []
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Session numbers range from 1 to 4.
  - Destination port 0 disables the mirroring session.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Create a port mirroring session
  netgear.m4300.m4300_mirroring:
    session_num: 1
    session_mode: true
    dest_port: 10
    source_ports:
      - port: 1
        direction: bidirectional
      - port: 2
        direction: ingress
    state: present

- name: Mirror only ingress traffic from multiple ports
  netgear.m4300.m4300_mirroring:
    session_num: 2
    session_mode: true
    dest_port: 20
    source_ports:
      - port: 3
        direction: ingress
      - port: 4
        direction: ingress
    state: present

- name: Disable a mirroring session
  netgear.m4300.m4300_mirroring:
    session_num: 1
    session_mode: false
    state: present

- name: Remove a mirroring session
  netgear.m4300.m4300_mirroring:
    session_num: 1
    state: absent

- name: Gather mirroring session configuration
  netgear.m4300.m4300_mirroring:
    session_num: 1
    state: gathered
'''

RETURN = '''
mirroring:
  description: Port mirroring configuration information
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


def get_mirroring_config(host, port, token, session_num):
    """Get port mirroring configuration."""
    url = f"https://{host}:{port}/api/v1/sw_portmirroring"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'sessionNum': session_num}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('switchRstpPortConfig', {})
    except Exception:
        return {}


def set_mirroring_config(host, port, token, mirroring_config):
    """Set port mirroring configuration."""
    url = f"https://{host}:{port}/api/v1/sw_portmirroring"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    # Convert source ports to API format
    source_ports = []
    for src_port in mirroring_config['source_ports']:
        # Map direction strings to API values
        direction_map = {
            'bidirectional': 1,
            'ingress': 2,
            'egress': 3
        }

        source_ports.append({
            'intfType': 0,  # Physical port
            'intfNum': src_port['port'],
            'direction': direction_map.get(src_port['direction'], 1)
        })

    payload = {
        'switchRstpPortConfig': {
            'sessionNum': mirroring_config['session_num'],
            'sessionMode': mirroring_config['session_mode'],
            'destPort': mirroring_config['dest_port'],
            'srcPort': source_ports
        }
    }

    params = {'sessionNum': mirroring_config['session_num']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set mirroring config: {str(e)}")


def delete_mirroring_session(host, port, token, session_num):
    """Delete a port mirroring session."""
    url = f"https://{host}:{port}/api/v1/sw_portmirroring"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'sessionNum': session_num}

    try:
        response = requests.delete(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to delete mirroring session: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        session_num=dict(type='int', required=True),
        state=dict(type='str', choices=['present', 'absent', 'gathered'], default='present'),
        session_mode=dict(type='bool', default=False),
        dest_port=dict(type='int', default=0),
        source_ports=dict(
            type='list',
            elements='dict',
            options=dict(
                port=dict(type='int', required=True),
                direction=dict(type='str', choices=['ingress', 'egress', 'bidirectional'], default='bidirectional')
            ),
            default=[]
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    session_num = module.params['session_num']
    state = module.params['state']
    session_mode = module.params['session_mode']
    dest_port = module.params['dest_port']
    source_ports = module.params['source_ports']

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
            # Gather current mirroring configuration
            mirroring_config = get_mirroring_config(host, port_num, token, session_num)
            module.exit_json(
                changed=False,
                mirroring=mirroring_config
            )

        elif state == 'present':
            # Apply mirroring configuration
            mirroring_config = {
                'session_num': session_num,
                'session_mode': session_mode,
                'dest_port': dest_port,
                'source_ports': source_ports
            }

            if not module.check_mode:
                set_mirroring_config(host, port_num, token, mirroring_config)
            commands.append(f'mirroring_config_{session_num}')
            changed = True

        elif state == 'absent':
            # Remove mirroring session
            if not module.check_mode:
                delete_mirroring_session(host, port_num, token, session_num)
            commands.append(f'mirroring_delete_{session_num}')
            changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
