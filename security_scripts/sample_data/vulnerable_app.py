"""Deliberately insecure practice code for python_code_auditor.py. Do not use or run it."""
import hashlib
import pickle
import subprocess
from os import system as run_command

import requests

db_password = "not-a-real-password"


def get_user(cursor, name):
    return cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")


def get_user_safely(cursor, name):
    return cursor.execute("SELECT * FROM users WHERE name = ?", (name,))


def ping(host):
    run_command("ping -c 1 " + host)
    subprocess.run("ping -c 1 " + host, shell=True)


def load_session(data):
    return pickle.loads(data)


def store_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def fetch(url):
    # A comment that mentions eval() is not a finding.
    return requests.get(url, verify=False)
