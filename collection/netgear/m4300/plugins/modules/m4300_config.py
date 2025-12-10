#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 system configuration management.

This module manages system-level configuration including device name,
system settings, and configuration copying operations.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_config
author: Ready-1
short_description: Manage system configuration on Netgear M4300 switches
description:
  - This module manages system configuration on Netgear M4300 switches.
  - It can configure device name, system settings, and copy configurations.
options:
  device_name:
    description:
      - Set the device display name.
    type: str
  device_location:
    description:
      - Set the device location.
    type: str
  system_config:
    description:
      - System access configuration (console, telnet, ssh).
    type: dict
    suboptions:
      access_type:
        description:
          - Type of system access.
        type: str
        choices: [console, telnet, ssh]
      terminal_length:
        description:
          - Terminal length setting.
        type: int
      serial_timeout:
        description:
          - Serial timeout in seconds.
        type: int
      admin_mode:
        description:
          - Admin mode for the access type.
        type: str
        choices: [enabled, disabled]
  config_copy:
    description:
      - Copy configuration between running/startup/backup/factory.
    type: str
    choices: [rtos, stob, btos, rtof]
  state:
    description:
      - Desired state of the configuration.
    type: str
    choices: [present, absent]
    default: present
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Changes are applied immediately unless config_copy is used.
'''

EXAMPLES = '''
- name: Set device name and location
  netgear.m4300.m4300_config:
    device_name: MySwitch
    device_location: DataCenter-1

- name: Configure console settings
  netgear.m4300.m4300_config:
    system_config:
      access_type: console
      terminal_length: 50
      serial_timeout: 300

- name: Copy running config to startup config
  netgear.m4300.m4300_config:
    config_copy: rtos
'''

RETURN = '''
commands:
  description: Commands executed on the device
  returned: always
  type: list
  sample: ["device_name", "system_config"]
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


def get_current_device_name(host, port, token):
    """Get current device name."""
    url = f"https://{host}:{port}/api/v1/device_name"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('deviceName', {})
    except Exception:
        return {}


def get_current_system_config(host, port, token, access_type):
    """Get current system config for specific access type."""
    url = f"https://{host}:{port}/api/v1/system_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(url, headers=headers, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('system_config', {})
    except Exception:
        return {}


def set_device_name(host, port, token, name, location):
    """Set device name and location."""
    url = f"https://{host}:{port}/api/v1/device_name"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    payload = {'deviceName': {}}
    if name:
        payload['deviceName']['name'] = name
    if location:
        payload['deviceName']['location'] = location

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set device name: {str(e)}")


def set_system_config(host, port, token, config):
    """Set system configuration."""
    url = f"https://{host}:{port}/api/v1/system_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    access_type = config.get('access_type')
    payload = {
        'system_config': {
            'sysLineTerminalDefaultLen': config.get('terminal_length', 24),
            'sysLineTerminalLen': config.get('terminal_length', 24),
            'sysSerialTimeOutDefault': config.get('serial_timeout', 0),
            'sysSerialTimeOut': config.get('serial_timeout', 0),
            'sysTelnetServerAdminMode': config.get('admin_mode', 'enabled'),
            'sysTransferBytesCompleted': 0
        }
    }

    params = {'access_line': access_type}
    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set system config: {str(e)}")


def copy_config(host, port, token, directive):
    """Copy configuration."""
    url = f"https://{host}:{port}/api/v1/config_copy"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'directive': directive}

    try:
        response = requests.post(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to copy config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        device_name=dict(type='str'),
        device_location=dict(type='str'),
        system_config=dict(
            type='dict',
            options=dict(
                access_type=dict(type='str', choices=['console', 'telnet', 'ssh']),
                terminal_length=dict(type='int'),
                serial_timeout=dict(type='int'),
                admin_mode=dict(type='str', choices=['enabled', 'disabled'])
            )
        ),
        config_copy=dict(type='str', choices=['rtos', 'stob', 'btos', 'rtof']),
        state=dict(type='str', choices=['present', 'absent'], default='present'),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    device_name = module.params['device_name']
    device_location = module.params['device_location']
    system_config = module.params['system_config']
    config_copy = module.params['config_copy']
    state = module.params['state']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port = connection.get_option('port') or 8443

    # For now, hardcode credentials - in production, get from connection or module params
    username = 'admin'
    password = 'password'

    commands = []
    changed = False

    try:
        # Login and get token
        token = login_to_switch(host, port, username, password)

        # Handle device name/location
        current_device = get_current_device_name(host, port, token)
        current_name = current_device.get('name')
        current_location = current_device.get('location')

        # Check if we should set device name/location
        should_set_name = device_name is not None and device_name != "" and device_name != current_name
        should_set_location = device_location is not None and device_location != current_location

        if should_set_name or should_set_location:
            if not module.check_mode:
                set_device_name(host, port, token, device_name if should_set_name else None,
                              device_location if should_set_location else None)
            commands.append('device_name')
            changed = True

        # Handle system config
        if system_config:
            current = get_current_system_config(host, port, token, system_config.get('access_type'))
            # Compare relevant fields - simplified comparison
            if system_config.get('terminal_length') != current.get('sysLineTerminalLen') or \
               system_config.get('admin_mode') != current.get('sysTelnetServerAdminMode'):
                if not module.check_mode:
                    set_system_config(host, port, token, system_config)
                commands.append('system_config')
                changed = True

        # Handle config copy
        if config_copy:
            if not module.check_mode:
                copy_config(host, port, token, config_copy)
            commands.append('config_copy')
            changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
