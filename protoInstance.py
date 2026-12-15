#!/usr/bin/env python

""" Usage: protoInstance.py name args ...
        See parseArgs() for options

    Create and run new EC2 instance, which I will configure
    manually for use as a prototype AMI.

    Names are not unique instance identifiers in AWS and not
    required, but they're useful for we humans.

    Output files
        NAME.json           Details of instance
        NAME-keypair.json   If new keypair created
        
    Written by Hugh Fisher, Canberra Australia, 2026
    Released under Creative Commons CC0 Public Domain Dedication
    This code may be freely copied and modified for any purpose
"""

import argparse, json, os, stat, string, sys
import logging as log
from os import path

import aws

def checkName(instName):
    """Any existing instances? Not an error, but allow time to cancel"""
    info = aws.run("ec2", "describe-instances",
                    "--filter", "Name=tag:Name,Values={}".format(instName),
                    "--output", "json")
    info = json.loads(info)
    if len(info["Reservations"]) > 0:
        aws.allowCancel("{} is already used as an instance name".format(instName))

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
    return instances[0]

def checkAMI(args):
    """AMI must exist, raise exception if not"""
    # Very similar to checkInstance
    target = args.imageID
    filters = ["--filter", "Name=image-id,Values={}".format(target)]
    if args.freeTier:
        filters.append("Name=free-tier-eligible,Values=true")
    result = aws.run("ec2", "describe-images",
                    "--output", "json",
                    *filters)
    images = json.loads(result)["Images"]
    if len(images) == 0:
        raise RuntimeError("AMI {} does not exist or not available".format(target))
    elif len(images) > 1:
        raise RuntimeError("AMI image {} is not unique".format(target))
    return images[0]

def chooseKeyPair(args):
    """Check supplied key exists, or create if necessary"""
    if args.keyPair is None:
        name = args.name + "-key"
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
        # Linux, MacOS need specific permissions
        if os.name == "posix":
            os.chmod(name + ".pem", stat.S_IRUSR)
        else:
            print("Remember to check permissions on PEM file")
        return key
    else:
        key = aws.run("ec2", "describe-key-pairs",
                    "--key-names", args.keyPair,
                    "--output", "json")
        # Either returns key or raises error if does not exist
        key = json.loads(key)["KeyPairs"]
        return key[0]

def createInstance(name, instance, image, keypair, args=None):
    """Actually create and start new instance"""
    tags = "ResourceType=instance,Tags=[{{Key=Name,Value={}}}]".format(name)
    if args is not None and args.pubIP:
        publicIP = "--associate-public-ip-address"
    else:
        publicIP = "--no-associate-public-ip-address"
    info = aws.run("ec2", "run-instances",
                    "--instance-type", instance["InstanceType"],
                    "--image-id", image["ImageId"],
                    "--key-name", keypair["KeyName"],
                    "--tag-specifications", tags,
                    publicIP,
                    "--output", "json")
    info = json.loads(info)
    # and read back when started, to get useful details like ID and IP
    print("Wait for instance to start...")
    instID = info["Instances"][0]["InstanceId"]
    aws.run("ec2", "wait", "instance-running",
                    "--instance-ids", instID)
    info = aws.run("ec2", "describe-instances",
                    "--instance-ids", instID,
                    "--output", "json")
    with open(name + ".json", "wt") as f:
        f.write(info)
    print("Instance details saved to {}.json".format(name))
    info = json.loads(info)
    inst = info["Reservations"][0]["Instances"][0]
    if args.pubIP:
        print("{}".format(inst["PublicDnsName"]))
    return inst

def allowSSH(instance, secGroupName="test-ssh-allowed"):
    """Add security group to default for instance"""
    # Always keep default group
    info = aws.run("ec2", "describe-security-groups",
                "--group-names", "default",
                "--output", "json")
    info = json.loads(info)
    awsDefault = info["SecurityGroups"][0]["GroupId"]
    # Group must exist
    info = aws.run("ec2", "describe-security-groups",
                "--group-names", secGroupName,
                "--output", "json")
    info = json.loads(info)
    sgID = info["SecurityGroups"][0]["GroupId"]
    instanceID = instance["InstanceId"]
    aws.run("ec2", "modify-instance-attribute",
                "--instance-id", instanceID,
                "--groups", awsDefault, sgID,
        )
    # Always allow access within AWS
    aws.run("ec2", "create-instance-connect-endpoint",
                "--subnet-id", instance["SubnetId"],
                "--security-group-ids", sgID,
        )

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
    parser.add_argument("-ami", "--ami", dest="imageID", action="store", required=True,
                            help="AMI image id for operating system")
    parser.add_argument("-key", "--key", dest="keyPair", action="store", default=None,
                            help="Existing keypair to use with instance")
    parser.add_argument("-free", "--free", dest="freeTier", action="store_true", default=False,
                            help="Must be free tier instance type and AMI")
    parser.add_argument("-pubIP", "--pubIP", dest="pubIP", action="store_true", default=False,
                            help="Create public IP address for instance")

    args = parser.parse_args(argv[1:])
    return args

def main(argv):
    log.basicConfig(format="%(levelname)s %(message)s",
                    datefmt="%H:%M:%S",
                    level=log.INFO)
    args = parseArgs(argv)
    aws.start()
    checkName(args.name)
    inst = checkInstanceType(args)
    os = checkAMI(args)
    key = chooseKeyPair(args)
    result = createInstance(args.name, inst, os, key, args)
    allowSSH(result)

if __name__ == "__main__":
    main(sys.argv)
