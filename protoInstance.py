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

def checkInstanceType(args):
    """Check that instance type exists, raise exception if not"""
    typeName = args.instanceType
    filters = ["--filter", "Name=instance-type,Values={}".format(typeName)]
    if args.freeTier:
        filters.append("Name=free-tier-eligible,Values=true")
    result = aws.run("ec2", "describe-instance-types",
                    "--output", "json",
                    *filters)
    instances = json.loads(result)["InstanceTypes"]
    if len(instances) == 0:
        raise RuntimeError("AWS instance type {} does not exist or not available".format(typeName))
    return typeName

def chooseKeyPair(args):
    """Check supplied key exists, or create if necessary"""
    if args.keyPair is None:
        name = args.name + "-keypair"
        key = aws.run("ec2", "create-key-pair",
                    "--key-name", name,
                    "--key-type", "ed25519",
                    "--key-format", "pem",
                    "--output", "json")
        # Save raw JSON before converting
        with open(name + ".json", "wt") as f:
            f.write(key)
        key = json.loads(key)
        # Save the private key
        with open(name + ".pem", "wt") as f:
            f.write(key["KeyMaterial"])
        print("Saved key {} as JSON and PEM files".format(name))
    else:
        key = aws.run("ec2", "describe-key-pairs",
                    "--key-names", args.keyPair,
                    "--output", "json")
        key = json.loads(key)
    return key

##  Main program

def parseArgs(argv):
    """Handle CLI args and return values"""
    parser = argparse.ArgumentParser(description="Create prototype EC2 instance",
                                        add_help=False)
    parser.add_argument("-help", "-h", "--help",
                            action="help", help="Show this help message")
    parser.add_argument("name", metavar="name", type=str,
                            help="Name of new instance")
    parser.add_argument("-type", "--type", dest="instanceType", action="store", required=True,
                            help="EC2 instance type")
    parser.add_argument("-ami", "--ami", dest="amiName", action="store", # required=True,
                            help="Prefix or full EC2 AMI for instance")
    parser.add_argument("-key", "--key", dest="keyPair", action="store", default=None,
                            help="Existing keypair to use with instance")
    parser.add_argument("-free", "--free", dest="freeTier", action="store_true", default=False,
                            help="Must be free tier instance type and AMI")

    args = parser.parse_args(argv[1:])
    return args

def main(argv):
    log.basicConfig(format="%(levelname)s %(message)s",
                    datefmt="%H:%M:%S",
                    level=log.INFO)
    args = parseArgs(argv)
    aws.start()
    checkInstanceType(args)
    #keyName = chooseKeyPair(args)["KeyName"]

if __name__ == "__main__":
    main(sys.argv)
