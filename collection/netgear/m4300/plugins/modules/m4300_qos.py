#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 QoS/CoS management.

This module manages Quality of Service (QoS) and Class of Service (CoS) settings
including trust modes, queue mapping, and priority configurations.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_qos
author: Ready-1
short_description: Manage QoS/CoS settings on Netgear M4300 switches
description:
  - This module manages Quality of Service (QoS) and Class of Service (CoS) settings.
  - It can configure CoS trust modes, queue mappings, and priority settings.
options:
  state:
    description:
      - Desired state of the QoS configuration.
    type: str
    choices: [present, gathered]
    default: present
  cos_trust:
    description:
      - CoS trust configuration for mapping priorities to queues.
    type: dict
    suboptions:
      trust_mode:
        description:
          - Trust mode for CoS (cos, dscp, or none).
        type: str
        choices: [cos, dscp, none]
        default: cos
      priority_map:
        description:
          - Priority to queue mapping (0-7 priorities to queue numbers).
        type: dict
        default:
          0: 0
          1: 1
          2: 0
          3: 1
          4: 2
          5: 2
          6: 3
          7: 3
  cos_queues:
    description:
      - CoS queue configuration.
    type: list
    elements: dict
    suboptions:
      queue_id:
        description:
          - Queue ID (0-7).
        type: int
        required: true
      min_bandwidth:
        description:
          - Minimum bandwidth percentage (0-100).
        type: int
        default: 0
      max_bandwidth:
        description:
          - Maximum bandwidth percentage (0-100).
        type: int
        default: 100
      priority:
        description:
          - Queue priority (0-7, higher numbers = higher priority).
        type: int
        default: 0
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Configure CoS trust with default priority mapping
  netgear.m4300.m4300_qos:
    cos_trust:
      trust_mode: cos
    state: present

- name: Set custom priority to queue mapping
  netgear.m4300.m4300_qos:
    cos_trust:
      priority_map:
        0: 0
        1: 0
        2: 1
        3: 1
        4: 2
        5: 3
        6: 3
        7: 3
    state: present

- name: Configure QoS queues with bandwidth limits
  netgear.m4300.m4300_qos:
    cos_queues:
      - queue_id: 0
        min_bandwidth: 10
        max_bandwidth: 30
        priority: 0
      - queue_id: 1
        min_bandwidth: 20
        max_bandwidth: 40
        priority: 1
      - queue_id: 2
        min_bandwidth: 30
        max_bandwidth: 50
        priority: 2
    state: present

- name: Gather current QoS configuration
  netgear.m4300.m4300_qos:
    state: gathered
'''

RETURN = '''
qos:
  description: QoS/CoS configuration information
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


def get_cos_trust(host, port, token):
    """Get CoS trust configuration."""
    url = f"https://{host}:{port}/api/v1/costrust"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('costrust', [])
    except Exception:
        return []


def get_cos_queue_config(host, port, token):
    """Get CoS queue configuration."""
    url = f"https://{host}:{port}/api/v1/cos_queue_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('cos_queue_config', [])
    except Exception:
        return []


def set_cos_trust(host, port, token, trust_config):
    """Set CoS trust configuration."""
    url = f"https://{host}:{port}/api/v1/costrust"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    # Build priority mapping array
    priority_map = trust_config.get('priority_map', {
        0: 0, 1: 1, 2: 0, 3: 1, 4: 0, 5: 2, 6: 2, 7: 3
    })

    payload = {
        'costrust': []
    }

    for priority in range(8):
        queue_map = priority_map.get(priority, 0)
        payload['costrust'].append({
            'priority': priority,
            'queuemap': queue_map
        })

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set CoS trust: {str(e)}")


def set_cos_queue_config(host, port, token, queue_config):
    """Set CoS queue configuration."""
    url = f"https://{host}:{port}/api/v1/cos_queue_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'cos_queue_config': queue_config
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set CoS queue config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'gathered'], default='present'),
        cos_trust=dict(
            type='dict',
            options=dict(
                trust_mode=dict(type='str', choices=['cos', 'dscp', 'none'], default='cos'),
                priority_map=dict(
                    type='dict',
                    default={
                        0: 0, 1: 1, 2: 0, 3: 1, 4: 0, 5: 2, 6: 2, 7: 3
                    }
                )
            )
        ),
        cos_queues=dict(
            type='list',
            elements='dict',
            options=dict(
                queue_id=dict(type='int', required=True),
                min_bandwidth=dict(type='int', default=0),
                max_bandwidth=dict(type='int', default=100),
                priority=dict(type='int', default=0)
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']
    cos_trust = module.params['cos_trust']
    cos_queues = module.params['cos_queues']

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
            # Gather current QoS configuration
            trust_config = get_cos_trust(host, port_num, token)
            queue_config = get_cos_queue_config(host, port_num, token)
            module.exit_json(
                changed=False,
                qos={
                    'cos_trust': trust_config,
                    'cos_queues': queue_config
                }
            )

        elif state == 'present':
            # Apply QoS configuration
            if cos_trust:
                if not module.check_mode:
                    set_cos_trust(host, port_num, token, cos_trust)
                commands.append('cos_trust')
                changed = True

            if cos_queues:
                # Convert to API format
                api_queues = []
                for queue in cos_queues:
                    api_queues.append({
                        'queue_id': queue['queue_id'],
                        'min_bandwidth': queue['min_bandwidth'],
                        'max_bandwidth': queue['max_bandwidth'],
                        'priority': queue['priority']
                    })

                if not module.check_mode:
                    set_cos_queue_config(host, port_num, token, api_queues)
                commands.append('cos_queues')
                changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
