#!/usr/bin/env python

""" Usage: allowSSH.py

    Create a security group "ssh-allowed" which, surprise,
    allows SSH access to instances. Not difficult or common,
    but it's one less set of commands to remember.

    IMPORTANT: I use AWS for demo systems and teaching so want
    access from anywhere. Change this for production systems.

    Written by Hugh Fisher, Canberra Australia, 2026
    Released under Creative Commons CC0 Public Domain Dedication
    This code may be freely copied and modified for any purpose
"""

import json, string

import aws

NAME = "test-ssh-allowed"
# Allowing connections from anywhere is not recommended by Amazon,
# but my AWS systems aren't exactly mission critical
ALLOW = "0.0.0.0/0"

info = aws.run("ec2", "create-security-group",
    "--group-name", NAME,
    "--description", "Allow SSH access",
    "--output", "json")
info = json.loads(info)

group = info["GroupId"]

aws.run("ec2", "authorize-security-group-ingress",
    "--group-id", group,
    "--protocol", "tcp",
    "--port", "22",
    "--cidr", ALLOW,
    "--output", "json")

print("Done.")
