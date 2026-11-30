#!/usr/bin/env python

""" Usage: protoInstance.py name args ...
        See parseArgs() for options
    
    Create and run new EC2 instance, which I will configure
    manually for use as a prototype AMI.

    Output files
        NAME.json           Details of instance
        NAME-keypair.json   If new keypair created
"""

import argparse, json, os, string, sys
import logging as log
from os import path

import aws


##  Main program

def parseArgs(argv):
    """Handle CLI args and return values"""
    parser = argparse.ArgumentParser(description="Create prototype EC2 instance")
    parser.add_argument("name", metavar="name", type=str,
                            help="Name of new instance")
    parser.add_argument("-type", dest="instanceType", action="store", required=True,
                            help="EC2 instance type")
    parser.add_argument("-ami", dest="amiName", action="store", required=True,
                            help="EC2 AMI name")
    parser.add_argument("-key", dest="keyPair", action="store", default=None,
                            help="Existing keypair to use with instance")
    parser.add_argument("-help", action="help", help="Same as --help")

    args = parser.parse_args(argv[1:])
    return args

def main(argv):
    parseArgs(argv)
    log.basicConfig(format="%(levelname)s %(message)s",
                    datefmt="%H:%M:%S",
                    level=log.INFO)
    aws.start()

if __name__ == "__main__":
    main(sys.argv)
