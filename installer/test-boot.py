#!/usr/bin/python3
"""Drives the test machine of build-installer.yml: takes pictures of the
installer's start menu and of the installer itself.

usage: test-boot.py QMP_SOCKET OUTPUT_DIR
"""
import json
import os
import socket
import sys
import time


class Machine:
    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        for _ in range(30):
            try:
                self.sock.connect(path)
                break
            except OSError:
                time.sleep(1)
        self.file = self.sock.makefile("rw")
        self.file.readline()
        self.ask("qmp_capabilities")

    def ask(self, command, **arguments):
        message = {"execute": command}
        if arguments:
            message["arguments"] = arguments
        self.file.write(json.dumps(message) + "\n")
        self.file.flush()
        while True:
            answer = json.loads(self.file.readline())
            if "return" in answer or "error" in answer:
                return answer

    def key(self, name):
        self.ask("send-key", keys=[{"type": "qcode", "data": name}])

    def picture(self, path):
        print(path, self.ask("screendump", filename=path), flush=True)


def main():
    machine = Machine(sys.argv[1])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    time.sleep(12)
    machine.picture(out + "/1-menu.ppm")
    machine.key("up")            # "Install", not "Test this media and install"
    time.sleep(1)
    machine.picture(out + "/2-menu-install.ppm")
    machine.key("ret")
    for number, wait in ((3, 120), (4, 90), (5, 90)):
        time.sleep(wait)
        machine.picture(out + "/%d-installer.ppm" % number)
    machine.ask("quit")


if __name__ == "__main__":
    main()
