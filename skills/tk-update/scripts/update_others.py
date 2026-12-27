"""Keep full-mode package updates from overwriting tools just tested by tk-update."""
import json
import re
import subprocess
import sys

from update_npm import COMMANDS


def output(*args):
    return subprocess.check_output(args, text=True)


def other_packages(manager):
    if manager == "npm":
        # npm ls exits 1 for any oddity in the tree and still prints the list; a real failure prints no list.
        listed = subprocess.run(["npm", "ls", "-g", "--depth=0", "--json"], stdout=subprocess.PIPE, text=True)
        tree = json.loads(listed.stdout)
        packages = tree["dependencies"] if listed.returncode else tree.get("dependencies", {})  # none installed
        return ["npm", "update", "-g", "--"], [name for name in packages if name not in COMMANDS]
    if manager == "brew":
        subprocess.run(["brew", "update"], check=True)
        names = output("brew", "outdated", "--quiet").splitlines()
        return ["brew", "upgrade", "--no-ask"], [n for n in names if n.split("/")[-1] not in {"gh", "cua-driver"}]
    names = [line.split()[1] for line in output("gh", "extension", "list").splitlines()
             if re.match(r"^gh\s+[\w-]+\s+", line)]
    return ["gh", "extension", "upgrade"], ["gh-" + n for n in names if n != "stack"]


if __name__ == "__main__":
    command, names = other_packages(sys.argv[1])
    if names:
        if sys.argv[1] == "gh":
            sys.exit(int(any([subprocess.call([*command, name]) for name in names])))
        sys.exit(subprocess.call([*command, *names]))
