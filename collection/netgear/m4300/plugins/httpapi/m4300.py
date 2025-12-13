#!/usr/bin/python
# -*- coding: utf-8 -*-

"""
Ansible HTTPAPI Plugin for Netgear M4300 switches.

This plugin handles authentication and connection management for the Netgear M4300
REST API, providing persistent connections and automatic token refresh.
"""

DOCUMENTATION = r'''
---
httpapi: m4300
short_description: HTTPAPI plugin for Netgear M4300 switches
description:
  - Provides low-level abstraction APIs for sending and receiving commands to/from Netgear M4300 switches via REST API.
  - Handles authentication, request formatting, and responses for the M4300 REST API.
version_added: "1.0.0"
'''


from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import json
import time

from ansible.module_utils.basic import to_text
from ansible.errors import AnsibleConnectionFailure
from ansible.plugins.httpapi import HttpApiBase
from ansible.module_utils.six.moves.urllib.parse import urlencode
from ansible.module_utils.common._collections_compat import Mapping


class HttpApi(HttpApiBase):
    def __init__(self, connection):
        super(HttpApi, self).__init__(connection)
        self.connection = connection
        self._token = None
        self._token_expires = None
        self._auth = {}

    def set_become(self, become_context):
        """Become is not supported for this plugin."""
        pass

    def login(self, username, password):
        """Login to the M4300 switch and obtain authentication token."""
        if username and password:
            self._auth = {'username': username, 'password': password}
        elif not self._auth:
            raise AnsibleConnectionFailure('Username and password are required for M4300 authentication')

        # Construct login payload
        login_data = {
            'login': {
                'username': self._auth['username'],
                'password': self._auth['password']
            }
        }

        # Build login URL
        login_url = 'https://%s:%s/api/v1/login' % (
            self.connection.get_option('host'),
            self.connection.get_option('port', 8443)
        )

        # Send login request directly (avoid recursion with send_request)
        response = self.connection.send(
            login_url,
            json.dumps(login_data),
            method='POST',
            headers={'Content-Type': 'application/json'}
        )

        # Extract token and expiry
        try:
            resp_data = json.loads(to_text(response.read()))
            self._token = resp_data['login']['token']
            expires_in = int(resp_data['login']['expire'])
            self._token_expires = time.time() + expires_in
        except (KeyError, ValueError) as e:
            raise AnsibleConnectionFailure('Failed to parse login response: %s' % str(e))

    def logout(self):
        """Logout from the M4300 switch."""
        if self._token:
            try:
                # Build logout URL and send directly to avoid recursion
                logout_url = 'https://%s:%s/api/v1/logout' % (
                    self.connection.get_option('host'),
                    self.connection.get_option('port', 8443)
                )
                headers = {'Authorization': 'Bearer %s' % self._token}
                self.connection.send(logout_url, None, method='POST', headers=headers)
            except Exception:
                # Ignore logout errors
                pass
            finally:
                self._token = None
                self._token_expires = None
                self._auth = {}

    def update_auth(self, response, response_data):
        """Update authentication token if needed."""
        # Check for 401 Unauthorized
        if response.get('status') == 401:
            if self._auth:
                # Try to re-login
                self.login(self._auth.get('username'), self._auth.get('password'))
                return True
        return None

    def send_request(self, path, method='GET', data=None, headers=None, **kwargs):
        """Send HTTP request to the M4300 API."""
        # Ensure we have a valid token
        if not self._token or (self._token_expires and time.time() >= self._token_expires):
            if self._auth:
                self.login(self._auth.get('username'), self._auth.get('password'))
            else:
                raise AnsibleConnectionFailure('No authentication credentials available')

        # Set default headers
        if headers is None:
            headers = {}
        headers.update({
            'Authorization': 'Bearer %s' % self._token,
            'Content-Type': 'application/json'
        })

        # Remove host and port from path if present
        if path.startswith('http'):
            # Full URL provided
            url = path
        else:
            # Relative path
            if not path.startswith('/'):
                path = '/' + path
            url = 'https://%s:%s/api/v1%s' % (
                self.connection.get_option('host'),
                self.connection.get_option('port', 8443),
                path
            )

        # Send the request
        return self.connection.send(url, data, method=method, headers=headers, **kwargs)

    def get_option(self, option, default=None):
        """Get connection option."""
        return self.connection.get_option(option, default)

    def get_capabilities(self):
        """Return plugin capabilities."""
        return {
            'network_api': 'm4300',
            'device_info': {
                'network_os': 'netgear.m4300',
                'network_os_version': '2.0.0.59'
            },
            'device_operations': {
                'supports_diff_replace': False,
                'supports_commit': False,
                'supports_rollback': False,
                'supports_defaults': False,
                'supports_onbox_diff': False,
                'supports_commit_comment': False,
                'supports_multiline_delimiter': False,
                'supports_diff_match': False,
                'supports_diff_ignore_lines': False,
                'supports_generate_diff': False,
                'supports_replace': False
            }
        }
