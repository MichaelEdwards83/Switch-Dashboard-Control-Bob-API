#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 IGMP snooping management.

This module manages IGMP snooping configuration on Netgear M4300 switches.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_igmp
author: Ready-1
short_description: Manage IGMP snooping on Netgear M4300 switches
description:
  - This module manages IGMP snooping configuration on Netgear M4300 switches.
  - It can configure global IGMP settings and VLAN-specific snooping parameters.
options:
  state:
    description:
      - Desired state of the IGMP configuration.
    type: str
    choices: [present, gathered]
    default: present
  global_config:
    description:
      - Global IGMP snooping configuration.
    type: dict
    suboptions:
      admin_mode:
        description:
          - Enable/disable IGMP snooping globally.
        type: str
        choices: [enabled, disabled]
        default: disabled
      proxy_querier_admin_mode:
        description:
          - Enable/disable proxy querier.
        type: str
        choices: [enabled, disabled]
        default: disabled
      flood_all_unknown_port:
        description:
          - Flood unknown multicast traffic to all ports.
        type: str
        choices: [enabled, disabled]
        default: enabled
  vlan_config:
    description:
      - VLAN-specific IGMP snooping configuration.
    type: list
    elements: dict
    suboptions:
      vlan_id:
        description:
          - VLAN ID for snooping configuration.
        type: int
        required: true
      fast_leave_mode:
        description:
          - Fast leave mode for the VLAN.
        type: str
        choices: [enabled, disabled]
        default: disabled
      report_supp_mode:
        description:
          - Report suppression mode.
        type: str
        choices: [enabled, disabled]
        default: disabled
      proxy_querier_mode:
        description:
          - Proxy querier mode for the VLAN.
        type: str
        choices: [enabled, disabled]
        default: disabled
      group_membership_interval:
        description:
          - Group membership interval in seconds.
        type: int
        default: 260
      max_response_time:
        description:
          - Maximum response time in seconds.
        type: int
        default: 10
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - IGMP snooping helps reduce multicast traffic on Layer 2 networks.
  - Changes are applied immediately to the running configuration.
'''

EXAMPLES = '''
- name: Enable IGMP snooping globally
  netgear.m4300.m4300_igmp:
    global_config:
      admin_mode: enabled
      proxy_querier_admin_mode: disabled
      flood_all_unknown_port: enabled
    state: present

- name: Configure IGMP snooping for specific VLANs
  netgear.m4300.m4300_igmp:
    vlan_config:
      - vlan_id: 10
        fast_leave_mode: enabled
        report_supp_mode: disabled
        proxy_querier_mode: enabled
        group_membership_interval: 260
        max_response_time: 10
      - vlan_id: 20
        fast_leave_mode: disabled
        report_supp_mode: enabled
        proxy_querier_mode: disabled
    state: present

- name: Gather current IGMP snooping configuration
  netgear.m4300.m4300_igmp:
    state: gathered
'''

RETURN = '''
igmp_global:
  description: Global IGMP snooping configuration
  returned: when state is gathered
  type: dict
igmp_vlans:
  description: VLAN-specific IGMP snooping configuration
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


def get_igmp_global(host, port, token):
    """Get global IGMP snooping configuration."""
    url = f"https://{host}:{port}/api/v1/snooping_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'family': 'igmp'}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('snooping_config', {})
    except Exception:
        return {}


def get_igmp_vlans(host, port, token):
    """Get VLAN-specific IGMP snooping configuration."""
    url = f"https://{host}:{port}/api/v1/snooping_vlan"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'family': 'igmp'}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('snooping_vlans', [])
    except Exception:
        return []


def set_igmp_global(host, port, token, global_config):
    """Set global IGMP snooping configuration."""
    url = f"https://{host}:{port}/api/v1/snooping_config"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'snooping_config': {
            'family': 'igmp',
            'adminMode': global_config['admin_mode'],
            'proxyQuerierAdminMode': global_config['proxy_querier_admin_mode'],
            'floodAllUnknownPort': global_config['flood_all_unknown_port']
        }
    }

    params = {'family': 'igmp'}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 500:
            # API Limitation: IGMP configuration not supported on all switch models/firmware versions
            raise Exception(
                "IGMP SNOOPING NOT SUPPORTED: This switch model/firmware version does not support "
                "IGMP snooping configuration via API. This is a known limitation of the M4300 REST API on "
                "certain switch models. IGMP snooping can still be configured via the web interface "
                "or CLI if supported by your switch."
            )
        elif response.status_code == 400:
            raise Exception(f"Invalid IGMP configuration parameters: {response.text}")
        elif response.status_code == 401:
            raise Exception("Authentication failed - check credentials")
        elif response.status_code == 403:
            raise Exception("Insufficient permissions to modify IGMP configuration")
        else:
            raise Exception(f"HTTP {response.status_code} error configuring IGMP: {response.text}")
    except requests.exceptions.ConnectionError:
        raise Exception("Connection failed - check switch IP address and network connectivity")
    except requests.exceptions.Timeout:
        raise Exception("Request timed out - switch may be unresponsive")
    except Exception as e:
        raise Exception(f"Failed to set IGMP global config: {str(e)}")


def set_igmp_vlan(host, port, token, vlan_config):
    """Set VLAN-specific IGMP snooping configuration."""
    url = f"https://{host}:{port}/api/v1/snooping_vlan"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        'snooping_vlans': [{
            'vlanId': vlan_config['vlan_id'],
            'family': 'igmp',
            'fastLeaveMode': vlan_config['fast_leave_mode'],
            'vlanMode': 'enabled',  # Assuming we want to enable for this VLAN
            'reportSuppMode': vlan_config['report_supp_mode'],
            'proxyQuerierMode': vlan_config['proxy_querier_mode'],
            'groupMembershipInterval': vlan_config['group_membership_interval'],
            'maxResponseTime': vlan_config['max_response_time']
        }]
    }

    params = {'family': 'igmp'}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set IGMP VLAN config: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        state=dict(type='str', choices=['present', 'gathered'], default='present'),
        global_config=dict(
            type='dict',
            options=dict(
                admin_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled'),
                proxy_querier_admin_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled'),
                flood_all_unknown_port=dict(type='str', choices=['enabled', 'disabled'], default='enabled')
            )
        ),
        vlan_config=dict(
            type='list',
            elements='dict',
            options=dict(
                vlan_id=dict(type='int', required=True),
                fast_leave_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled'),
                report_supp_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled'),
                proxy_querier_mode=dict(type='str', choices=['enabled', 'disabled'], default='disabled'),
                group_membership_interval=dict(type='int', default=260),
                max_response_time=dict(type='int', default=10)
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    state = module.params['state']
    global_config = module.params['global_config']
    vlan_config = module.params['vlan_config']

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
            # Gather current IGMP configuration
            igmp_global = get_igmp_global(host, port_num, token)
            igmp_vlans = get_igmp_vlans(host, port_num, token)

            module.exit_json(
                changed=False,
                igmp_global=igmp_global,
                igmp_vlans=igmp_vlans
            )

        elif state == 'present':
            changed = False

            # Apply global IGMP configuration
            if global_config:
                if not module.check_mode:
                    set_igmp_global(host, port_num, token, global_config)
                changed = True

            # Apply VLAN-specific IGMP configuration
            if vlan_config:
                for vlan in vlan_config:
                    if not module.check_mode:
                        set_igmp_vlan(host, port_num, token, vlan)
                    changed = True

            module.exit_json(
                changed=changed,
                message="IGMP snooping configuration applied"
            )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
