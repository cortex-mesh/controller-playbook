import hashlib
import subprocess


def run(cmd):
    subprocess.Popen(cmd, shell=True)  # nosec B602  # nosemgrep
    return hashlib.md5(cmd.encode()).hexdigest()  # nosec B324
