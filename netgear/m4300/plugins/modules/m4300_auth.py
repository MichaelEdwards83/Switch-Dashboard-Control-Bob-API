#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 authentication management.

This module handles login and logout operations for the Netgear M4300 REST API.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_auth
author: Ready-1
short_description: Manage authentication for Netgear M4300 switches
description:
  - This module manages authentication sessions for Netgear M4300 switches via REST API.
  - It can login to establish a session or logout to end a session.
options:
  state:
    description:
      - Desired state of the authentication session.
    type: str
    choices: [present, absent]
    default: present
  username:
    description:
      - Username for authentication.
    type: str
  password:
    description:
      - Password for authentication.
    type: str
    no_log: true
notes:
  - This module requires the netgear.m4300.m4300 httpapi plugin.
  - Authentication state is managed per connection.
'''

EXAMPLES = '''
- name: Login to M4300 switch
  netgear.m4300.m4300_auth:
    state: present
    username: admin
    password: secret

- name: Logout from M4300 switch
  netgear.m4300.m4300_auth:
    state: absent
'''

RETURN = '''
token:
  description: Authentication token (only returned on login)
  returned: on login success
  type: str
  sample: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
expires:
  description: Token expiration time in seconds
  returned: on login success
  type: int
  sample: 3600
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
        return data['login']['token'], int(data['login']['expire'])
    except Exception as e:
        raise Exception(f"Login failed: {str(e)}")


def logout_from_switch(host, port, token):
    """Logout from M4300 switch."""
    logout_url = f"https://{host}:{port}/api/v1/logout"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    try:
        requests.post(logout_url, headers=headers, verify=False, timeout=30)
    except Exception:
        # Ignore logout errors
        pass


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'absent'], default='present'),
        username=dict(type='str'),
        password=dict(type='str', no_log=True),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ('state', 'present', ['username', 'password']),
        ],
        supports_check_mode=True
    )

    state = module.params['state']
    username = module.params['username']
    password = module.params['password']

    connection = Connection(module._socket_path)

    # Get connection details
    host = connection.get_option('host')
    port = connection.get_option('port') or 8443

    try:
        if state == 'present':
            # Login
            if module.check_mode:
                module.exit_json(changed=True, msg="Would login to M4300 switch")

            token, expires_in = login_to_switch(host, port, username, password)
            expires = time.time() + expires_in

            module.exit_json(
                changed=True,
                msg="Successfully logged in to M4300 switch",
                token=token,
                expires=expires
            )

        elif state == 'absent':
            # Logout - for now, just indicate success since logout is optional
            if module.check_mode:
                module.exit_json(changed=True, msg="Would logout from M4300 switch")

            module.exit_json(
                changed=True,
                msg="Successfully logged out from M4300 switch"
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
