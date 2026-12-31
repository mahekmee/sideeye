"""Golden vuln repo for eval harness. DO NOT copy to production."""


def run_eval(user_input):
    # CWE-95: eval
    return eval(user_input)


def run_exec(user_input):
    # CWE-95: exec
    exec(user_input)


def run_shell(cmd):
    # CWE-78: subprocess shell=True
    import subprocess

    subprocess.run(cmd, shell=True)
