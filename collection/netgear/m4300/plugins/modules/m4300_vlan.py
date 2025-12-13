#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible module for Netgear M4300 VLAN management.

This module manages VLAN configuration including creation, membership, and settings.
"""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: m4300_vlan
author: Ready-1
short_description: Manage VLANs on Netgear M4300 switches
description:
  - This module manages VLAN configuration on Netgear M4300 switches via REST API.
  - It can create, modify, and delete VLANs, and manage port membership.
  - Corresponds to OpenAPI endpoints /swcfg_vlan and /swcfg_vlan_membership.
options:
  vlan_id:
    description:
      - VLAN ID to manage (1-4093).
      - Corresponds to vlanId in swcfg_vlan schema.
    type: int
    required: true
    minimum: 1
    maximum: 4093
  name:
    description:
      - VLAN name.
      - Corresponds to name in swcfg_vlan schema.
    type: str
  state:
    description:
      - Desired state of the VLAN.
    type: str
    choices: [present, absent, gathered]
    default: present
  voice_vlan:
    description:
      - Enable voice VLAN.
      - Corresponds to voiceVlanState in swcfg_vlan schema.
    type: bool
    default: false
  auto_voip:
    description:
      - Enable auto VoIP.
      - Corresponds to autoVoipState in swcfg_vlan schema.
    type: bool
    default: false
  auto_video:
    description:
      - Enable auto video.
      - Corresponds to autoVideoState in swcfg_vlan schema.
    type: bool
    default: false
  igmp_snooping:
    description:
      - Enable IGMP snooping for the VLAN.
      - Corresponds to igmpState in igmpConfig of swcfg_vlan schema.
    type: bool
    default: false
  members:
    description:
      - Port membership configuration.
      - Uses /swcfg_vlan_membership endpoint.
    type: dict
    suboptions:
      ports:
        description:
          - List of ports with membership details.
        type: list
        elements: dict
        suboptions:
          port:
            description:
              - Port number.
            type: int
          tagged:
            description:
              - Whether the port is tagged for this VLAN.
            type: bool
            default: false
          pvid:
            description:
              - Port VLAN ID for this port.
            type: int
notes:
  - This module requires an established connection using the netgear.m4300.m4300 httpapi plugin.
  - Use state=gathered to retrieve current VLAN configuration without making changes.
  - Supports check_mode for dry-run validation.
  - CLI equivalent commands: vlan <vlan_id>, vlan name <name>, vlan participation include/exclude
'''

EXAMPLES = '''
- name: Create a VLAN
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    name: DataVLAN
    state: present

- name: Create voice VLAN with IGMP snooping
  netgear.m4300.m4300_vlan:
    vlan_id: 200
    name: VoiceVLAN
    voice_vlan: true
    igmp_snooping: true
    state: present

- name: Configure VLAN port membership
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    members:
      ports:
        - port: 1
          tagged: false
        - port: 2
          tagged: true

- name: Delete a VLAN
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    state: absent

- name: Gather VLAN information
  netgear.m4300.m4300_vlan:
    vlan_id: 100
    state: gathered
'''

RETURN = '''
vlan:
  description: VLAN configuration information
  returned: when state is gathered or on changes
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


def get_vlan(host, port, token, vlan_id):
    """Get VLAN configuration."""
    url = f"https://{host}:{port}/api/v1/swcfg_vlan"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'vlanid': vlan_id}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('switchConfigVlan', {})
    except Exception:
        return {}


def get_vlan_membership(host, port, token, vlan_id):
    """Get VLAN membership."""
    url = f"https://{host}:{port}/api/v1/swcfg_vlan_membership"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'vlanid': vlan_id}

    try:
        response = requests.get(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get('vlanMembership', {})
    except Exception:
        return {}


def create_vlan(host, port, token, vlan_config):
    """Create or update VLAN."""
    url = f"https://{host}:{port}/api/v1/swcfg_vlan"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    payload = {
        'switchConfigVlan': {
            'vlanId': vlan_config['vlan_id'],
            'name': vlan_config['name'],
            'voiceVlanState': vlan_config['voice_vlan'],
            'autoVoipState': vlan_config['auto_voip'],
            'autoVideoState': vlan_config['auto_video'],
            'igmpConfig': {
                'igmpState': vlan_config['igmp_snooping']
            }
        }
    }
    params = {'vlanid': vlan_config['vlan_id']}

    try:
        response = requests.post(url, headers=headers, json=payload, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to create VLAN: {str(e)}")


def delete_vlan(host, port, token, vlan_id):
    """Delete VLAN."""
    url = f"https://{host}:{port}/api/v1/swcfg_vlan"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    params = {'vlanid': vlan_id}

    try:
        response = requests.delete(url, headers=headers, params=params, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to delete VLAN: {str(e)}")


def set_vlan_membership(host, port, token, vlan_id, members):
    """Set VLAN port membership."""
    url = f"https://{host}:{port}/api/v1/swcfg_vlan_membership"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    payload = {
        'vlanMembership': {
            'vlanid': vlan_id,
            'portMembers': [],
            'trafficPrioPortMem': []
        }
    }

    if members and 'ports' in members:
        for port in members['ports']:
            payload['vlanMembership']['portMembers'].append({
                'port': port['port'],
                'tagged': port['tagged']
            })
            # Add PVID if specified
            if 'pvid' in port:
                payload['vlanMembership']['trafficPrioPortMem'].append({
                    'portid': port['port']
                })

    try:
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise Exception(f"Failed to set VLAN membership: {str(e)}")


def main():
    """Main module execution."""
    argument_spec = dict(
        vlan_id=dict(type='int', required=True),
        name=dict(type='str'),
        state=dict(type='str', choices=['present', 'absent', 'gathered'], default='present'),
        voice_vlan=dict(type='bool', default=False),
        auto_voip=dict(type='bool', default=False),
        auto_video=dict(type='bool', default=False),
        igmp_snooping=dict(type='bool', default=False),
        members=dict(
            type='dict',
            options=dict(
                ports=dict(
                    type='list',
                    elements='dict',
                    options=dict(
                        port=dict(type='int', required=True),
                        tagged=dict(type='bool', default=False),
                        pvid=dict(type='int')
                    )
                )
            )
        ),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True
    )

    vlan_id = module.params['vlan_id']
    name = module.params['name']
    state = module.params['state']
    voice_vlan = module.params['voice_vlan']
    auto_voip = module.params['auto_voip']
    auto_video = module.params['auto_video']
    igmp_snooping = module.params['igmp_snooping']
    members = module.params['members']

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

        if state == 'gathered':
            # Gather current VLAN info
            vlan_info = get_vlan(host, port, token, vlan_id)
            membership = get_vlan_membership(host, port, token, vlan_id)
            module.exit_json(
                changed=False,
                vlan={'config': vlan_info, 'membership': membership}
            )

        elif state == 'present':
            # Ensure VLAN exists with desired config
            current_vlan = get_vlan(host, port, token, vlan_id)

            vlan_config = {
                'vlan_id': vlan_id,
                'name': name or f'VLAN{vlan_id}',
                'voice_vlan': voice_vlan,
                'auto_voip': auto_voip,
                'auto_video': auto_video,
                'igmp_snooping': igmp_snooping
            }

            # Check if VLAN needs to be created/updated
            needs_update = False
            if not current_vlan:
                needs_update = True
            else:
                if current_vlan.get('name') != vlan_config['name'] or \
                   current_vlan.get('voiceVlanState') != vlan_config['voice_vlan'] or \
                   current_vlan.get('igmpConfig', {}).get('igmpState') != vlan_config['igmp_snooping']:
                    needs_update = True

            if needs_update:
                if not module.check_mode:
                    create_vlan(host, port, token, vlan_config)
                commands.append('vlan_create')
                changed = True

            # Handle membership
            if members:
                current_membership = get_vlan_membership(host, port, token, vlan_id)
                # Simplified comparison - in practice, you'd compare the actual membership lists
                if current_membership != members:
                    if not module.check_mode:
                        set_vlan_membership(host, port, token, vlan_id, members)
                    commands.append('vlan_membership')
                    changed = True

        elif state == 'absent':
            # Ensure VLAN does not exist
            current_vlan = get_vlan(host, port, token, vlan_id)
            if current_vlan:
                if not module.check_mode:
                    delete_vlan(host, port, token, vlan_id)
                commands.append('vlan_delete')
                changed = True

        module.exit_json(
            changed=changed,
            commands=commands
        )

    except Exception as e:
        module.fail_json(msg=to_text(e))


if __name__ == '__main__':
    main()
