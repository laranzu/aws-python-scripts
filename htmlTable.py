#!/usr/bin/env python

""" Usage: htmlTable.py FILE.json

    Create FILE.html summary of AWS JSON output from describe-images
    or describe-instance-types. (Doesn't operate on stdin because
    there's a lot more info, you should save the entire JSON output
    first.)
        
    Written by Hugh Fisher, Canberra Australia, 2026
    Released under Creative Commons CC0 Public Domain Dedication
    This code may be freely copied and modified for any purpose
"""

import datetime, json, os, string, sys
from os import path
from datetime import date, datetime

HEADER = string.Template('''
<!doctype html>
<html lang="en">
<head>
    <title>$title</title>
</head>
<body>
<header>
    <h2>$title</h2>
</header>
<main>
''')

FOOTER = '''
</main>
</body>
</html>
'''

def orderInst(i):
    # Sort into ascending order by architecture then memory
    return (i["ProcessorInfo"]["SupportedArchitectures"][0], i["MemoryInfo"]["SizeInMiB"])

def genInstanceTable(js, out):
    out.write("\n")
    out.write("<table cellspacing=\"16\">\n")
    #
    out.write("<thead><tr>\n")
    out.write("    <td>Type</td>\n")
    out.write("    <td>Arch</td>\n")
    out.write("    <td>Cores</td>\n")
    out.write("    <td>Ghz</td>\n")
    out.write("    <td>Mbytes</td>\n")
    out.write("    <td>ifaces</td>\n")
    out.write("    <td>Gbps</td>\n")
    out.write("</tr></thead>\n")
    #
    for inst in sorted(js["InstanceTypes"], key=orderInst):
        out.write("<tr>\n")
        out.write("    <td>{}</td>\n".format(inst["InstanceType"]))
        # Only one in every type I've seen, but just in case
        arch = inst["ProcessorInfo"]["SupportedArchitectures"]
        out.write("    <td>{}</td>\n".format(",".join(arch)))
        out.write("    <td>{}</td>\n".format(inst["VCpuInfo"]["DefaultCores"]))
        out.write("    <td>{}</td>\n".format(inst["ProcessorInfo"]["SustainedClockSpeedInGhz"]))
        out.write("    <td>{}</td>\n".format(inst["MemoryInfo"]["SizeInMiB"]))
        out.write("    <td>{}</td>\n".format(inst["NetworkInfo"]["MaximumNetworkInterfaces"]))
        bps = inst["NetworkInfo"]["NetworkCards"][0]["PeakBandwidthInGbps"]
        out.write("    <td>{:4.1f}</td>\n".format(bps))
        out.write("</tr>\n")
    #
    out.write("</table>\n")

##

def orderImg(i):
    # Sort by architecture, then the description/name which usually has
    # the distro and version, and finally the creation date since AWS
    # regularly updates machine images to later versions
    a = i["Architecture"]
    d = i["CreationDate"].split("T")[0]
    if "Description" in i:
        return a + i["Description"] + d
    else:
        return a + i["Name"] + d

def genImageTable(js, out):
    out.write("\n")
    out.write("<table cellspacing=\"16\">\n")
    #
    out.write("<thead><tr>\n")
    out.write("    <td>Arch</td>\n")
    out.write("    <td>OS</td>\n")
    out.write("    <td>Date</td>\n")
    out.write("    <td>ImageId</td>\n")
    out.write("</tr></thead>\n")
    #
    for img in sorted(js["Images"], key=orderImg):
        out.write("<tr>\n")
        out.write("    <td>{}</td>\n".format(img["Architecture"]))
        # OS descriptions can get really long
        if "Description" in img:
            osName = img["Description"].split(',')[:3]
            osName = ", ".join(osName)
        else:
            osName = path.basename(img["Name"])
        out.write("    <td>{}</td>\n".format(osName[:48]))
        out.write("    <td>{}</td>\n".format(img["CreationDate"]))
        out.write("    <td>{}</td>\n".format(img["ImageId"]))
        out.write("</tr>\n")
    #
    out.write("</table>\n")


##


def main(argv):
    srcFile = argv[1]
    js = json.load(open(srcFile, "rt"))
    #print(json.dumps(js, indent=4))
    outFile = path.splitext(srcFile)[0] + ".html"
    out = open(outFile, "wt")
    if "InstanceTypes" in js:
        out.write(HEADER.substitute(title="AWS Instance Types"))
        genInstanceTable(js, out)
    elif "Images" in js:
        out.write(HEADER.substitute(title="AWS Images"))
        genImageTable(js, out)
    out.write(FOOTER)
    out.close()

if __name__ == "__main__":
    main(sys.argv)
