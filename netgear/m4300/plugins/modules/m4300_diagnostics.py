#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 diagnostic operations.

This module provides diagnostic capabilities including ping, traceroute, and cable testing.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_diagnostics
author: Ready-1
short_description: Run diagnostic tests on Netgear M4300 switches
description:
  - This module runs diagnostic tests including ping, traceroute, and cable testing.
  - It can perform connectivity tests and physical cable diagnostics.
options:
  test_type:
    description:
      - Type of diagnostic test to run.
    type: str
    choices: [ping, traceroute, cable_test]
    required: true
  target:
    description:
      - Target for ping/traceroute tests (hostname or IP address).
    type: str
  port:
    description:
      - Port number for cable testing.
    type: int
  count:
    description:
      - Number of ping packets to send.
    type: int
    default: 3
  size:
    description:
      - Size of ping packets in bytes.
    type: int
    default: 64
  timeout:
    description:
      - Timeout for ping/traceroute operations in seconds.
    type: int
    default: 60
  ip_version:
    description:
      - IP version for ping/traceroute.
    type: int
    choices: [4, 6]
    default: 4
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Ping and traceroute tests are asynchronous - use status checking for results.
  - Cable testing requires physical port access and may take time to complete.
'''

EXAMPLES = '''
- name: Run ping test
  netgear.m4300.m4300_diagnostics:
    test_type: ping
    target: 8.8.8.8
    count: 5
    timeout: 30

- name: Run traceroute
  netgear.m4300.m4300_diagnostics:
    test_type: traceroute
    target: www.google.com
    ip_version: 4

- name: Test cable on port 1
  netgear.m4300.m4300_diagnostics:
    test_type: cable_test
    port: 1
'''

RETURN = '''
result:
  description: Diagnostic test results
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


def start_ping_test(host, port, token, ping_config):
    """Start a ping test."""
    url = f"https://{host}:{port}/api/v1/ping_test_start"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'pingTest': {
            'action': 1,  # Start
            'ipVersion': ping_config.get('ip_version', 4),
            'host': ping_config['target'],
            'count': ping_config.get('count', 3),
            'size': ping_config.get('size', 64),
            'timeout': ping_config.get('timeout', 60),
            'interval': 1  # Fixed interval for now
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to start ping test: {str(e)}")


def get_ping_status(host, port, token):
    """Get ping test status."""
    url = f"https://{host}:{port}/api/v1/ping_test_status"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {"pingTestStatus": {"state": 2, "pingMsg": "Test not running or completed"}}


def start_traceroute(host, port, token, traceroute_config):
    """Start a traceroute test."""
    url = f"https://{host}:{port}/api/v1/traceroute_start"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'tracerouteStart': {
            'action': 1,  # Start
            'host': traceroute_config['target'],
            'size': 38,  # Fixed size
            'ipVersion': traceroute_config.get('ip_version', 4),
            'initTTL': 1,
            'maxTTL': 30,
            'port': 33434,
            'nQueries': 3,
            'wait': 3
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to start traceroute: {str(e)}")


def get_traceroute_status(host, port, token):
    """Get traceroute status."""
    url = f"https://{host}:{port}/api/v1/traceroute_status"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {"tracerouteInfo": {"state": 2, "tracerouteMsg": "Test not running or completed"}}


def run_cable_test(host, port, token, cable_config):
    """Run cable test on a port."""
    url = f"https://{host}:{port}/api/v1/device_cable_test"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'portid': cable_config['port']}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to run cable test: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        test_type=dict(type='str', choices=['ping', 'traceroute', 'cable_test'], required=True),
        target=dict(type='str'),
        port=dict(type='int'),
        count=dict(type='int', default=3),
        size=dict(type='int', default=64),
        timeout=dict(type='int', default=60),
        ip_version=dict(type='int', choices=[4, 6], default=4),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    test_type = module.params['test_type']
    target = module.params['target']
    port_num = module.params['port']
    count = module.params['count']
    size = module.params['size']
    timeout = module.params['timeout']
    ip_version = module.params['ip_version']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port_num_api = connection.get_option('port') or 8443

    # For now, hardcode credentials - in production, get from connection or module params
    username = 'admin'
    password = 'password'

    try:
        # Login and get token
        token = login_to_switch(host, port_num_api, username, password)

        if test_type == 'ping':
            if not target:
                module.fail_json(msg="target is required for ping test")

            ping_config = {
                'target': target,
                'count': count,
                'size': size,
                'timeout': timeout,
                'ip_version': ip_version
            }

            # Start ping test
            start_result = start_ping_test(host, port_num_api, token, ping_config)

            # Wait a bit and get status
            time.sleep(2)
            status_result = get_ping_status(host, port_num_api, token)

            module.exit_json(
                changed=True,
                result={
                    'test_type': 'ping',
                    'target': target,
                    'start_result': start_result,
                    'status': status_result
                }
            )

        elif test_type == 'traceroute':
            if not target:
                module.fail_json(msg="target is required for traceroute test")

            traceroute_config = {
                'target': target,
                'ip_version': ip_version
            }

            # Start traceroute
            start_result = start_traceroute(host, port_num_api, token, traceroute_config)

            # Wait and get status
            time.sleep(5)
            status_result = get_traceroute_status(host, port_num_api, token)

            module.exit_json(
                changed=True,
                result={
                    'test_type': 'traceroute',
                    'target': target,
                    'start_result': start_result,
                    'status': status_result
                }
            )

        elif test_type == 'cable_test':
            if port_num is None:
                module.fail_json(msg="port is required for cable test")

            cable_config = {'port': port_num}
            result = run_cable_test(host, port_num_api, token, cable_config)

            module.exit_json(
                changed=False,
                result={
                    'test_type': 'cable_test',
                    'port': port_num,
                    'cable_test_result': result
                }
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
